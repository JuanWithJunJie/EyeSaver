import json
import os
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pytest

from eyesaver.config import (
    MAX_BYTES,
    MAX_COUNT,
    Config,
    Stats,
    default_path,
    load,
    save,
)


def test_profile_is_independent_of_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("config.json").write_text('{"work_duration": 2}', encoding="utf-8")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "profile")
    path = default_path()
    assert path == tmp_path / "profile" / ".eyesaver" / "config.json"
    assert load(path) == Config()
    assert not path.parent.exists()
    assert load(path).stats is not load(path).stats


def test_atomic_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "new" / "config.json"
    initial = Config(stats=Stats(3, 2, "2024-02-29"))
    save(path, initial)
    assert load(path) == initial
    updated = initial.settings(" 1 ", "1440", False)
    save(path, updated)
    assert load(path) == Config(1, 1440, False, initial.stats)
    assert list(path.parent.iterdir()) == [path]
    if os.name == "posix":
        assert path.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize("operation", ["fsync", "replace"])
def test_write_failure_preserves_previous_file(
    operation: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "config.json"
    save(path, Config())
    monkeypatch.setattr(os, operation, Mock(side_effect=OSError))
    with pytest.raises(OSError):
        save(path, Config(1))
    assert load(path) == Config()
    assert list(tmp_path.iterdir()) == [path]


def test_nested_defaults_and_size_limit(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    raw = b'{"stats":{"total_rests": 7}}'.ljust(MAX_BYTES)
    path.write_bytes(raw)
    assert load(path) == Config(stats=Stats(7))
    path.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="too large"):
        load(path)


@pytest.mark.parametrize(
    "raw",
    [
        b"null",
        b"[]",
        b"{",
        b"\xff",
        b"[" * 4000 + b"]" * 4000,
        b'{"stats": null}',
        b'{"stats": {"unknown": 1}}',
        b'{"unknown": 0}',
        b'{"work_duration": 1, "work_duration": 2}',
        b'{"stats":{"total_rests":1,"total_rests":2}}',
        b'{"stats":{"last_reset_date":"2025-02-29"}}',
        b'{"stats":{"last_reset_date":"20250228"}}',
        b'{"stats":{"last_reset_date":null}}',
        b'{"stats":{"today_rests":2,"total_rests":1}}',
        b'{"stats":{"total_rests":9223372036854775808}}',
        b'{"stats":{"total_rests":true}}',
        b'{"stats":{"today_rests":-1}}',
        b'{"sound_enabled":1}',
        b'{"sound_enabled":"false"}',
    ],
)
def test_bad_data_is_not_rewritten(tmp_path: Path, raw: bytes) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        load(path)
    assert path.read_bytes() == raw


@pytest.mark.parametrize("key", ["work_duration", "rest_duration"])
@pytest.mark.parametrize("value", [False, True, 0, -1, 1441, None, "1", 1.0, [], {}])
def test_minute_bounds(tmp_path: Path, key: str, value: object) -> None:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({key: value}), encoding="utf-8")
    with pytest.raises(ValueError):
        load(path)


@pytest.mark.parametrize("bad", ["", "0", "-1", "+2", "1.2", "1_0", "１２", "1" * 5000, "1441"])
def test_invalid_settings(bad: str) -> None:
    with pytest.raises(ValueError):
        Config().settings("5", bad, True)


def test_non_regular_file(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        load(tmp_path)
    with pytest.raises(OSError):
        save(tmp_path, Config())


@pytest.mark.skipif(os.name == "nt", reason="Windows symlinks require elevated permissions")
def test_symlink(tmp_path: Path) -> None:
    dest = tmp_path / "settings"
    dest.write_bytes(b"{}")
    link = tmp_path / "link"
    link.symlink_to(dest)
    with pytest.raises(OSError):
        load(link)
    with pytest.raises(OSError):
        save(link, Config())
    assert dest.read_bytes() == b"{}"


def test_rollover_and_saturation() -> None:
    stats = Stats(7, 2, "2025-12-31")
    assert stats.for_day(date(2025, 12, 31)) is stats
    assert stats.for_day(date(2026, 1, 1)).increment() == Stats(8, 1, "2026-01-01")
    saturated = Stats(MAX_COUNT, MAX_COUNT, "2026-01-01")
    assert saturated.increment() == saturated
