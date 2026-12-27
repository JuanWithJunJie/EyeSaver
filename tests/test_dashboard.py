import importlib
import runpy
import sys
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pytest

import main
from eyesaver import config, dashboard
from eyesaver.dashboard import Dashboard
from eyesaver.desktop import Tray


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Dashboard:
    clock = Mock(return_value=0.0)
    monkeypatch.setattr(dashboard, "time", Mock(monotonic=clock))
    ui = Mock()
    ui.CTkLabel.side_effect = lambda *args, **kwargs: Mock()
    ui.CTkEntry.side_effect = lambda *args, **kwargs: Mock()
    ui.CTkButton.side_effect = lambda *args, **kwargs: Mock()
    return Dashboard(ui, Mock(), Tray(), tmp_path / "config.json")


def test_settings_validation_and_save(app: Dashboard) -> None:
    app.work.get.return_value = "0"
    app.rest.get.return_value = "5"
    app.sound.get.return_value = False
    app.save_settings()
    assert not app.path.exists()
    assert "1440" in app.feedback.configure.call_args.kwargs["text"]
    app.work.get.return_value = "2"
    app.save_settings()
    assert config.load(app.path) == app.config == config.Config(2, 5, False)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config, "save", Mock(side_effect=PermissionError))
        app.work.get.return_value = "10"
        app.save_settings()
        assert app.config.work_duration == 2
        assert "写入失败" in app.feedback.configure.call_args.kwargs["text"]


def test_repeated_reminders_and_daily_reset(
    app: Dashboard, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.config = config.Config(1, 4, True, config.Stats(12, 4, "2000-01-01"))
    clock = Mock(return_value=59.99)
    monkeypatch.setattr(dashboard, "time", Mock(monotonic=clock))
    app.update()
    assert app.config.stats == config.Stats(12, 0, date.today().isoformat())
    app.window.bell.assert_not_called()
    clock.return_value = 60
    app.update()
    app.window.bell.assert_called_once()
    app.window.lift.assert_called_once()
    assert config.load(app.path).stats == config.Stats(13, 1, date.today().isoformat())
    assert "休息 4 分钟" in app.message.configure.call_args.kwargs["text"]
    app.bar.set.assert_called_with(0.0)
    clock.return_value = 75
    app.update()
    app.message.configure.assert_called_with(text="")
    app.bar.set.assert_called_with(0.25)
    clock.return_value = 120
    with monkeypatch.context() as patch:
        patch.setattr(config, "save", Mock(side_effect=OSError))
        app.update()
    assert app.config.stats.total_rests == 14
    assert app.window.bell.call_count == 2
    clock.return_value = 180
    app.update()
    assert config.load(app.path).stats.total_rests == 15
    assert app.window.after.call_count == 5


def test_silent_tray_notification(app: Dashboard, monkeypatch: pytest.MonkeyPatch) -> None:
    app.config = config.Config(sound_enabled=False)
    notify = Mock(return_value=True)
    monkeypatch.setattr(app.tray, "notify", notify)
    app.remind()
    notify.assert_called_once()
    app.window.bell.assert_not_called()
    app.window.lift.assert_not_called()


def test_invalid_profile_stays_read_only(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(b"{")
    app = Dashboard(Mock(), Mock(), Tray(), path)
    assert app.read_only
    app.remind()
    assert app.config.stats.total_rests == 1
    assert path.read_bytes() == b"{"


def test_command_dispatch_and_quit(app: Dashboard) -> None:
    app.tray.commands.put("show")
    app.tray.commands.put("toggle")
    app.update()
    app.window.lift.assert_called_once()
    assert app.timer.paused
    app.pause.configure.assert_called_with(text="继续计时")
    app.tray.commands.put("quit")
    app.update()
    app.update()
    app.window.quit.assert_called_once()
    app.window.after.assert_called_once()
    app.cancel()
    app.window.after_cancel.assert_not_called()


def test_hide_only_with_live_tray(app: Dashboard, monkeypatch: pytest.MonkeyPatch) -> None:
    app.update()
    with monkeypatch.context() as patch:
        patch.setattr(Tray, "active", True)
        app.hide_or_quit()
        app.window.withdraw.assert_called_once()
        assert not app.closed
    app.hide_or_quit()
    assert app.closed
    app.cancel()
    app.cancel()
    app.window.after_cancel.assert_called_once_with(app.window.after.return_value)


def test_no_import_side_effects(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    before = sys.path.copy()
    importlib.reload(main)
    assert sys.path == before
    assert not list(tmp_path.iterdir())
    assert main.main() == 1


@pytest.mark.parametrize("fail", [True, False])
def test_main_lifecycle(fail: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ui = Mock()
    window = ui.CTk.return_value
    if fail:
        window.mainloop.side_effect = RuntimeError("broken loop")
    monkeypatch.setitem(sys.modules, "customtkinter", ui)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(Tray, "start", Mock())
    close = Mock()
    monkeypatch.setattr(Tray, "close", close)
    with pytest.raises(SystemExit) as result:
        runpy.run_path(main.__file__, run_name="__main__")
    assert result.value.code == int(fail)
    window.after_cancel.assert_called_once()
    window.destroy.assert_called_once()
    close.assert_called_once()


def test_display_unavailable(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    ui = Mock()
    ui.CTk.side_effect = RuntimeError("no display")
    monkeypatch.setitem(sys.modules, "customtkinter", ui)
    assert main.main() == 1
    assert "no display" in caplog.text
    assert "Traceback" not in caplog.text
