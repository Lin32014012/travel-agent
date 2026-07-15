"""
旅游规划助手 - 一键启动脚本。

同时启动 API 后端和 Qt 桌面客户端。
用法：python start.py
"""

import os
import signal
import subprocess
import sys
import time
import urllib.request

# Windows 控制台 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 项目根目录
ROOT = os.path.dirname(os.path.abspath(__file__))


def start_api():
    """启动 FastAPI 后端。"""
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
    )
    return proc


def wait_for_api(proc, timeout: float = 15.0, interval: float = 0.25) -> bool:
    """等待 API 健康检查通过，或在进程退出/超时后返回失败。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/", timeout=1) as response:
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(interval)
    return False


def _terminate_process(proc) -> None:
    """终止并回收仍在运行的子进程。"""
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def start_gui():
    """启动 Qt 桌面客户端。"""
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "desktop_app", "main.py")],
        cwd=ROOT,
    )
    return proc


def main() -> int:
    print("=" * 50)
    print("  🌍 旅游规划助手 - 启动中...")
    print("=" * 50)

    # 启动 API
    print("  ⏳ 启动 API 后端...")
    api_proc = start_api()
    if not wait_for_api(api_proc):
        exit_code = api_proc.poll()
        print(f"  ❌ API 后端启动失败（退出码: {exit_code}），请查看上方日志")
        _terminate_process(api_proc)
        return 1
    print("  ✅ API 后端已启动  http://127.0.0.1:8000")

    # 启动 GUI
    print("  ⏳ 启动桌面客户端...")
    gui_proc = start_gui()
    print("  ✅ 桌面客户端已启动")
    print()
    print("  关闭客户端窗口或按 Ctrl+C 退出")
    print("=" * 50)

    def cleanup(*_):
        print("\n  正在关闭...")
        _terminate_process(gui_proc)
        _terminate_process(api_proc)

    def handle_signal(*_):
        cleanup()
        raise SystemExit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    try:
        # 等待 GUI 关闭
        gui_proc.wait()
    except KeyboardInterrupt:
        pass
    finally:
        cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
