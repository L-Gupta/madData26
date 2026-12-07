"""2D skeleton in pixel units before normalization."""
from types import SimpleNamespace

from app.services.cv_service import LANDMARK_INDEX

POINTS = {
    "nose": (0, -90),
    "left_shoulder": (-70, 0), "right_shoulder": (70, 0),
    "left_hip": (-50, 180), "right_hip": (50, 180),
    "left_elbow": (-105, 85), "right_elbow": (105, 85),
    "left_wrist": (-140, 170), "right_wrist": (140, 170),
    "left_knee": (-55, 325), "right_knee": (55, 325),
    "left_ankle": (-60, 455), "right_ankle": (60, 455),
}


def landmarks(width=800, height=640, scale=1, offsets=None, missing=(), shoulder_scale=1):
    result = {}
    for name, (x, y) in POINTS.items():
        dx, dy = (offsets or {}).get(name, (0, 0))
        if "shoulder" in name:
            x *= shoulder_scale
        result[name] = SimpleNamespace(
            x=0.5 + scale * (x + dx) / width,
            y=0.2 + scale * (y + dy) / height,
            visibility=0.1 if name in missing else 0.99,
        )
    return result


def pose_result(points):
    sequence = [None] * 33
    for name, index in LANDMARK_INDEX.items():
        sequence[index] = points[name]
    sequence[0] = points.get("nose")
    return SimpleNamespace(pose_landmarks=SimpleNamespace(landmark=sequence))
