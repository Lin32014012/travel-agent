"""Single-process entry point used by the Windows portable build."""

from __future__ import annotations

import os
import shutil
import sys
import threading
import time
import traceback
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

from runtime_paths import app_root, env_path

REQUIRED_API_KEYS = (
    "TENCENT_MAAS_API_KEY",
    "AMAP_API_KEY",
    "OPENWEATHER_API_KEY",
    "TAVILY_API_KEY",
)


def missing_required_keys(values: dict[str, str] | os._Environ[str]) -> list[str]:
    """Return required keys that are empty or still contain template values."""
    missing: list[str] = []
    for key in REQUIRED_API_KEYS:
        value = values.get(key, "").strip()
        if not value or value.lower().startswith("your_"):
            missing.append(key)
    return missing


def ensure_env_file(root: Path, template: Path) -> bool:
    """Create an editable .env from the template without overwriting user data."""
    target = root / ".env"
    if target.exists():
        return False
    root.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, target)
    return True


def wait_for_api(timeout: float = 15.0, interval: float = 0.25) -> bool:
    """Wait until the embedded API responds successfully."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/", timeout=1) as response:
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(interval)
    return False


def record_startup_error(root: Path, error: BaseException) -> Path:
    """Persist startup failures that would otherwise be hidden by windowed mode."""
    path = root / "portable-error.log"
    path.write_text("".join(traceback.format_exception(error)), encoding="utf-8")
    return path


def build_embedded_server(api_app):
    """Create a Uvicorn server that also works without a console stream."""
    import uvicorn

    config = uvicorn.Config(
        api_app,
        host="127.0.0.1",
        port=8000,
        log_level="warning",
        log_config=None,
        access_log=False,
    )
    return uvicorn.Server(config)


def _template_path(root: Path) -> Path:
    external = root / ".env.example"
    if external.exists():
        return external
    bundle_root = Path(getattr(sys, "_MEIPASS", root))
    return bundle_root / ".env.example"


def _show_error(title: str, message: str) -> None:
    from PySide6.QtWidgets import QMessageBox

    QMessageBox.critical(None, title, message)


def main() -> int:
    from PySide6.QtWidgets import QApplication

    root = app_root()
    template = _template_path(root)
    app = QApplication(sys.argv)
    app.setApplicationName("旅游规划助手")

    if not template.exists():
        _show_error("启动失败", "缺少配置模板 .env.example，请重新解压完整便携包。")
        return 2

    ensure_env_file(root, template)
    load_dotenv(env_path(), override=False)
    missing = missing_required_keys(os.environ)
    if missing:
        _show_error(
            "需要配置 API Key",
            "已在程序目录创建 .env 文件。\n\n"
            "请用记事本填写以下配置后重新启动：\n" + "\n".join(f"• {key}" for key in missing),
        )
        return 2

    from api.main import app as api_app
    from desktop_app.main_window import MainWindow
    from desktop_app.theme import apply_theme

    apply_theme(app)
    server = build_embedded_server(api_app)
    server_thread = threading.Thread(target=server.run, name="travel-api", daemon=True)
    server_thread.start()

    if not wait_for_api() or not server_thread.is_alive():
        server.should_exit = True
        server_thread.join(timeout=3)
        _show_error("启动失败", "本地 API 启动失败，请检查 8000 端口是否被占用。")
        return 1

    window = MainWindow()
    window.show()
    exit_code = app.exec()

    server.should_exit = True
    server_thread.join(timeout=5)
    return exit_code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        log_path = record_startup_error(app_root(), error)
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox

            error_app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(
                None,
                "启动失败",
                f"程序启动时发生错误。\n错误日志：{log_path}",
            )
        except Exception:
            pass
        raise SystemExit(1) from error
