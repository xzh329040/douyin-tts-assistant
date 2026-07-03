# main.py
"""Entry point for the live streaming auto voice assistant.

Launches the backend server in a daemon thread, then starts the GUI.
Enforces single-instance via Windows named mutex + process detection
+ backend health check with startup-grace-period for self-healing.

Key: uses tkinter's after() for non-blocking startup — the GUI event
loop keeps running while waiting for the backend, so Windows never
marks the window as "Not Responding".
"""
import sys
import time
import threading
import ctypes
import os
import socket
import subprocess
import tempfile

MUTEX_NAME = "Global\\VoiceAssistant-SingleInstance"
EXE_NAME = "VoiceAssistant.exe"
BACKEND_PORT = 8765
BACKEND_URL = f"http://127.0.0.1:{BACKEND_PORT}"
LOG_FILE = os.path.join(tempfile.gettempdir(), "VoiceAssistant.log")
STARTUP_FILE = os.path.join(tempfile.gettempdir(), "VoiceAssistant.startup")

STARTUP_GRACE_SECONDS = 30


def _log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _show_error(title: str, text: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(0, text, title, 0x10)
    except Exception:
        pass


def _count_our_processes() -> int:
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {EXE_NAME}", "/NH"],
            capture_output=True, text=True, timeout=5,
        )
        return result.stdout.count(EXE_NAME)
    except Exception:
        return -1


def _activate_existing_window() -> bool:
    hwnd = ctypes.windll.user32.FindWindowW(None, "🎙️ 直播自动语音助手")
    if hwnd:
        ctypes.windll.user32.ShowWindow(hwnd, 9)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
        return True
    return False


