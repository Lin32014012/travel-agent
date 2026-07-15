import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from PySide6.QtWidgets import QApplication, QFrame, QGroupBox, QLabel, QListWidget, QPushButton

DESKTOP_DIR = Path(__file__).resolve().parents[1] / "desktop_app"
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

import history_tab
import main_window
import plan_tab
import result_tab
import theme


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_plan_page_has_magazine_layout_landmarks(qapp):
    tab = plan_tab.PlanTab("dev_123456789012")

    assert tab.findChild(QFrame, "heroCard") is not None
    assert tab.findChild(QGroupBox, "sectionCard") is not None
    assert len(tab.findChildren(QGroupBox, "sectionCard")) == 3
    assert tab.findChild(QFrame, "progressCard") is tab.progress_frame
    assert tab.submit_btn.objectName() == "accent"
    assert len(tab.findChildren(QPushButton, "quickDestination")) == len(tab.HOT_DESTS)
    assert tab.progress_label.objectName() == "progressTitle"
    assert tab.status_label.objectName() == "formStatus"


def test_date_inputs_leave_room_for_the_full_date_and_calendar_button(qapp):
    theme.apply_theme(qapp)
    tab = plan_tab.PlanTab("dev_123456789012")
    tab.resize(1060, 720)
    tab.show()
    qapp.processEvents()

    for date_input in (tab.start_date, tab.end_date):
        line_edit = date_input.lineEdit()
        text_width = line_edit.fontMetrics().horizontalAdvance(date_input.text())
        assert line_edit.width() >= text_width + 8

    tab.close()


def test_result_page_has_summary_and_toned_cards(qapp):
    tab = result_tab.ResultTab()

    assert tab.findChild(QFrame, "topToolbar") is not None
    assert tab.findChild(QFrame, "summaryBar") is not None
    assert tab.findChild(QFrame, "emptyState") is not None

    tab.display_plan(
        {
            "destination": "广州",
            "start_date": "2026-08-10",
            "end_date": "2026-08-12",
            "result_markdown": "完整方案",
            "result_structured": {"overview": "城市慢游", "daily_plans": []},
        }
    )

    chips = tab.findChildren(QLabel, "summaryChip")
    assert {chip.text() for chip in chips} == {"目的地  广州", "日期  2026-08-10 — 2026-08-12"}
    cards = tab.findChildren(QFrame, "resultCard")
    assert cards
    assert all(card.property("tone") in {"navy", "teal", "coral", "gold", "blue"} for card in cards)


def test_history_and_main_window_expose_styled_regions(qapp):
    history = history_tab.HistoryTab("dev_123456789012")
    assert history.findChild(QFrame, "historySidebar") is not None
    assert history.findChild(QFrame, "historyDetail") is not None
    assert history.findChild(QListWidget, "historyList") is history.list_widget
    assert history.findChild(QPushButton, "secondary") is not None
    assert history.findChild(QPushButton, "danger") is not None

    with patch.object(main_window.MainWindow, "_check_api"):
        window = main_window.MainWindow()
    assert window.tabs.objectName() == "mainTabs"
    assert window.status_label.objectName() == "statusText"
    assert window.conn_label.objectName() == "connectionStatus"
