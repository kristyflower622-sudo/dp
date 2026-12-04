# DeepSeek 余额监控

在 Windows 桌面悬浮显示 DeepSeek API 账户余额。窗口默认出现在屏幕右下角，可拖动，默认每 120 秒刷新一次。点击余额可立即刷新，右键可打开设置或退出。

## 快速开始

需要 Windows、带 Tkinter 的 Python 3，以及 DeepSeek API Key。在 PowerShell 中运行：

```powershell
git clone https://github.com/kristyflower622-sudo/dp.git
cd dp
python -m pip install requests
$env:DEEPSEEK_API_KEY = '<替换为自己的 DeepSeek API Key>'
python .\deepseek-monitor\deepseek_tray.py
```

可以运行 `python -m tkinter` 检查当前 Python 环境是否带有 Tkinter。环境变量仅对当前 PowerShell 会话及其启动的程序生效。

## 本地配置

如果需要持久化设置，在 `deepseek-monitor` 目录下创建 `config.json`：

```json
{
  "api_key": "<替换为自己的 DeepSeek API Key>",
  "update_interval": 120
}
```

刷新间隔以秒为单位，启动时最低为 30 秒。若 `config.json` 里填写了 `api_key` 字段，它会覆盖环境变量中的同名设置。配置文件和用量记录已被 Git 忽略。

## 命令行查询

```powershell
python .\deepseek-monitor\deepseek_balance.py
```

命令行脚本会输出 JSON，并将每次成功查询的余额写入本地 `deepseek-monitor/usage_history.json`，保留最近 90 天的记录。输出中的支出和 token 用量根据余额变化估算，充值和赠金会影响估算结果。悬浮窗只显示余额，不写入这份记录。

## Windows 启动脚本

- [`start_monitor.bat`](deepseek-monitor/start_monitor.bat) 在后台启动余额悬浮窗。使用前把脚本里的 `pythonw.exe` 路径改为当前电脑上的路径。
- [`start_codex.bat`](deepseek-monitor/start_codex.bat) 同时启动悬浮窗和本机的 Codex 程序。使用前按当前电脑修改脚本里的 Python、监控脚本和 Codex 可执行文件路径。