def _port_is_available(port: int) -> bool:
    """Check if a port can be bound (not in use by another app)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", port))
            return True
    except OSError:
        return False


def _backend_is_alive() -> bool:
    import urllib.request
    try:
        req = urllib.request.Request(f"{BACKEND_URL}/api/status")
        urllib.request.urlopen(req, timeout=1.5)
        return True
    except Exception:
        return False


def _get_startup_age() -> float | None:
    try:
        with open(STARTUP_FILE, "r") as f:
            started = float(f.read().strip())
        return time.time() - started
    except Exception:
        return None


def _write_startup_marker() -> None:
    try:
        with open(STARTUP_FILE, "w") as f:
            f.write(str(time.time()))
    except Exception:
        pass


def _clear_startup_marker() -> None:
    try:
        os.remove(STARTUP_FILE)
    except Exception:
        pass


def _check_single_instance() -> bool:
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
    last_error = ctypes.windll.kernel32.GetLastError()

    if last_error != 183:
        _write_startup_marker()
        return True

    proc_count = _count_our_processes()

    if proc_count <= 1:
        _log("检测到僵尸进程，正在清理...")
        ctypes.windll.kernel32.CloseHandle(mutex)
        time.sleep(0.3)
        os.system(f"taskkill /F /IM {EXE_NAME} 2>nul")
        time.sleep(0.8)
        mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
        if ctypes.windll.kernel32.GetLastError() == 183:
            _log("无法清理僵尸进程。")
            _show_error("启动失败", "检测到另一个实例正在运行且无法自动清理。\n\n请打开任务管理器，结束所有 VoiceAssistant.exe 进程后重试。")
            return False
        _log("僵尸进程已清理，正常启动。")
        _write_startup_marker()
        return True

    _log("检测到已有进程，检查后端状态...")
    if _backend_is_alive():
        _log("已有实例后端正常，激活现有窗口。")
        _activate_existing_window()
        return False

    age = _get_startup_age()
    if age is not None and age < STARTUP_GRACE_SECONDS:
        _log(f"已有实例正在启动中 (已运行 {age:.0f}s)，请稍候。")
        _activate_existing_window()
        return False

    _log(f"已有实例后端无响应 (已运行 {age:.0f}s)，正在重启...")
    ctypes.windll.kernel32.CloseHandle(mutex)
    os.system(f"taskkill /F /IM {EXE_NAME} 2>nul")
    time.sleep(1.5)

    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:
        _log("无法接管。")
        _show_error("启动失败", "无法重启应用。\n\n请打开任务管理器，结束所有 VoiceAssistant.exe 进程后重试。")
        return False

    _log("已接管，正常启动。")
    _write_startup_marker()
    return True


# ================================================================
#  Non-blocking startup state (module-level so callbacks can reach)
# ================================================================
_backend_attempt = 0
MAX_BACKEND_ATTEMPTS = 60  # 60 × 500ms = 30 seconds


def _on_backend_ready(app, api_client):
    """Called (via after()) when the backend HTTP server becomes reachable."""
    global _backend_attempt
    _log("后端服务已就绪。")
    _clear_startup_marker()
    app._log("system", "✅ 后端已就绪")
    app.start_polling()
    _setup_tray(app, api_client)


def _poll_backend_startup(app, api_client):
    """Scheduled via after() — non-blocking backend readiness check."""
    global _backend_attempt
    _backend_attempt += 1

    import httpx
    try:
        r = httpx.get(f"{BACKEND_URL}/api/status", timeout=1.0)
        if r.status_code == 200:
            _on_backend_ready(app, api_client)
            return
    except Exception:
        pass

    if _backend_attempt >= MAX_BACKEND_ATTEMPTS:
        _log("严重错误: 后端服务启动超时，程序退出。")
        _clear_startup_marker()
        app.destroy()
        _show_error(
            "启动失败 - 后端超时",
            "后端服务在 30 秒内未能启动。\n\n"
            "请进行以下排查：\n"
            "  1. 打开日志文件查看详细错误（见下方路径）\n"
            "  2. 检查杀毒软件是否拦截了程序\n"
            "  3. 检查网络连接是否正常\n\n"
            f"📄 日志文件：\n{LOG_FILE}\n\n"
            "请将此日志文件内容发给我，我来帮你分析。",
        )
        app.quit()
        return

    # Update the status message every few attempts
    if _backend_attempt % 4 == 0:
        app._log("system", f"⏳ 等待后端启动... ({_backend_attempt}/{MAX_BACKEND_ATTEMPTS})")

    # Schedule next check — GUI event loop stays alive between checks
    app.after(500, lambda: _poll_backend_startup(app, api_client))


def _setup_tray(app, api_client):
    """Configure system tray (called after backend is confirmed ready)."""
    from gui.system_tray import SystemTray

    def on_show():
        app.deiconify()
        app.lift()
        app.focus_force()

    def on_connect():
        app.deiconify()
        app.lift()

    def on_disconnect():
        app._on_disconnect()

    def on_settings():
        app.deiconify()
        app.lift()
        app._on_settings()

    def on_quit():
        _log("用户退出。")
        _clear_startup_marker()
        tray.stop()
        app.destroy()

    tray = SystemTray(
        on_show=on_show,
        on_connect=on_connect,
        on_disconnect=on_disconnect,
        on_settings=on_settings,
        on_quit=on_quit,
    )

    tray.run_in_thread()
    app.protocol("WM_DELETE_WINDOW", app.withdraw)
    _log("GUI 已启动。")

    # Store tray reference to prevent GC
    app._tray = tray


def main():
    global _backend_attempt
    _backend_attempt = 0

    _log("=== VoiceAssistant 启动 ===")

    # --- Single-instance guard ---
    if not _check_single_instance():
        sys.exit(0)

    # --- Pre-flight: port availability ---
    if not _port_is_available(BACKEND_PORT):
        _log(f"端口 {BACKEND_PORT} 已被占用。")
        _show_error(
            "启动失败",
            f"端口 {BACKEND_PORT} 已被其他程序占用。\n\n"
            "请检查是否有以下程序在使用该端口：\n"
            "  • 另一个 VoiceAssistant 进程\n"
            "  • 其他网络服务\n\n"
            "解决方法：\n"
            "  1. 打开任务管理器结束 VoiceAssistant.exe\n"
            "  2. 或重启电脑",
        )
        _clear_startup_marker()
        sys.exit(1)

    # --- Create GUI window FIRST (before backend) ---
    import customtkinter as ctk

    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")

    from gui.api_client import APIClient
    from gui.main_window import MainWindow

    api_client = APIClient()
    app = MainWindow(api_client, auto_poll=False)

    # Force native HWND creation — this must happen NOW so the window
    # appears and Windows doesn't show "Not Responding"
    app.update_idletasks()
    app.update()

    app._log("system", "⏳ 正在启动后端服务...")

    # --- Port is free, start backend in daemon thread ---
    from server.app import run_server

    _log("正在启动后端服务...")
    backend_thread = threading.Thread(
        target=run_server, args=(BACKEND_PORT,), daemon=True, name="backend"
    )
    backend_thread.start()

    # --- Non-blocking backend readiness check ---
    # This is the KEY fix: we use app.after() instead of a blocking
    # for-loop.  The GUI event loop stays alive → no "Not Responding".
    _log("等待后端就绪（非阻塞模式）...")
    app.after(300, lambda: _poll_backend_startup(app, api_client))

    # --- Start GUI main loop immediately ---
    app.mainloop()

    _clear_startup_marker()
    _log("=== VoiceAssistant 退出 ===")


if __name__ == "__main__":
    main()
