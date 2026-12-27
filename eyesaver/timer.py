"""Single-owner focus clock. The caller supplies monotonic seconds."""

from dataclasses import dataclass


@dataclass(slots=True)
class Timer:
    started: float
    paused_at: float | None = None

    @property
    def paused(self) -> bool:
        return self.paused_at is not None

    def toggle(self, now: float) -> None:
        if self.paused_at is None:
            self.paused_at = now
        else:
            self.started += now - self.paused_at
            self.paused_at = None

    def elapsed(self, now: float) -> int:
        end = now if self.paused_at is None else self.paused_at
        return max(0, int(end - self.started))

    def tick(self, now: float, minutes: int) -> bool:
        """Coalesce missed intervals after sleep into one reminder."""
        if self.paused or self.elapsed(now) < minutes * 60:
            return False
        self.started = now
        return True
