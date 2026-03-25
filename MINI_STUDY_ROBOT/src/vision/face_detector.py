from typing import Tuple

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from src.core.config import CONFIG


class FaceDetector:
    """Detects face landmarks and face presence from a single frame."""

    def __init__(self, min_confidence: float = 0.5) -> None:
        options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(
                model_asset_path=str(CONFIG.face_landmarker_model_path)
            ),
            running_mode=vision.RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=min_confidence,
            min_face_presence_confidence=min_confidence,
            min_tracking_confidence=min_confidence,
        )
        self._face_landmarker = vision.FaceLandmarker.create_from_options(options)

    def detect(self, frame_rgb) -> Tuple[bool, object]:
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        results = self._face_landmarker.detect(image)
        has_face = bool(results.face_landmarks)
        return has_face, results

    def draw(self, frame_bgr, results) -> None:
        if not results or not results.face_landmarks:
            return

        height, width = frame_bgr.shape[:2]
        for face_landmarks in results.face_landmarks:
            xs = [landmark.x for landmark in face_landmarks]
            ys = [landmark.y for landmark in face_landmarks]
            x_min = max(int(min(xs) * width), 0)
            y_min = max(int(min(ys) * height), 0)
            x_max = min(int(max(xs) * width), width - 1)
            y_max = min(int(max(ys) * height), height - 1)

            cv2.rectangle(frame_bgr, (x_min, y_min), (x_max, y_max), (0, 255, 0), 2)
            for index in (1, 33, 263):
                landmark = face_landmarks[index]
                cv2.circle(
                    frame_bgr,
                    (int(landmark.x * width), int(landmark.y * height)),
                    2,
                    (0, 255, 255),
                    -1,
                )
