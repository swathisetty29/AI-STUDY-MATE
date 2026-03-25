import time

from src.core.config import CONFIG


class ReminderService:
    """Tracks elapsed time and decides when a break reminder is due."""

    def __init__(self) -> None:
        self._started_at = time.monotonic()
        self._last_break_reminder_at = 0.0

    def reset(self) -> None:
        self._started_at = time.monotonic()
        self._last_break_reminder_at = 0.0

    def is_break_due(self) -> bool:
        now = time.monotonic()
        interval_seconds = CONFIG.break_reminder_minutes * 60
        due = (now - self._started_at) >= interval_seconds
        if not due:
            return False

        if now - self._last_break_reminder_at < interval_seconds:
            return False

        self._last_break_reminder_at = now
        return True
