"""Bounded, offline geometry experiment against the original Git revision."""

import argparse
import ast
import importlib.util
import json
import math
import statistics
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from app.services.cv_service import CVService, merge_views, measure_view
from tests.pose_fixture import POINTS, landmarks, pose_result

BASELINE = "0f3fa3a"
ROOT = Path(__file__).resolve().parents[2]
TRUTH = 140 / 180
WIDTH, HEIGHT = 800, 640


def baseline_source(path):
    return subprocess.check_output(["git", "show", f"{BASELINE}:{path}"], cwd=ROOT, text=True)


def baseline_implementation():
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("pose_baseline", loader=None))
    exec(baseline_source("backend/app/services/cv_service.py"), module.__dict__)
    tree = ast.parse(baseline_source("backend/app/api/v1/prediction_routes.py"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "merge_measurements")
    exec(compile(ast.Module(body=[function], type_ignores=[]), "<baseline-merge>", "exec"), module.__dict__)
    return module


def baseline_ratio(baseline, points):
    metrics = baseline.compute_measurements(points)
    # Normalize by the baseline's own torso-distance feature so estimands match.
    return metrics.shoulder_width_n / metrics.torso_length_n


def geometry(baseline):
    old, new = [], []
    for width in (360, 640, 960):
        for height in (640, 800):
            for scale in (0.65, 1.0):
                points = landmarks(width, height, scale)
                old.append(baseline_ratio(baseline, points))
                new.append(measure_view(points, width, height)["shoulder_span"].value)
    relative_mae = lambda xs: 100 * statistics.mean(abs(v - TRUTH) / TRUTH for v in xs)
    return {
        "fixtures": len(old), "expected_span_to_torso": TRUTH,
        "baseline_relative_mae_pct": relative_mae(old), "revised_relative_mae_pct": relative_mae(new),
        "baseline_span_over_transforms": max(old) - min(old), "revised_span_over_transforms": max(new) - min(new),
    }


def perturbations(baseline):
    rng = np.random.default_rng(26)
    reference = measure_view(landmarks(), WIDTH, HEIGHT)
    errors_old, errors_new = [], []
    contained = compared = 0
    for _ in range(200):
        # Uniform disc with radius 1% of the clean 180px projected torso.
        perturb = {}
        for name in POINTS:
            angle = rng.uniform(0, 2 * math.pi)
            radius = 1.8 * math.sqrt(rng.uniform())
            perturb[name] = (radius * math.cos(angle), radius * math.sin(angle))
        points = landmarks(offsets=perturb)
        changed = measure_view(points, WIDTH, HEIGHT)
        errors_old.append(abs(baseline_ratio(baseline, points) - TRUTH) / TRUTH)
        errors_new.append(abs(changed["shoulder_span"].value - TRUTH) / TRUTH)
        for name, item in reference.items():
            low, high = item.sensitivity_range
            contained += low <= changed[name].value <= high
            compared += 1

    low_quality = landmarks(missing=("left_ankle", "right_ankle"))
    old = baseline.compute_measurements(low_quality)
    actual_calf_ratio = math.dist(POINTS["left_knee"], POINTS["left_ankle"]) / 180
    calf = measure_view(low_quality, WIDTH, HEIGHT)["lower_leg_length"]
    return {
        "noise_trials": len(errors_old), "seed": 26,
        "baseline_noisy_relative_mae_pct": 100 * statistics.mean(errors_old),
        "revised_noisy_relative_mae_pct": 100 * statistics.mean(errors_new),
        "measurements_inside_assumed_sensitivity_range": contained,
        "sensitivity_measurements_checked": compared,
        "baseline_missing_ankles_calf_relative_error_pct": (
            100 * abs(old.calf_n / old.torso_length_n - actual_calf_ratio) / actual_calf_ratio
        ),
        "revised_missing_ankles_calf_status": calf.status,
        "revised_missing_ankles_shoulder_retained": (
            measure_view(low_quality, WIDTH, HEIGHT)["shoulder_span"].value is not None
        ),
    }


def consistency(old_module):
    base = landmarks()
    front = measure_view(base, WIDTH, HEIGHT)
    stable = conflicts = old_conflicts = 0
    for scale in (0.95, 0.98, 1.00, 1.02, 1.05, 1.25, 1.30, 1.35, 1.40, 1.45):
        other = landmarks(shoulder_scale=scale)
        old_service = old_module.CVService()
        old = old_module.merge_measurements(
            old_service.compute_measurements(base), old_service.compute_measurements(other),
        )
        new = merge_views(front, measure_view(other, WIDTH, HEIGHT))["measurements"]["shoulder_span"]
        if scale > 1.2:
            old_conflicts += old.shoulder_width_n is None
            conflicts += new["reason"] == "view_disagreement"
        else:
            stable += new["status"] == "two_views"
    return {
        "inconsistent_pairs": 5, "baseline_inconsistencies_detected": old_conflicts,
        "revised_inconsistencies_detected": conflicts,
        "consistent_pairs": 5, "revised_consistent_pairs_retained": stable,
    }


def calls(old, revised, image):
    """Exercise the baseline successful-request sequence and revised request service."""
    for service in (old, revised):
        service.calls = 0

        def fake_detect(_image, instance=service):
            instance.calls += 1
            return pose_result(landmarks(WIDTH, HEIGHT))

        service.detect_pose = fake_detect

    for pose_type in ("front", "back"):
        old.validate_features(image, pose_type)
    for pose_type in ("front", "back"):
        old.process_image(image, pose_type)
    revised.process_pair(image, image)
    return {"baseline_inferences": old.calls, "revised_inferences": revised.calls}


def timing(service):
    # A blank image exercises graph creation and inference without personal data.
    # This times fixed model call schedules, not successful scan-to-plan requests.
    image = np.zeros((256, 256, 3), dtype=np.uint8)
    service.detect_pose(image)
    samples = {4: [], 2: []}
    for workloads in ((4, 2), (2, 4), (4, 2), (2, 4), (4, 2)):
        for workload in workloads:
            start = time.perf_counter()
            for _ in range(workload):
                service.detect_pose(image)
            samples[workload].append(round(1e3 * (time.perf_counter() - start), 2))
    return {
        "workload": "warm runtime; newly constructed Pose graph per call; 256x256 blank RGB",
        "baseline_four_calls_ms": samples[4], "revised_two_calls_ms": samples[2],
        "baseline_median_ms": statistics.median(samples[4]),
        "revised_median_ms": statistics.median(samples[2]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--skip-timing", action="store_true")
    args = parser.parse_args()
    old = baseline_implementation()
    results = {"baseline_commit": BASELINE, "python": sys.version.split()[0]}

    def checkpoint(name, value):
        results[name] = value
        text = json.dumps(results, indent=2) + "\n"
        temporary = args.output.with_suffix(".tmp")
        temporary.write_text(text)
        temporary.replace(args.output)
        print(name, json.dumps(value), flush=True)

    checkpoint("geometry", geometry(old.CVService()))
    checkpoint("perturbations", perturbations(old.CVService()))
    checkpoint("consistency", consistency(old))
    checkpoint("calls", calls(old.CVService(), CVService(), np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)))
    if not args.skip_timing:
        checkpoint("timing", timing(CVService()))


if __name__ == "__main__":
    main()
