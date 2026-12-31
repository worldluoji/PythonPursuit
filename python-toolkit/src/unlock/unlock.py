#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
跨平台防锁屏工具

优先使用操作系统原生的休眠/息屏抑制能力，避免通过媒体键、组合键等侵入式
模拟输入来保活：
  - Windows: SetThreadExecutionState(ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED)
  - macOS:   caffeinate -dimsu
  - Linux:   systemd-inhibit --what=idle:sleep

同时支持周期性的桌面活动重置（SimulateUserActivity / xdg-screensaver / xset），
在原生抑制不可用时自动降级为 1 像素鼠标微移。
"""

import argparse
import ctypes
import random
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from typing import List, Optional


class BaseBackend:
    name = "base"

    def start(self) -> bool:
        return True

    def pulse(self) -> bool:
        return True

    def stop(self) -> None:
        pass


class WindowsNativeBackend(BaseBackend):
    """通过 SetThreadExecutionState 阻止息屏和系统休眠（需在工作线程中调用）。"""

    name = "windows-native"
    ES_CONTINUOUS = 0x80000000
    ES_SYSTEM_REQUIRED = 0x00000001
    ES_DISPLAY_REQUIRED = 0x00000002

    def __init__(self):
        self._kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]

    def _set_state(self, flags: int) -> bool:
        return self._kernel32.SetThreadExecutionState(flags) != 0

    def start(self) -> bool:
        return self._set_state(
            self.ES_CONTINUOUS | self.ES_SYSTEM_REQUIRED | self.ES_DISPLAY_REQUIRED
        )

    def pulse(self) -> bool:
        # 重新声明一次，确保状态持续有效
        return self.start()

    def stop(self) -> None:
        self._set_state(self.ES_CONTINUOUS)


class CaffeinateBackend(BaseBackend):
    """macOS 使用 caffeinate 持有系统/显示/空闲抑制断言。"""

    name = "macos-caffeinate"

    def __init__(self):
        self._proc: Optional[subprocess.Popen] = None

    def _launch(self) -> bool:
        exe = shutil.which("caffeinate")
        if not exe:
            return False
        try:
            self._proc = subprocess.Popen(
                [exe, "-dimsu"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except OSError:
            return False

    def start(self) -> bool:
        return self._launch()

    def pulse(self) -> bool:
        if self._proc is not None and self._proc.poll() is None:
            return True
        return self._launch()

    def stop(self) -> None:
        if self._proc is not None:
            if self._proc.poll() is None:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
            self._proc = None


class SystemdInhibitBackend(BaseBackend):
    """Linux 通过 systemd-inhibit 阻止 idle 和 sleep。"""

    name = "linux-systemd-inhibit"

    def __init__(self):
        self._proc: Optional[subprocess.Popen] = None

    def _launch(self) -> bool:
        exe = shutil.which("systemd-inhibit")
        if not exe:
            return False
        try:
            self._proc = subprocess.Popen(
                [
                    exe,
                    "--what=idle:sleep",
                    "--who=anti-lock",
                    "--why=Prevent idle lock screen and sleep",
                    "--mode=block",
                    "sleep",
                    "infinity",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # 立即退出通常说明系统不支持或权限不足
            time.sleep(0.2)
            return self._proc.poll() is None
        except OSError:
            return False

    def start(self) -> bool:
        return self._launch()

    def pulse(self) -> bool:
        if self._proc is not None and self._proc.poll() is None:
            return True
        return self._launch()

    def stop(self) -> None:
        if self._proc is not None:
            if self._proc.poll() is None:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
            self._proc = None


class DesktopPulseBackend(BaseBackend):
    """通过桌面环境接口重置空闲计时器，不产生真实键鼠输入。"""

    name = "desktop-pulse"

    def __init__(self):
        self._commands: List[List[str]] = []
        self._index = 0
        if sys.platform.startswith("linux"):
            self._build_linux_commands()
        elif sys.platform == "darwin":
            # caffeinate -u 声明一次性用户活动
            exe = shutil.which("caffeinate")
            if exe:
                self._commands.append([exe, "-u", "-t", "1"])

    def _build_linux_commands(self) -> None:
        gdbus = shutil.which("gdbus")
        if gdbus:
            for dest, obj in (
                ("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver"),
                ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver"),
            ):
                self._commands.append([
                    gdbus, "call", "--session",
                    "--dest", dest,
                    "--object-path", obj,
                    "--method", f"{dest}.SimulateUserActivity",
                ])
        dbus_send = shutil.which("dbus-send")
        if dbus_send:
            for dest, obj in (
                ("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver"),
                ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver"),
            ):
                self._commands.append([
                    dbus_send, "--session",
                    f"--dest={dest}",
                    "--type=method_call",
                    obj,
                    f"{dest}.SimulateUserActivity",
                ])
        xdg_screensaver = shutil.which("xdg-screensaver")
        if xdg_screensaver:
            self._commands.append([xdg_screensaver, "reset"])
        xset = shutil.which("xset")
        if xset:
            self._commands.append([xset, "s", "reset"])

    @property
    def available(self) -> bool:
        return bool(self._commands)

    def start(self) -> bool:
        return self.available

    def pulse(self) -> bool:
        if not self._commands:
            return False
        total = len(self._commands)
        for offset in range(total):
            idx = (self._index + offset) % total
            cmd = self._commands[idx]
            try:
                result = subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
            except (OSError, subprocess.TimeoutExpired):
                continue
            if result.returncode == 0:
                self._index = idx
                return True
        return False


class MouseNudgeBackend(BaseBackend):
    """最小化键鼠模拟兜底方案：仅让鼠标移动 1 像素后复位。"""

    name = "mouse-nudge"

    def __init__(self):
        self._pyautogui = None

    def start(self) -> bool:
        if self._pyautogui is None:
            try:
                import pyautogui
            except Exception:
                return False
            pyautogui.FAILSAFE = False
            self._pyautogui = pyautogui
        return True

    def pulse(self) -> bool:
        if self._pyautogui is None and not self.start():
            return False
        try:
            x, y = self._pyautogui.position()
            screen_w, screen_h = self._pyautogui.size()
            dx = random.choice([-1, 1])
            new_x = max(0, min(screen_w - 1, x + dx))
            self._pyautogui.moveTo(new_x, y, duration=0.05)
            self._pyautogui.moveTo(x, y, duration=0.05)
            return True
        except Exception as e:
            print(f"鼠标微移失败: {e}")
            return False


class CompositeBackend(BaseBackend):
    """组合多个后端，任意一个成功即视为有效；全部失败时使用兜底后端。"""

    def __init__(self, backends: List[BaseBackend], fallback: Optional[BaseBackend] = None):
        self.backends = backends
        self.fallback = fallback
        names = [b.name for b in backends]
        if fallback is not None:
            names.append(f"fallback:{fallback.name}")
        self.name = "+".join(names) or "none"
        self._active: List[BaseBackend] = []
        self._fallback_active = False

    def start(self) -> bool:
        ok = False
        for backend in self.backends:
            if backend.start():
                self._active.append(backend)
                ok = True
        if not ok and self.fallback is not None and self.fallback.start():
            self._fallback_active = True
            ok = True
        return ok

    def pulse(self) -> bool:
        ok = False
        for backend in self._active:
            if backend.pulse():
                ok = True
        if not ok and self.fallback is not None:
            if not self._fallback_active:
                self._fallback_active = self.fallback.start()
            if self._fallback_active and self.fallback.pulse():
                ok = True
        return ok

    def stop(self) -> None:
        for backend in self._active:
            backend.stop()
        if self._fallback_active and self.fallback is not None:
            self.fallback.stop()
        self._active.clear()
        self._fallback_active = False


def build_backend(mode: str = "auto") -> BaseBackend:
    """根据平台和模式构建后端。"""
    native: Optional[BaseBackend] = None
    if sys.platform == "win32":
        try:
            native = WindowsNativeBackend()
        except Exception:
            native = None
    elif sys.platform == "darwin":
        native = CaffeinateBackend()
    elif sys.platform.startswith("linux"):
        native = SystemdInhibitBackend()

    pulse = DesktopPulseBackend()
    mouse = MouseNudgeBackend()

    if mode == "native":
        return native or mouse
    if mode == "pulse":
        return pulse if pulse.available else mouse
    if mode == "mouse":
        return mouse
    # auto: 原生抑制 + 桌面活动重置；均不可用时降级为鼠标微移
    backends: List[BaseBackend] = []
    if native is not None:
        backends.append(native)
    if pulse.available:
        backends.append(pulse)
    if not backends:
        return mouse
    return CompositeBackend(backends, fallback=mouse)


class EnhancedAntiLock:
    """防锁屏主控制器，保持 start/stop 接口便于集成。"""

    def __init__(self, interval: int = 90, mode: str = "auto", jitter: int = 20):
        if interval < 10:
            raise ValueError("interval 不能小于 10 秒")
        self.interval = interval
        self.mode = mode
        self.jitter = max(0, jitter)
        self.is_running = False
        self.thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._backend: Optional[BaseBackend] = None

    def _next_interval(self) -> float:
        delta = random.randint(-self.jitter, self.jitter) if self.jitter else 0
        return max(10.0, self.interval + delta)

    def _run(self) -> None:
        backend = build_backend(self.mode)
        self._backend = backend
        started = backend.start()
        if started:
            print(f"防锁屏已启动，后端: {backend.name}，间隔: {self.interval} 秒")
        else:
            print(f"警告: 后端 {backend.name} 启动失败，将尝试降级/重试")

        try:
            next_at = time.monotonic()
            while not self._stop_event.is_set():
                now = time.monotonic()
                if now >= next_at:
                    ok = backend.pulse() if started else backend.start()
                    if ok:
                        started = True
                        timestamp = datetime.now().strftime("%H:%M:%S")
                        print(f"[{timestamp}] 保活成功 - {backend.name}")
                    else:
                        timestamp = datetime.now().strftime("%H:%M:%S")
                        print(f"[{timestamp}] 保活失败 - {backend.name}")
                    next_at = time.monotonic() + self._next_interval()
                wait = max(0.0, next_at - time.monotonic())
                self._stop_event.wait(timeout=min(wait, 1.0))
        finally:
            backend.stop()

    def start(self) -> None:
        if self.is_running:
            return
        self.is_running = True
        self._stop_event.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.is_running = False
        self._stop_event.set()
        if self.thread:
            self.thread.join(timeout=3)
        print("已停止")


def main() -> int:
    parser = argparse.ArgumentParser(description="跨平台防锁屏工具")
    parser.add_argument(
        "--interval", "-i", type=int, default=90,
        help="保活检测间隔（秒，默认 90，最小 10）",
    )
    parser.add_argument(
        "--mode", "-m",
        choices=["auto", "native", "pulse", "mouse"],
        default="auto",
        help="auto=原生抑制+活动重置（推荐），native=仅系统抑制，"
             "pulse=仅桌面活动重置，mouse=1像素鼠标微移兜底",
    )
    parser.add_argument(
        "--jitter", "-j", type=int, default=20,
        help="间隔随机抖动范围（秒，默认 20，避免固定规律）",
    )
    args = parser.parse_args()

    if args.interval < 10:
        print("错误: interval 不能小于 10 秒")
        return 1

    anti_lock = EnhancedAntiLock(
        interval=args.interval, mode=args.mode, jitter=args.jitter
    )

    def handle_signal(signum, frame):
        anti_lock.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_signal)

    anti_lock.start()
    try:
        while anti_lock.is_running:
            anti_lock.thread.join(timeout=1) if anti_lock.thread else time.sleep(1)
    except KeyboardInterrupt:
        anti_lock.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
