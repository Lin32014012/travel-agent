import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from portable_main import (
    build_embedded_server,
    ensure_env_file,
    missing_required_keys,
    record_startup_error,
    wait_for_api,
)
from runtime_paths import app_root, database_path, env_path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_frozen_runtime_paths_live_next_to_the_executable(monkeypatch, tmp_path):
    executable = tmp_path / "旅游规划助手.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))

    assert app_root() == tmp_path
    assert env_path() == tmp_path / ".env"
    assert database_path() == tmp_path / "data" / "travel.db"


def test_source_runtime_paths_live_in_the_project_root(monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)

    assert app_root() == PROJECT_ROOT


def test_missing_required_keys_rejects_empty_and_placeholder_values():
    values = {
        "TENCENT_MAAS_API_KEY": "real-maas-key",
        "AMAP_API_KEY": "your_amap_api_key_here",
        "OPENWEATHER_API_KEY": "",
        "TAVILY_API_KEY": "real-tavily-key",
    }

    assert missing_required_keys(values) == ["AMAP_API_KEY", "OPENWEATHER_API_KEY"]


def test_ensure_env_file_creates_template_without_overwriting_existing(tmp_path):
    template = tmp_path / ".env.example"
    template.write_text("TENCENT_MAAS_API_KEY=your_key\n", encoding="utf-8")

    created = ensure_env_file(tmp_path, template)
    assert created is True
    assert (tmp_path / ".env").read_text(encoding="utf-8") == template.read_text(encoding="utf-8")

    (tmp_path / ".env").write_text("custom=true\n", encoding="utf-8")
    assert ensure_env_file(tmp_path, template) is False
    assert (tmp_path / ".env").read_text(encoding="utf-8") == "custom=true\n"


def test_wait_for_api_accepts_a_healthy_response():
    response = patch("portable_main.urllib.request.urlopen")
    with response as urlopen:
        urlopen.return_value.__enter__.return_value.status = 200
        assert wait_for_api(timeout=0.05, interval=0) is True


def test_desktop_window_supports_package_import():
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    result = subprocess.run(
        [sys.executable, "-c", "import desktop_app.main_window"],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0, result.stderr


def test_build_script_uses_absolute_template_and_stops_after_packager_failure():
    script = (PROJECT_ROOT / "build_portable.ps1").read_text(encoding="utf-8")

    assert '$envTemplate = Join-Path $root ".env.example"' in script
    assert '--add-data "$envTemplate;."' in script
    assert 'if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed' in script


def test_startup_failures_are_written_next_to_the_executable(tmp_path):
    try:
        raise RuntimeError("portable boom")
    except RuntimeError as error:
        path = record_startup_error(tmp_path, error)

    assert path == tmp_path / "portable-error.log"
    content = path.read_text(encoding="utf-8")
    assert "RuntimeError: portable boom" in content


def test_embedded_server_does_not_require_a_console():
    api_app = object()

    with patch("uvicorn.Config") as config, patch("uvicorn.Server") as server:
        result = build_embedded_server(api_app)

    config.assert_called_once_with(
        api_app,
        host="127.0.0.1",
        port=8000,
        log_level="warning",
        log_config=None,
        access_log=False,
    )
    assert result is server.return_value
