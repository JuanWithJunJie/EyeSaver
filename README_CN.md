# Eye Saver 护眼卫士

[English](README.md) · [下载 Windows 版本](https://github.com/study8677/EyeSaver/releases)

默认专注 50 分钟后提醒休息 5 分钟。面板显示进度、今日和累计提醒次数。
暂停会冻结进度，恢复后继续计时。休息时长用作提醒文案，每次提醒后立即开始新一轮计时。

## 启动与使用

Windows 可直接运行发行版 EyeSaver.exe。从源码启动需要 Python 3.12 或更新版本、
Tk、图形桌面和 uv。在项目根目录执行以下命令，示例将环境放在仓库外。

```sh
export UV_PROJECT_ENVIRONMENT="$PWD/../eyesaver-env"
uv sync --locked --no-dev
uv run --no-sync python main.py
```

PowerShell 下将第一行换成 `$env:UV_PROJECT_ENVIRONMENT = "$PWD\..\eyesaver-env"`。
源码入口已统一为 `main.py`。

- 在面板同时保存工作时长、建议休息时长和声音开关。缩短时长后可能在下次刷新时提醒。
- Windows 托盘可用时，关闭窗口会隐藏面板。通过托盘菜单重新打开、暂停、恢复或退出。
  也可以直接点击面板的“退出”。
- 其他桌面或托盘不可用时，提醒会唤起面板，关闭窗口即退出。声音使用 Windows 系统音或
  Tk 响铃。无显示环境或图形依赖缺失时，启动返回退出码 1。

## 配置和迁移

建议同一用户只运行一个实例。保存设置或触发提醒时，程序将配置和统计一起原子写入
`~/.eyesaver/config.json`。统计按本地日期重置，记录的是提醒次数。
迁移时先退出程序，在首次使用前把可信的旧版 `config.json` 复制到上述位置。
程序不会自动读取当前工作目录的配置。

配置须为不超过 64 KiB 的 UTF-8 JSON 普通文件。缺失字段使用默认值，时长为 1 至 1440
的整数分钟。可选的 `stats` 包含非负整数 `today_rests` 和 `total_rests`，今日次数不得
超过累计次数。`last_reset_date` 为空字符串或 YYYY-MM-DD 日期。

```json
{"work_duration": 50, "rest_duration": 5, "sound_enabled": true}
```

遇到配置不可读或格式无效时，程序使用默认值并暂停写入，修复或移走原文件后重启。
写入失败会保留旧设置，内存中的统计在下次保存时重试。

## 离线检查

为测试单独设置仓库外的 `UV_PROJECT_ENVIRONMENT`，先运行一次
`uv sync --locked --only-group dev` 安装锁定工具。以下检查无需网络、桌面或 GUI 依赖。

```sh
uv run --offline --no-sync ruff check .
uv run --offline --no-sync ruff format --check .
uv run --offline --no-sync mypy
uv run --offline --no-sync pytest -W error --cov --cov-report=term-missing --cov-report=json
```

CI 在 Linux 和 Windows 的 Python 3.12、3.13 上检查，应用及入口的行覆盖率和分支
覆盖率均须达到 95%。测试使用临时文件和模拟桌面后端。发布前请在真实 Windows 桌面
检查托盘唤回、声音和退出流程。

[MIT 许可证](LICENSE) · [安全报告](SECURITY.md)
