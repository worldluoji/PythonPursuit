# 跨平台防锁屏工具

优先使用操作系统原生的休眠/息屏抑制能力，不再通过媒体键、组合键、滚轮等侵入式键鼠模拟来保活。

## 原理

| 平台 | 原生抑制方案 | 周期活动重置 |
|------|--------------|--------------|
| Windows | `SetThreadExecutionState(ES_DISPLAY_REQUIRED \| ES_SYSTEM_REQUIRED)` | 重新声明执行状态 |
| macOS | `caffeinate -dimsu` | `caffeinate -u -t 1` |
| Linux | `systemd-inhibit --what=idle:sleep ... sleep infinity` | D-Bus `SimulateUserActivity` / `xdg-screensaver reset` / `xset s reset` |

当原生抑制和桌面活动重置均不可用时，自动降级为最小化鼠标微移（移动 1 像素后复位），不会产生按键或媒体控制等副作用。

## 使用方法

```bash
# 自动模式（推荐）：原生抑制 + 活动重置，必要时降级
uv run unlock.py

# 指定间隔（秒）和抖动范围
uv run unlock.py --interval 120 --jitter 30

# 仅使用系统原生抑制
uv run unlock.py --mode native

# 仅使用桌面活动重置
uv run unlock.py --mode pulse

# 鼠标 1 像素微移兜底
uv run unlock.py --mode mouse
```

## 参数

| 参数 | 说明 |
|------|------|
| `-i, --interval` | 保活间隔秒数，默认 90，最小 10 |
| `-j, --jitter` | 间隔随机抖动秒数，默认 20 |
| `-m, --mode` | `auto`（默认）/ `native` / `pulse` / `mouse` |

按 `Ctrl+C` 或发送 `SIGTERM` 退出时会自动释放系统抑制状态。
