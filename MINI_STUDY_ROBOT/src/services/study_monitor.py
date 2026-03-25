import logging
import threading
import time
from datetime import datetime
from typing import Generator, Optional, Tuple

import cv2

from src.core.config import CONFIG
from src.models.detection import RuntimeState
from src.services.alert_service import AlertService
from src.services.reminder_service import ReminderService
from src.vision.video_processor import VideoProcessor

LOGGER = logging.getLogger(__name__)


class StudyMonitor:
    """Owns the webcam loop and exposes runtime-safe status APIs."""

    def __init__(self) -> None:
        self._state = RuntimeState()
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._latest_frame: Optional[bytes] = None
        self._processor = VideoProcessor(AlertService(), ReminderService())

    def start(self, camera_index: int = 0) -> Tuple[bool, str]:
        with self._lock:
            if self._state.is_running:
                return False, "Monitor is already running."

        if not self._camera_available(camera_index):
            self._set_error("Unable to open webcam.")
            return False, "Unable to open webcam."

        with self._lock:
            self._stop_event.clear()
            self._state.is_running = True
            self._state.started_at = datetime.utcnow().isoformat()
            self._state.last_error = None
            self._latest_frame = None
            self._state.last_analysis = None
            self._thread = threading.Thread(
                target=self._run_loop,
                args=(camera_index,),
                daemon=True,
                name="study-monitor-thread",
            )
            self._thread.start()
            return True, "Monitor started."

    def stop(self) -> Tuple[bool, str]:
        with self._lock:
            if not self._state.is_running:
                return False, "Monitor is not running."
            self._stop_event.set()

        if self._thread is not None:
            self._thread.join(timeout=3.0)

        with self._lock:
            self._state.is_running = False
        return True, "Monitor stopped."

    def get_status(self) -> dict:
        with self._lock:
            return self._state.to_dict()

    def frame_generator(self) -> Generator[bytes, None, None]:
        while True:
            with self._lock:
                is_running = self._state.is_running
                frame = self._latest_frame

            if not is_running:
                time.sleep(0.2)
                continue

            if frame is not None:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
                )
            time.sleep(max(1.0 / CONFIG.target_fps, 0.05))

    def _run_loop(self, camera_index: int) -> None:
        cap = cv2.VideoCapture(camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG.frame_height)

        if not cap.isOpened():
            self._set_error("Unable to open webcam.")
            self._mark_stopped()
            return

        self._processor.reset_session()

        try:
            while not self._stop_event.is_set():
                ok, frame = cap.read()
                if not ok or frame is None:
                    self._set_error("Failed to read frame from webcam.")
                    break

                analysis, annotated_frame = self._processor.process_frame(frame)
                encoded = self._encode_frame(annotated_frame)

                with self._lock:
                    self._state.last_analysis = analysis
                    self._latest_frame = encoded

                time.sleep(max(1.0 / CONFIG.target_fps, 0.01))
        except Exception as exc:
            LOGGER.exception("Monitoring loop crashed.")
            self._set_error(str(exc))
        finally:
            cap.release()
            self._mark_stopped()

    def _encode_frame(self, frame) -> Optional[bytes]:
        ok, buffer = cv2.imencode(
            ".jpg",
            frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), CONFIG.mjpeg_quality],
        )
        return buffer.tobytes() if ok else None

    def _set_error(self, message: str) -> None:
        with self._lock:
            self._state.last_error = message

    def _mark_stopped(self) -> None:
        with self._lock:
            self._state.is_running = False
            self._latest_frame = None

    def _camera_available(self, camera_index: int) -> bool:
        cap = cv2.VideoCapture(camera_index)
        try:
            if not cap.isOpened():
                return False

            ok, frame = cap.read()
            return bool(ok and frame is not None)
        finally:
            cap.release()
