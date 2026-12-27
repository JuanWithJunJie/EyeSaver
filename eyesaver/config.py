"""Validated settings and atomic, per-user JSON persistence."""

import json
import os
import stat
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

MAX_BYTES = 64 * 1024
MAX_MINUTES = 1440
MAX_COUNT = 2**63 - 1


def default_path() -> Path:
    return Path.home() / ".eyesaver" / "config.json"


def check_number(value: object, minimum: int, maximum: int) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"Expected an integer from {minimum} to {maximum}")


@dataclass(frozen=True, slots=True)
class Stats:
    total_rests: int = 0
    today_rests: int = 0
    last_reset_date: str = ""

    def __post_init__(self) -> None:
        check_number(self.total_rests, 0, MAX_COUNT)
        check_number(self.today_rests, 0, self.total_rests)
        stamp = self.last_reset_date
        if not isinstance(stamp, str) or (
            stamp and date.fromisoformat(stamp).isoformat() != stamp
        ):
            raise ValueError("Invalid reset date")

    def for_day(self, today: date) -> "Stats":
        stamp = today.isoformat()
        if stamp == self.last_reset_date:
            return self
        return Stats(self.total_rests, 0, stamp)

    def increment(self) -> "Stats":
        return Stats(
            min(MAX_COUNT, self.total_rests + 1),
            min(MAX_COUNT, self.today_rests + 1),
            self.last_reset_date,
        )


@dataclass(frozen=True, slots=True)
class Config:
    work_duration: int = 50
    rest_duration: int = 5
    sound_enabled: bool = True
    stats: Stats = field(default_factory=Stats)

    def __post_init__(self) -> None:
        check_number(self.work_duration, 1, MAX_MINUTES)
        check_number(self.rest_duration, 1, MAX_MINUTES)
        if not isinstance(self.sound_enabled, bool) or not isinstance(self.stats, Stats):
            raise ValueError("Invalid sound setting or statistics")

    def settings(self, work: str, rest: str, sound: bool) -> "Config":
        minutes = [work.strip(), rest.strip()]
        if not all(s.isascii() and s.isdecimal() and len(s) <= 4 for s in minutes):
            raise ValueError("Expected minutes")
        return replace(
            self, work_duration=int(work), rest_duration=int(rest), sound_enabled=sound
        )


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate config key")
    return result


def regular_file(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(mode):
        raise OSError("Expected a regular configuration file")
    return True


def load(path: Path) -> Config:
    if not regular_file(path):
        return Config()
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Configuration is too large")
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)
        if not isinstance(obj, dict):
            raise ValueError("Expected a JSON object")
        stats = Stats(**obj.pop("stats", {}))
        return Config(stats=stats, **obj)
    except (RecursionError, TypeError) as exc:
        raise ValueError("Invalid configuration structure") from exc


def save(path: Path, config: Config) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    regular_file(path)
    with NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete_on_close=False
    ) as temp:
        json.dump(asdict(config), temp, indent=2)
        temp.flush()
        os.fsync(temp.fileno())
        temp.close()
        os.replace(temp.name, path)
