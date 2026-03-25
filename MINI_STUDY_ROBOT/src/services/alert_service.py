import logging
import queue
import threading
import time
from typing import Dict

from src.core.config import CONFIG

LOGGER = logging.getLogger(__name__)

try:
    import pyttsx3
except Exception:  # pragma: no cover - optional dependency/runtime support
    pyttsx3 = None


class AlertService:
    """Dispatches alert messages with cooldown and optional voice output."""

    def __init__(self) -> None:
        self._last_sent_at: Dict[str, float] = {}
        self._lock = threading.Lock()
        self._voice_engine = None
        self._voice_queue: "queue.Queue[str]" = queue.Queue()
        self._voice_thread = None

        if pyttsx3 is not None:
            try:
                self._voice_engine = pyttsx3.init()
                self._voice_thread = threading.Thread(
                    target=self._voice_worker,
                    daemon=True,
                    name="voice-alert-worker",
                )
                self._voice_thread.start()
            except Exception as exc:  # pragma: no cover - machine-specific runtime issue
                LOGGER.warning("Voice engine unavailable: %s", exc)
                self._voice_engine = None

    def send_alert(self, category: str, message: str) -> bool:
        now = time.monotonic()
        with self._lock:
            previous = self._last_sent_at.get(category, 0.0)
            if now - previous < CONFIG.alert_cooldown_seconds:
                return False
            self._last_sent_at[category] = now

        LOGGER.warning("ALERT [%s] %s", category, message)
        if self._voice_engine is not None:
            self._voice_queue.put(message)
        return True

    def _voice_worker(self) -> None:
        while True:
            message = self._voice_queue.get()
            try:
                if self._voice_engine is not None:
                    self._voice_engine.say(message)
                    self._voice_engine.runAndWait()
            except Exception as exc:  # pragma: no cover - machine-specific runtime issue
                LOGGER.warning("Voice alert failed: %s", exc)
            finally:
                self._voice_queue.task_done()
