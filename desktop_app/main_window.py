"""
主窗口。
"""

import uuid

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

try:
    from .history_tab import HistoryTab
    from .plan_tab import PlanTab
    from .result_tab import ResultTab
except ImportError:  # Support direct execution: python desktop_app/main.py
    from history_tab import HistoryTab
    from plan_tab import PlanTab
    from result_tab import ResultTab


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("🌍 旅游规划助手")
        self.setMinimumSize(960, 720)
        self.resize(1060, 780)

        settings = QSettings("TravelAgent", "TravelApp")
        self.device_id = settings.value("device_id", "")
        if not self.device_id:
            self.device_id = f"dev_{uuid.uuid4().hex[:12]}"
            settings.setValue("device_id", self.device_id)

        self._init_ui()
        self._init_statusbar()

    def _init_ui(self):
        central = QWidget()
        central.setObjectName("appShell")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("mainTabs")
        self.tabs.setDocumentMode(True)

        self.plan_tab = PlanTab(self.device_id)
        self.result_tab = ResultTab()
        self.history_tab = HistoryTab(self.device_id)

        self.tabs.addTab(self.plan_tab, "  ✏️  规划旅行  ")
        self.tabs.addTab(self.result_tab, "  📋  规划结果  ")
        self.tabs.addTab(self.history_tab, "  📚  历史记录  ")

        self.plan_tab.plan_ready.connect(self._on_plan_ready)
        self.plan_tab.plan_started.connect(lambda: self.tabs.setTabEnabled(1, False))

        layout.addWidget(self.tabs)

    def _init_statusbar(self):
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)

        self.status_label = QLabel("就绪")
        self.status_label.setObjectName("statusText")
        self.statusbar.addWidget(self.status_label)

        self.conn_label = QLabel()
        self.conn_label.setObjectName("connectionStatus")
        self.statusbar.addPermanentWidget(self.conn_label)
        self._check_api()

    def _set_connection_status(self, text: str, state: str):
        self.conn_label.setText(text)
        self.conn_label.setProperty("state", state)
        self.conn_label.style().unpolish(self.conn_label)
        self.conn_label.style().polish(self.conn_label)

    def _check_api(self):
        import requests

        try:
            resp = requests.get("http://127.0.0.1:8000/", timeout=3)
            if resp.status_code == 200:
                self._set_connection_status("🟢 API 已连接", "connected")
            else:
                self._set_connection_status("🟡 API 异常", "warning")
        except Exception:
            self._set_connection_status("🔴 API 未连接", "error")

    def _on_plan_ready(self, data: dict):
        self.result_tab.display_plan(data)
        self.tabs.setTabEnabled(1, True)
        self.tabs.setCurrentIndex(1)
        self.history_tab.refresh()
        self.status_label.setText("规划完成")
