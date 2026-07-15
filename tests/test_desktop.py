import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from PySide6.QtCore import QDate

DESKTOP_DIR = Path(__file__).resolve().parents[1] / "desktop_app"
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

import api_worker
import plan_tab
import result_tab


def test_delete_request_sends_device_id_params():
    response = MagicMock(status_code=200)
    response.json.return_value = {"message": "已删除"}

    with patch("api_worker.requests.delete", return_value=response) as delete:
        worker = api_worker.ApiWorker(
            "DELETE",
            "/api/travel/plan/1",
            params={"device_id": "dev_123456789012"},
        )
        worker.run()

    delete.assert_called_once_with(
        "http://127.0.0.1:8000/api/travel/plan/1",
        params={"device_id": "dev_123456789012"},
        timeout=30,
    )


def test_default_trip_dates_are_relative_to_today():
    assert hasattr(plan_tab, "default_trip_dates")

    start, end = plan_tab.default_trip_dates(QDate(2026, 7, 15))

    assert start == QDate(2026, 7, 16)
    assert end == QDate(2026, 7, 18)


def test_full_plan_dialog_uses_plain_text():
    dialog = MagicMock()
    fake_tab = MagicMock(
        _raw_markdown="<img src='file:///secret'>",
        _destination="北京",
    )

    with patch("result_tab.QMessageBox", return_value=dialog):
        result_tab.ResultTab._show_full(fake_tab)

    dialog.setTextFormat.assert_called_once_with(result_tab.Qt.PlainText)
