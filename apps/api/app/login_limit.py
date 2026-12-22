import math
from datetime import datetime, timedelta
from threading import Lock

from app.clock import Clock

MAX_FAILURES = 5
WINDOW = timedelta(minutes=1)


class LoginLimiter:
    """Failed logins per email, in memory: the API runs as a single process."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._lock = Lock()
        self._attempts: dict[str, list[datetime]] = {}
        self._next_sweep = clock() + WINDOW

    def start_attempt(self, email: str) -> int | None:
        """Count an attempt, or return the seconds to wait when the email is blocked.

        The attempt counts as failed until `clear` is called, so simultaneous requests cannot
        get past the limit.
        """
        with self._lock:
            now = self._clock()
            self._sweep(now)
            recent = [at for at in self._attempts.get(email, []) if at + WINDOW > now]
            if len(recent) >= MAX_FAILURES:
                return math.ceil((recent[0] + WINDOW - now).total_seconds())
            self._attempts[email] = [*recent, now]
            return None

    def clear(self, email: str) -> None:
        with self._lock:
            self._attempts.pop(email, None)

    def _sweep(self, now: datetime) -> None:
        """Forget old emails once per window, so the memory does not grow without end."""
        if now < self._next_sweep:
            return
        self._attempts = {
            email: attempts
            for email, attempts in self._attempts.items()
            if attempts[-1] + WINDOW > now
        }
        self._next_sweep = now + WINDOW
