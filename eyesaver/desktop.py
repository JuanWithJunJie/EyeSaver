"""Optional Windows tray. Only the Tk thread controls application state."""

import logging
import sys
from collections.abc import Callable
from queue import SimpleQueue
from threading import Event, Thread
from typing import Any, Literal

type Command = Literal["show", "toggle", "quit"]
log = logging.getLogger(__name__)


def beep(fallback: Callable[[], None]) -> None:
    try:
        if sys.platform == "win32":
            import winsound

            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        else:
            fallback()
    except Exception:
        log.warning("Sound unavailable", exc_info=True)


class Tray:
    def __init__(self) -> None:
        self.commands: SimpleQueue[Command] = SimpleQueue()
        self._ready = Event()
        self._closing = Event()
        self._thread: Thread | None = None
        self._icon: Any = None

    def start(self) -> None:
        # Tk owns the main thread. Only the Windows backend supports our worker model.
        if sys.platform != "win32":
            return
        try:
            from PIL import Image, ImageDraw
            from pystray import Icon, Menu, MenuItem

            image = Image.new("RGB", (64, 64), "blue")
            draw = ImageDraw.Draw(image)
            draw.rectangle((32, 0, 63, 31), fill="white")
            draw.rectangle((0, 32, 31, 63), fill="white")
            self._icon = Icon(
                "EyeSaver",
                image,
                "护眼提醒",
                Menu(
                    MenuItem("打开主面板", lambda: self.commands.put("show"), default=True),
                    MenuItem("暂停/继续", lambda: self.commands.put("toggle")),
                    MenuItem("退出", lambda: self.commands.put("quit")),
                ),
            )
            worker = Thread(target=self._run, name="EyeSaver tray", daemon=True)
            worker.start()
            self._thread = worker
        except Exception:
            log.warning("Tray unavailable", exc_info=True)

    def _setup(self, icon: Any) -> None:
        try:
            icon.visible = True
            self._ready.set()
        except Exception:
            log.warning("Cannot show tray icon", exc_info=True)
            self._stop()
            return
        if self._closing.is_set():
            self._stop()

    def _run(self) -> None:
        try:
            self._icon.run(setup=self._setup)
        except Exception:
            log.warning("Tray stopped unexpectedly", exc_info=True)
        finally:
            self._closing.set()
            self._ready.clear()
            self.commands.put("show")

    @property
    def active(self) -> bool:
        return self._ready.is_set() and not self._closing.is_set()

    def notify(self, message: str) -> bool:
        if self.active:
            try:
                self._icon.notify(message, "护眼提醒")
                return True
            except Exception:
                log.warning("Tray notification failed", exc_info=True)
        return False

    def _stop(self) -> None:
        try:
            self._icon.stop()
        except Exception:
            log.warning("Unable to stop tray", exc_info=True)

    def close(self) -> None:
        self._closing.set()
        if self._ready.is_set():
            self._stop()
        if self._thread is not None:
            self._thread.join(timeout=2)
            if self._thread.is_alive():
                log.warning("Tray did not stop within two seconds")
