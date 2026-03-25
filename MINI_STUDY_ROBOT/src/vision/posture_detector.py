import math
from typing import Dict, Tuple

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from src.core.config import CONFIG


class PostureDetector:
    """Analyzes pose landmarks to determine whether posture is acceptable."""

    def __init__(self, min_confidence: float = 0.5) -> None:
        options = vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(
                model_asset_path=str(CONFIG.pose_landmarker_model_path)
            ),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=min_confidence,
            min_pose_presence_confidence=min_confidence,
            min_tracking_confidence=min_confidence,
        )
        self._pose_landmarker = vision.PoseLandmarker.create_from_options(options)
        self._landmarks = vision.PoseLandmark

    def analyze(self, frame_rgb) -> Tuple[bool, str, Dict[str, float], object]:
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        results = self._pose_landmarker.detect(image)
        if not results.pose_landmarks:
            return False, "Pose not detected", self._default_metrics(), results

        lm = results.pose_landmarks[0]
        left_shoulder = lm[self._landmarks.LEFT_SHOULDER]
        right_shoulder = lm[self._landmarks.RIGHT_SHOULDER]
        left_hip = lm[self._landmarks.LEFT_HIP]
        right_hip = lm[self._landmarks.RIGHT_HIP]
        nose = lm[self._landmarks.NOSE]

        shoulder_mid_x = (left_shoulder.x + right_shoulder.x) / 2
        shoulder_mid_y = (left_shoulder.y + right_shoulder.y) / 2
        hip_mid_x = (left_hip.x + right_hip.x) / 2
        hip_mid_y = (left_hip.y + right_hip.y) / 2

        shoulder_slope = abs(left_shoulder.y - right_shoulder.y)
        head_offset = abs(nose.x - shoulder_mid_x)
        torso_angle = abs(math.degrees(math.atan2(hip_mid_x - shoulder_mid_x, hip_mid_y - shoulder_mid_y)))

        posture_ok = True
        reason = "Posture looks good"

        if shoulder_slope > CONFIG.shoulder_slope_threshold:
            posture_ok = False
            reason = "Shoulders are uneven"
        elif head_offset > CONFIG.head_offset_threshold:
            posture_ok = False
            reason = "Head is leaning away from center"
        elif torso_angle > CONFIG.torso_lean_threshold_degrees:
            posture_ok = False
            reason = "Torso is leaning"

        metrics = {
            "shoulder_slope_score": shoulder_slope,
            "head_offset_score": head_offset,
            "torso_lean_degrees": torso_angle,
        }
        return posture_ok, reason, metrics, results

    def draw(self, frame_bgr, results) -> None:
        if not results or not results.pose_landmarks:
            return

        height, width = frame_bgr.shape[:2]
        for landmarks in results.pose_landmarks:
            for landmark in landmarks:
                cv2.circle(
                    frame_bgr,
                    (int(landmark.x * width), int(landmark.y * height)),
                    3,
                    (255, 200, 0),
                    -1,
                )

            connections = [
                (self._landmarks.LEFT_SHOULDER, self._landmarks.RIGHT_SHOULDER),
                (self._landmarks.LEFT_SHOULDER, self._landmarks.LEFT_HIP),
                (self._landmarks.RIGHT_SHOULDER, self._landmarks.RIGHT_HIP),
                (self._landmarks.LEFT_HIP, self._landmarks.RIGHT_HIP),
                (self._landmarks.NOSE, self._landmarks.LEFT_SHOULDER),
                (self._landmarks.NOSE, self._landmarks.RIGHT_SHOULDER),
            ]
            for start_idx, end_idx in connections:
                start = landmarks[start_idx]
                end = landmarks[end_idx]
                cv2.line(
                    frame_bgr,
                    (int(start.x * width), int(start.y * height)),
                    (int(end.x * width), int(end.y * height)),
                    (255, 120, 0),
                    2,
                )

    def _default_metrics(self) -> Dict[str, float]:
        return {
            "shoulder_slope_score": 0.0,
            "head_offset_score": 0.0,
            "torso_lean_degrees": 0.0,
        }
