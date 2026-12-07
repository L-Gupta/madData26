from io import BytesIO
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import create_jwt_token
from app.main import app
from app.models.body_analysis import BodyAnalysis
from app.models.user import User
from app.services.cv_service import CVService, merge_views, measure_view
from tests.pose_fixture import landmarks, pose_result


class GeometryTests(TestCase):
    def test_padding_resize_translation_and_mirror(self):
        for width, height, scale in ((640, 640, 1), (360, 640, 1), (1280, 900, 1.5)):
            points = landmarks(width, height, scale)
            for p in points.values():
                p.x = 1 - p.x + 0.015
                p.y += 0.01
            report = measure_view(points, width, height)
            self.assertAlmostEqual(report["shoulder_span"].value, 140 / 180)
            self.assertAlmostEqual(report["hip_span"].value, 100 / 180)
            self.assertAlmostEqual(report["shoulder_to_hip"].value, 1.4)

    def test_quality_abstains_only_on_dependent_measurements(self):
        points = landmarks(missing=("left_ankle", "right_wrist", "nose"))
        points["left_elbow"].x = float("nan")
        report = measure_view(points, 800, 640)
        self.assertEqual(report["lower_leg_length"].reason, "unusable_landmarks")
        self.assertEqual(report["forearm_length"].reason, "unusable_landmarks")
        self.assertEqual(report["upper_arm_length"].reason, "unusable_landmarks")
        self.assertIsNotNone(report["thigh_length"].value)
        self.assertIsNotNone(report["shoulder_span"].value)
        self.assertNotIn("waist_width", report)

    def test_missing_reference_and_degenerate_ratio(self):
        points = landmarks(missing=("right_hip",))
        self.assertTrue(all(item.value is None for item in measure_view(points, 800, 640).values()))
        narrow = measure_view(landmarks(shoulder_scale=0.03), 800, 640)
        self.assertEqual(narrow["shoulder_span"].reason, "high_sensitivity")

    def test_merge_reports_sources_and_withholds_disagreement(self):
        front = measure_view(landmarks(), 800, 640)
        back = measure_view(landmarks(shoulder_scale=1.3, missing=("left_wrist",)), 800, 640)
        merged = merge_views(front, back)["measurements"]
        self.assertEqual(merged["shoulder_span"]["reason"], "view_disagreement")
        self.assertIsNone(merged["shoulder_span"]["value"])
        self.assertEqual(merged["forearm_length"]["status"], "front_only")
        self.assertEqual(merged["hip_span"]["status"], "two_views")

    def test_sensitivity_range_contains_bounded_joint_movements(self):
        original = measure_view(landmarks(), 800, 640)
        rng = np.random.default_rng(26)
        for _ in range(50):
            delta = {name: rng.uniform(-1, 1, 2) for name in landmarks()}
            changed = measure_view(landmarks(offsets=delta), 800, 640)
            for name, observed in original.items():
                low, high = observed.sensitivity_range
                self.assertLessEqual(low, changed[name].value)
                self.assertGreaterEqual(high, changed[name].value)


class ScanRouteTests(TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            db.add_all([
                User(id=i, name=f"Test {i}", email=f"{i}@example.com", password="unused", age=30,
                     biological_sex="male", height_cm=175, weight_kg=75, experience_level="beginner",
                     days_available=3, skip_frequency="rarely", diet_strictness="moderate",
                     primary_goal="build_muscle")
                for i in (1, 2)
            ])
            db.commit()

        def database():
            with Session(engine) as db:
                yield db

        self.engine = engine
        self.addCleanup(app.dependency_overrides.pop, get_db)
        app.dependency_overrides[get_db] = database
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.headers = self.auth(1)

    @staticmethod
    def auth(user_id):
        return {"Authorization": f"Bearer {create_jwt_token(user_id)}"}

    def submit(self, content=None):
        if content is None:
            output = BytesIO()
            Image.new("RGB", (800, 640)).save(output, "PNG")
            content = output.getvalue()
        return self.client.post("/api/v1/predict", headers=self.headers,
            data={"front_pose_type": "front", "back_pose_type": "back"},
            files={name: (f"{name}.png", content, "image/png") for name in ("front_image", "back_image")})

    def test_request_runs_once_per_image_persists_report_and_separates_plan(self):
        with (
            patch.object(CVService, "detect_pose", side_effect=[
                pose_result(landmarks()), pose_result(landmarks(missing=("left_wrist",))),
            ]) as detector,
            patch("app.api.v1.plan_routes.run_workout_agent",
                  return_value={"primary_strategy": "bulk", "peak_ffmi": 99}) as workout,
            patch("app.api.v1.plan_routes.run_diet_agent", return_value={}),
            patch("app.api.v1.plan_routes.run_timeline_agent", return_value={"confidence_level": "high"}),
        ):
            response = self.submit()
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(detector.call_count, 2)
        self.assertNotIn("pose_report", workout.call_args.args[0])
        payload = response.json()
        scan = payload["body_analysis"]
        self.assertEqual(scan["pose_report"]["measurements"]["forearm_length"]["status"], "front_only")
        self.assertNotIn("peak_ffmi", payload["transformation_plan"])
        self.assertNotIn("confidence_level", payload["timeline"])
        path = f"/api/v1/predict/{scan['id']}"
        self.assertEqual(self.client.get(path, headers=self.headers).json(), scan)
        self.assertEqual(self.client.get(path, headers=self.auth(2)).status_code, 404)

    def test_invalid_upload_and_no_pose_do_not_create_scan(self):
        with patch.object(CVService, "detect_pose", return_value=type("Result", (), {"pose_landmarks": None})()) as detector:
            self.assertEqual(self.submit(b"invalid").json()["reason"], "invalid_image")
            detector.assert_not_called()
            response = self.submit()
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()["reason"], "no_usable_pose")
            self.assertEqual(detector.call_count, 2)
        with Session(self.engine) as db:
            self.assertEqual(db.query(BodyAnalysis).count(), 0)

    def test_legacy_scan_cannot_be_mistaken_for_new_measurements(self):
        with Session(self.engine) as db:
            db.add(BodyAnalysis(id=7, user_id=1, body_fat_pct=20, shoulder_width_cm=40))
            db.commit()
        scan = self.client.get("/api/v1/predict/7", headers=self.headers).json()
        self.assertIsNone(scan["pose_report"])
        self.assertNotIn("body_fat_pct", scan)
