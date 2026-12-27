"""Tk dashboard and settings, updated from one event loop."""

import logging
import time
from dataclasses import replace
from datetime import date
from pathlib import Path
from queue import Empty
from typing import Any

from . import config
from .desktop import Tray, beep
from .timer import Timer

log = logging.getLogger(__name__)


class Dashboard:
    def __init__(self, ui: Any, window: Any, tray: Tray, path: Path) -> None:
        self.window = window
        self.tray = tray
        self.path = path
        self.timer = Timer(time.monotonic())
        self.job: str | None = None
        self.closed = False
        self.read_only = False
        try:
            self.config = config.load(path)
        except (OSError, ValueError):
            log.warning("Cannot load configuration", exc_info=True)
            self.config = config.Config()
            self.read_only = True

        window.title("Eye Saver")
        window.protocol("WM_DELETE_WINDOW", self.hide_or_quit)
        ui.CTkLabel(window, text="Eye Saver", font=ui.CTkFont(size=24, weight="bold")).pack(
            pady=12
        )
        self.stats = ui.CTkLabel(window, text="")
        self.stats.pack()
        self.status = ui.CTkLabel(window, text="")
        self.status.pack(pady=8)
        self.bar = ui.CTkProgressBar(window, width=330)
        self.bar.pack(padx=30)
        self.message = ui.CTkLabel(window, text="")
        self.message.pack(pady=6)
        self.pause = ui.CTkButton(window, text="暂停计时", command=self.toggle)
        self.pause.pack()
        settings = ui.CTkFrame(window)
        settings.pack(padx=20, pady=12, fill="x")
        self.work = ui.CTkEntry(settings)
        self.rest = ui.CTkEntry(settings)
        for label, entry, minutes in (
            ("工作时长（分钟）", self.work, self.config.work_duration),
            ("建议休息（分钟）", self.rest, self.config.rest_duration),
        ):
            ui.CTkLabel(settings, text=label).pack()
            entry.insert(0, str(minutes))
            entry.pack()
        self.sound = ui.BooleanVar(value=self.config.sound_enabled)
        ui.CTkSwitch(settings, text="声音提醒", variable=self.sound).pack(pady=10)
        ui.CTkButton(
            settings,
            text="保存设置",
            command=self.save_settings,
            state="disabled" if self.read_only else "normal",
        ).pack()
        self.feedback = ui.CTkLabel(settings, text="")
        self.feedback.pack(pady=6)
        if self.read_only:
            self.feedback.configure(text="配置不可读或无效，本次使用默认值且不写入")
        ui.CTkButton(window, text="退出", command=self.quit).pack(pady=(0, 12))

    def persist(self, value: config.Config) -> bool:
        if self.read_only:
            return False
        try:
            config.save(self.path, value)
        except OSError:
            log.warning("Cannot save configuration", exc_info=True)
            self.feedback.configure(text="写入失败，请检查目录权限及磁盘空间")
            return False
        return True

    def save_settings(self) -> None:
        try:
            updated = self.config.settings(self.work.get(), self.rest.get(), self.sound.get())
        except ValueError:
            self.feedback.configure(text=f"时长须为 1 至 {config.MAX_MINUTES} 的整数")
            return
        if self.persist(updated):
            self.config = updated
            self.feedback.configure(text="设置已保存")

    def toggle(self) -> None:
        now = time.monotonic()
        self.timer.toggle(now)
        self.render(now)

    def show(self) -> None:
        self.window.deiconify()
        self.window.lift()

    def hide_or_quit(self) -> None:
        if self.tray.active:
            self.window.withdraw()
        else:
            self.quit()

    def quit(self) -> None:
        self.closed = True
        self.window.quit()

    def cancel(self) -> None:
        if self.job is not None:
            self.window.after_cancel(self.job)
            self.job = None

    def remind(self) -> None:
        self.config = replace(self.config, stats=self.config.stats.increment())
        self.persist(self.config)
        message = (
            f"已工作 {self.config.work_duration} 分钟，请休息 {self.config.rest_duration} 分钟"
        )
        self.message.configure(text=message)
        if self.config.sound_enabled:
            beep(self.window.bell)
        if not self.tray.notify(message):
            self.show()

    def render(self, now: float) -> None:
        stats = self.config.stats
        self.stats.configure(
            text=f"今日休息 {stats.today_rests} 次    累计 {stats.total_rests} 次"
        )
        duration = self.config.work_duration
        elapsed = self.timer.elapsed(now)
        self.bar.set(min(1.0, elapsed / (60 * duration)))
        state = "已暂停" if self.timer.paused else "工作中"
        self.status.configure(
            text=f"{state}   {elapsed // 60:02d}:{elapsed % 60:02d} / {duration:02d}:00"
        )
        self.pause.configure(text="继续计时" if self.timer.paused else "暂停计时")

    def update(self) -> None:
        self.job = None
        while not self.closed:
            try:
                command = self.tray.commands.get_nowait()
            except Empty:
                break
            if command == "quit":
                self.quit()
                return
            if command == "show":
                self.show()
            else:
                self.toggle()
        if self.closed:
            return
        now = time.monotonic()
        stats = self.config.stats.for_day(date.today())
        if stats is not self.config.stats:
            self.config = replace(self.config, stats=stats)
        if self.timer.tick(now, self.config.work_duration):
            self.remind()
        elif self.timer.elapsed(now) >= 15:
            self.message.configure(text="")
        self.render(now)
        self.job = self.window.after(500, self.update)
