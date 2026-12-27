import sys
from threading import Event
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from eyesaver import desktop
from eyesaver.desktop import Tray, beep


@pytest.fixture
def windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(desktop, "sys", SimpleNamespace(platform="win32"))


def test_non_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(desktop, "sys", SimpleNamespace(platform="linux"))
    tray = Tray()
    tray.start()
    assert not tray.active
    assert not tray.notify("rest")
    tray.close()
    bell = Mock()
    beep(bell)
    bell.assert_called_once()
    bell.side_effect = RuntimeError
    beep(bell)


@pytest.mark.usefixtures("windows")
def test_windows_sound(monkeypatch: pytest.MonkeyPatch) -> None:
    sound = Mock()
    fallback = Mock()
    beep(fallback)
    monkeypatch.setitem(sys.modules, "winsound", sound)
    beep(fallback)
    sound.MessageBeep.assert_called_once_with(sound.MB_ICONASTERISK)
    fallback.assert_not_called()


@pytest.mark.usefixtures("windows")
def test_missing_dependencies() -> None:
    tray = Tray()
    tray.start()
    tray.close()
    assert not tray.active


@pytest.fixture
def backend(windows: None, monkeypatch: pytest.MonkeyPatch) -> Mock:
    icons = Mock()
    monkeypatch.setitem(sys.modules, "pystray", icons)
    monkeypatch.setitem(sys.modules, "PIL", Mock())
    return icons


def test_tray_callbacks_and_shutdown(backend: Mock) -> None:
    started = Event()
    stopped = Event()
    icon = backend.Icon.return_value

    def run(setup: Any) -> None:
        setup(icon)
        started.set()
        stopped.wait(3)

    icon.run.side_effect = run
    icon.stop.side_effect = stopped.set
    tray = Tray()
    tray.start()
    try:
        assert started.wait(2)
        assert tray.active
        for call, command in zip(
            backend.MenuItem.call_args_list, ("show", "toggle", "quit"), strict=True
        ):
            call.args[1]()
            assert tray.commands.get_nowait() == command
        assert tray.notify("hello")
        icon.notify.assert_called_once_with("hello", "护眼提醒")
        icon.notify.side_effect = RuntimeError
        assert not tray.notify("retry")
    finally:
        tray.close()
    icon.stop.assert_called_once()
    assert not tray.active
    assert tray.commands.get_nowait() == "show"


def test_worker_ends_before_setup(backend: Mock) -> None:
    backend.Icon.return_value.run.side_effect = RuntimeError
    tray = Tray()
    tray.start()
    tray.close()
    assert tray.commands.get_nowait() == "show"
    assert not tray.active


def test_close_during_startup(backend: Mock, monkeypatch: pytest.MonkeyPatch) -> None:
    worker = Mock()
    monkeypatch.setattr(desktop, "Thread", Mock(return_value=worker))
    tray = Tray()
    tray.start()
    tray.close()
    worker.join.assert_called_once_with(timeout=2)
    icon = backend.Icon.return_value
    icon.stop.side_effect = RuntimeError
    tray._setup(icon)
    icon.stop.assert_called_once()
    assert not tray.active


def test_tray_visibility_failure(backend: Mock, monkeypatch: pytest.MonkeyPatch) -> None:
    class Unavailable:
        __slots__ = ()

    monkeypatch.setattr(desktop, "Thread", Mock())
    tray = Tray()
    tray.start()
    tray._setup(Unavailable())
    backend.Icon.return_value.stop.assert_called_once()
    assert not tray.active
