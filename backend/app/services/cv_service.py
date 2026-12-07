"""Project MediaPipe landmarks into image space and compare two views."""

from dataclasses import asdict, dataclass
from math import dist, isfinite

VISIBILITY_MIN = 0.5
PERTURBATION_FRACTION = 0.01
MAX_RELATIVE_SENSITIVITY = 0.25
MAX_VIEW_DISAGREEMENT = 0.12

LANDMARK_INDEX = {
    "left_shoulder": 11, "right_shoulder": 12,
    "left_elbow": 13, "right_elbow": 14,
    "left_wrist": 15, "right_wrist": 16,
    "left_hip": 23, "right_hip": 24,
    "left_knee": 25, "right_knee": 26,
    "left_ankle": 27, "right_ankle": 28,
}

# Each item is a mean of one or more projected joint-to-joint lengths.
SEGMENTS = {
    "shoulder_span": (("left_shoulder", "right_shoulder"),),
    "hip_span": (("left_hip", "right_hip"),),
    "upper_arm_length": (("left_shoulder", "left_elbow"), ("right_shoulder", "right_elbow")),
    "forearm_length": (("left_elbow", "left_wrist"), ("right_elbow", "right_wrist")),
    "thigh_length": (("left_hip", "left_knee"), ("right_hip", "right_knee")),
    "lower_leg_length": (("left_knee", "left_ankle"), ("right_knee", "right_ankle")),
}


class ValidationError(Exception):
    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message)


@dataclass(frozen=True)
class Measurement:
    status: str
    value: float | None = None
    sensitivity_range: tuple[float, float] | None = None
    reason: str | None = None


def _pixel_point(landmark, width, height):
    if landmark is None:
        return None
    x, y = landmark.x, landmark.y
    visibility = getattr(landmark, "visibility", 0)
    if not (isfinite(visibility) and VISIBILITY_MIN <= visibility <= 1 and 0 <= x <= 1 and 0 <= y <= 1):
        return None
    return x * width, y * height


def _midpoint(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _length(pairs, points):
    if any(points[a] is None or points[b] is None for a, b in pairs):
        return None
    distances = [dist(points[a], points[b]) for a, b in pairs]
    return sum(distances) / len(distances) if min(distances) > 0 else None


def _ratio(numerator, denominator, radius):
    """Bound the ratio when every pixel landmark moves at most radius."""
    if numerator is None:
        return Measurement("withheld", reason="unusable_landmarks")
    delta = 2 * radius
    if denominator <= delta:
        return Measurement("withheld", reason="unstable_reference")
    value = numerator / denominator
    lower = max(0.0, numerator - delta) / (denominator + delta)
    upper = (numerator + delta) / (denominator - delta)
    if max(value - lower, upper - value) / value > MAX_RELATIVE_SENSITIVITY:
        return Measurement("withheld", reason="high_sensitivity")
    return Measurement("observed", value, (lower, upper))


def measure_view(landmarks, width: int, height: int) -> dict[str, Measurement]:
    """Measure projected spans relative to the projected shoulder–hip torso span."""
    if width <= 0 or height <= 0:
        raise ValueError("Image dimensions must be positive")
    points = {name: _pixel_point(landmarks.get(name), width, height) for name in LANDMARK_INDEX}
    core = [points[name] for name in ("left_shoulder", "right_shoulder", "left_hip", "right_hip")]
    torso = dist(_midpoint(*core[:2]), _midpoint(*core[2:])) if all(p is not None for p in core) else 0
    if not torso:
        reason = "no_pose_detected" if not landmarks else "unusable_torso_reference"
        return {name: Measurement("withheld", reason=reason) for name in (*SEGMENTS, "shoulder_to_hip")}
    radius = PERTURBATION_FRACTION * torso
    lengths = {name: _length(pairs, points) for name, pairs in SEGMENTS.items()}
    result = {name: _ratio(length, torso, radius) for name, length in lengths.items()}
    hip_span = lengths["hip_span"]
    result["shoulder_to_hip"] = (
        _ratio(lengths["shoulder_span"], hip_span, radius)
        if hip_span else Measurement("withheld", reason="unusable_hip_reference")
    )
    return result


def merge_views(front, back) -> dict:
    """Keep single-view observations and withhold conflicting paired values."""
    combined = {}
    for name, first in front.items():
        second = back[name]
        disagreement = None
        if first.value is not None and second.value is not None:
            mean = (first.value + second.value) / 2
            disagreement = abs(first.value - second.value) / mean
            if disagreement > MAX_VIEW_DISAGREEMENT:
                merged = Measurement("withheld", reason="view_disagreement")
            else:
                merged = Measurement("two_views", mean, (
                    min(first.sensitivity_range[0], second.sensitivity_range[0]),
                    max(first.sensitivity_range[1], second.sensitivity_range[1]),
                ))
        elif first.value is not None or second.value is not None:
            source = first if first.value is not None else second
            merged = Measurement("front_only" if source is first else "back_only",
                                 source.value, source.sensitivity_range)
        else:
            merged = Measurement("withheld", reason="no_usable_view")
        combined[name] = {**asdict(merged), "relative_view_difference": disagreement}
    return {
        "method": "projected_pose_ratios_v1",
        "reference": "shoulder_midpoint_to_hip_midpoint",
        "landmark_perturbation_fraction_of_torso": PERTURBATION_FRACTION,
        "measurements": combined,
        "views": {
            "front": {name: asdict(value) for name, value in front.items()},
            "back": {name: asdict(value) for name, value in back.items()},
        },
    }


class CVService:
    def detect_pose(self, image):
        """Run one static-image inference on an RGB image."""
        import mediapipe as mp

        if not hasattr(getattr(mp, "solutions", None), "pose"):
            raise ValidationError("cv_dependency_error", "The MediaPipe Pose runtime is unavailable.")
        with mp.solutions.pose.Pose(static_image_mode=True) as pose:
            return pose.process(image)

    def process_image(self, image) -> dict[str, Measurement]:
        import cv2

        result = self.detect_pose(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        pose = result.pose_landmarks
        landmarks = {
            name: pose.landmark[index] for name, index in LANDMARK_INDEX.items()
        } if pose else {}
        height, width = image.shape[:2]
        return measure_view(landmarks, width, height)

    def process_pair(self, front_image, back_image) -> dict:
        front = self.process_image(front_image)
        back = self.process_image(back_image)
        report = merge_views(front, back)
        if not any(item.value is not None for view in (front, back) for item in view.values()):
            raise ValidationError(
                "no_usable_pose",
                "No usable pose measurements. Retake the photos with your shoulders and hips visible.",
            )
        return report
