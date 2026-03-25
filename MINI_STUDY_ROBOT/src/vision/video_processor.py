import time
from typing import List, Tuple

import cv2

from src.core.config import CONFIG
from src.models.detection import FrameAnalysis
from src.services.alert_service import AlertService
from src.services.reminder_service import ReminderService
from src.vision.distraction_detector import DistractionDetector
from src.vision.face_detector import FaceDetector
from src.vision.posture_detector import PostureDetector


class VideoProcessor:
    """Runs frame-level analysis and overlays annotations for the study monitor."""

    def __init__(
        self,
        alert_service: AlertService,
        reminder_service: ReminderService,
    ) -> None:
        self._alert_service = alert_service
        self._reminder_service = reminder_service
        self._face_detector = FaceDetector()
        self._posture_detector = PostureDetector()
        self._distraction_detector = DistractionDetector()

        self._face_missing_since = None
        self._bad_posture_since = None
        self._looking_away_since = None

    def reset_session(self) -> None:
        self._reminder_service.reset()
        self._face_missing_since = None
        self._bad_posture_since = None
        self._looking_away_since = None

    def process_frame(self, frame_bgr) -> Tuple[FrameAnalysis, object]:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        frame_rgb.flags.writeable = False

        face_present, face_results = self._face_detector.detect(frame_rgb)
        posture_ok, posture_reason, posture_metrics, pose_results = self._posture_detector.analyze(frame_rgb)
        looking_away, distraction_score, _ = self._distraction_detector.analyze(face_results)

        frame_rgb.flags.writeable = True
        annotated_frame = frame_bgr.copy()
        self._face_detector.draw(annotated_frame, face_results)
        self._posture_detector.draw(annotated_frame, pose_results)

        alerts = self._evaluate_alerts(
            face_present=face_present,
            posture_ok=posture_ok,
            looking_away=looking_away,
        )

        break_due = self._reminder_service.is_break_due()
        if break_due and self._alert_service.send_alert("break_reminder", "Time to take a short study break."):
            alerts.append("Break reminder")

        analysis = FrameAnalysis(
            face_present=face_present,
            looking_away=looking_away,
            posture_ok=posture_ok,
            posture_reason=posture_reason,
            alerts=alerts,
            break_due=break_due,
            distraction_score=distraction_score,
            head_offset_score=posture_metrics["head_offset_score"],
            torso_lean_degrees=posture_metrics["torso_lean_degrees"],
            shoulder_slope_score=posture_metrics["shoulder_slope_score"],
        )

        self._draw_status_panel(annotated_frame, analysis)
        return analysis, annotated_frame

    def _evaluate_alerts(self, face_present: bool, posture_ok: bool, looking_away: bool) -> List[str]:
        alerts: List[str] = []
        now = time.monotonic()

        if face_present:
            self._face_missing_since = None
        else:
            self._face_missing_since = self._face_missing_since or now
            if now - self._face_missing_since >= CONFIG.face_absence_alert_seconds:
                if self._alert_service.send_alert("face_absent", "Face not detected. Please return to your desk."):
                    alerts.append("Face not detected")

        if posture_ok:
            self._bad_posture_since = None
        else:
            self._bad_posture_since = self._bad_posture_since or now
            if now - self._bad_posture_since >= CONFIG.bad_posture_alert_seconds:
                if self._alert_service.send_alert("bad_posture", "Please correct your posture."):
                    alerts.append("Bad posture detected")

        if looking_away:
            self._looking_away_since = self._looking_away_since or now
            if now - self._looking_away_since >= CONFIG.distraction_alert_seconds:
                if self._alert_service.send_alert("distraction", "You seem distracted. Please focus on your study session."):
                    alerts.append("Distraction detected")
        else:
            self._looking_away_since = None

        return alerts

    def _draw_status_panel(self, frame, analysis: FrameAnalysis) -> None:
        cv2.rectangle(frame, (10, 10), (470, 185), (20, 20, 20), -1)
        cv2.putText(frame, f"Face Present: {analysis.face_present}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(frame, f"Looking Away: {analysis.looking_away}", (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(frame, f"Posture OK: {analysis.posture_ok}", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(frame, f"Posture: {analysis.posture_reason}", (20, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        cv2.putText(frame, f"Distraction Score: {analysis.distraction_score:.2f}", (20, 155), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        if analysis.alerts:
            cv2.putText(
                frame,
                ", ".join(analysis.alerts),
                (20, 180),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 255),
                2,
            )
