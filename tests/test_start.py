import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import start

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_start_api_does_not_use_unread_pipe():
    process = MagicMock()

    with patch("start.subprocess.Popen", return_value=process) as popen:
        start.start_api()

    kwargs = popen.call_args.kwargs
    assert kwargs.get("stdout") is not subprocess.PIPE
    assert kwargs.get("stderr") is not subprocess.STDOUT


def test_wait_for_api_stops_when_process_exits():
    assert hasattr(start, "wait_for_api")
    process = MagicMock()
    process.poll.return_value = 1

    with patch("urllib.request.urlopen") as open_url:
        assert start.wait_for_api(process, timeout=1, interval=0) is False

    open_url.assert_not_called()


def test_windows_batch_launcher_is_ascii_with_crlf_line_endings():
    data = (PROJECT_ROOT / "启动.bat").read_bytes()

    assert data.isascii()
    assert data.count(b"\n") == data.count(b"\r\n")
    assert b"--check" in data


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch launcher requires cmd.exe")
def test_windows_batch_launcher_self_check_runs_in_cmd():
    result = subprocess.run(
        ["cmd.exe", "/d", "/c", "call 启动.bat --check"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "STARTUP_BAT_OK" in result.stdout
