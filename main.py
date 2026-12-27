"""Run the desktop application without importing graphical backends on import."""

import logging
from contextlib import ExitStack
from multiprocessing import freeze_support

from eyesaver.config import default_path
from eyesaver.dashboard import Dashboard
from eyesaver.desktop import Tray


def main() -> int:
    freeze_support()
    try:
        import customtkinter as ui

        window = ui.CTk()
    except Exception as exc:
        logging.error("EyeSaver requires a graphical desktop and CustomTkinter (%s)", exc)
        return 1

    try:
        with ExitStack() as cleanup:
            cleanup.callback(window.destroy)
            tray = Tray()
            cleanup.callback(tray.close)
            dashboard = Dashboard(ui, window, tray, default_path())
            cleanup.callback(dashboard.cancel)
            tray.start()
            dashboard.update()
            window.mainloop()
    except Exception:
        logging.exception("EyeSaver desktop session failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
