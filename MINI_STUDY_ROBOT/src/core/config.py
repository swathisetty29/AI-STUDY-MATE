from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_DIR = BASE_DIR / "assets" / "models"


@dataclass(frozen=True)
class AppConfig:
    face_absence_alert_seconds: float = 5.0
    distraction_alert_seconds: float = 3.0
    bad_posture_alert_seconds: float = 4.0
    alert_cooldown_seconds: float = 8.0
    break_reminder_minutes: int = 30
    frame_width: int = 960
    frame_height: int = 720
    target_fps: int = 10
    mjpeg_quality: int = 80
    distraction_threshold: float = 0.35
    shoulder_slope_threshold: float = 0.08
    head_offset_threshold: float = 0.12
    torso_lean_threshold_degrees: float = 15.0
    face_landmarker_model_path: Path = MODEL_DIR / "face_landmarker.task"
    pose_landmarker_model_path: Path = MODEL_DIR / "pose_landmarker_full.task"


CONFIG = AppConfig()
