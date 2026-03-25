from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class FrameAnalysis:
    face_present: bool
    looking_away: bool
    posture_ok: bool
    posture_reason: str
    alerts: List[str] = field(default_factory=list)
    break_due: bool = False
    distraction_score: float = 0.0
    head_offset_score: float = 0.0
    torso_lean_degrees: float = 0.0
    shoulder_slope_score: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RuntimeState:
    is_running: bool = False
    started_at: Optional[str] = None
    last_error: Optional[str] = None
    last_analysis: Optional[FrameAnalysis] = None

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        if self.last_analysis is not None:
            payload["last_analysis"] = self.last_analysis.to_dict()
        return payload
