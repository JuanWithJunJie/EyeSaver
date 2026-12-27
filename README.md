# Eye Saver

[中文说明](README_CN.md) · [Windows releases](https://github.com/study8677/EyeSaver/releases)

Eye Saver reminds you to take a break after 50 minutes of focused work.
The dashboard shows elapsed time and daily and lifetime reminder counts.
Pausing freezes progress. The clock starts a new interval after each reminder.
The suggested break length (5 minutes by default) appears in the reminder.

## Run

On Windows, download and run `EyeSaver.exe` from Releases. To run from
source, use Python 3.12 or newer with Tk, a graphical desktop and uv.
Run these commands from the project root. The example places the environment
beside the checkout.

```sh
export UV_PROJECT_ENVIRONMENT="$PWD/../eyesaver-env"
uv sync --locked --no-dev
uv run --no-sync python main.py
```

In PowerShell set `$env:UV_PROJECT_ENVIRONMENT = "$PWD\..\eyesaver-env"`
in place of the export. The source entry point is now `main.py`.

- Save both durations and the sound switch together. A shorter interval
  may trigger a reminder on the next update. Use **暂停计时** to pause.
- On Windows with a working tray, closing the window hides it. Use the
  tray menu to reopen, pause, resume or quit. **退出** exits from the dashboard.
- On other desktops or if the tray fails, reminders raise the dashboard
  and closing it exits. Sound uses the Windows beep or the Tk bell.
  A missing display or UI backend results in exit code 1.

## Local profile

One instance per user is recommended. Settings and statistics are saved
together to `~/.eyesaver/config.json` on a settings change or reminder.
Daily counts reset on the local calendar day. Counts track reminders sent,
not confirmed breaks. To migrate, close the app and copy a trusted legacy
`config.json` to that path before first use. The working directory is ignored.

The file must be a regular UTF-8 JSON object up to 64 KiB. Missing fields
use defaults. The optional `stats` object contains nonnegative integer
`total_rests` and `today_rests` (daily at most total), plus `last_reset_date`
(empty or YYYY-MM-DD). Durations are integers from 1 to 1440 minutes.

```json
{"work_duration": 50, "rest_duration": 5, "sound_enabled": true}
```

Invalid or unreadable files leave the session in read-only mode with defaults.
Repair or move the file and restart. A failed write leaves previous settings
intact. In-memory counts are retried on the next save.

## Offline checks

With the external environment variable set as above, install the locked
tools once using `uv sync --locked --only-group dev`. This environment has
no GUI dependencies. Use a separate environment for running the application.

```sh
uv run --offline --no-sync ruff check .
uv run --offline --no-sync ruff format --check .
uv run --offline --no-sync mypy
uv run --offline --no-sync pytest -W error --cov --cov-report=term-missing --cov-report=json
```

CI checks Python 3.12 and 3.13 on Linux and Windows. It requires at least
95% line and 95% branch coverage across the application and entry point.
Tests use temporary files and simulated UI and tray backends. Before releasing,
check a real Windows session for tray restoration, sound and clean exit.

[MIT license](LICENSE) · [Security reports](SECURITY.md)
