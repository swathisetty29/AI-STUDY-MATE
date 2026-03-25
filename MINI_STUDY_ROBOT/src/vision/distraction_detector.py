from typing import Tuple

from src.core.config import CONFIG


class DistractionDetector:
    """Uses face landmarks to estimate whether the user is looking away."""

    def analyze(self, face_results) -> Tuple[bool, float, object]:
        if not face_results or not face_results.face_landmarks:
            return False, 0.0, face_results

        face_landmarks = face_results.face_landmarks[0]
        left_eye = face_landmarks[33]
        right_eye = face_landmarks[263]
        nose_tip = face_landmarks[1]

        eye_mid_x = (left_eye.x + right_eye.x) / 2
        eye_distance = max(abs(right_eye.x - left_eye.x), 1e-6)
        normalized_offset = abs(nose_tip.x - eye_mid_x) / eye_distance

        looking_away = normalized_offset > CONFIG.distraction_threshold
        return looking_away, normalized_offset, face_results
