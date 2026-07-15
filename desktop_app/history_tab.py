"""
历史记录 Tab - 查看和管理已保存的规划。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

try:
    from .api_worker import ApiWorker
    from .result_tab import ResultTab
except ImportError:  # Support direct execution: python desktop_app/main.py
    from api_worker import ApiWorker
    from result_tab import ResultTab


class HistoryTab(QWidget):

    def __init__(self, device_id: str):
        super().__init__()
        self.device_id = device_id
        self._worker = None
        self._plans = []
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        splitter = QSplitter(Qt.Horizontal)

        # ── 左侧列表 ──
        left = QFrame()
        left.setObjectName("historySidebar")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 18, 16, 16)
        left_layout.setSpacing(12)

        header = QLabel("📚 历史记录")
        header.setObjectName("pageTitle")
        left_layout.addWidget(header)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("historyList")
        self.list_widget.currentRowChanged.connect(self._on_select)
        left_layout.addWidget(self.list_widget)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.setObjectName("secondary")
        refresh_btn.setFixedHeight(32)
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh)
        delete_btn = QPushButton("🗑️ 删除")
        delete_btn.setObjectName("danger")
        delete_btn.setFixedHeight(32)
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.clicked.connect(self._delete_selected)
        btn_row.addWidget(refresh_btn)
        btn_row.addWidget(delete_btn)
        btn_row.addStretch()
        left_layout.addLayout(btn_row)

        # ── 右侧详情 ──
        right = QFrame()
        right.setObjectName("historyDetail")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.placeholder = QLabel("← 选择一条记录查看详情")
        self.placeholder.setObjectName("emptyMessage")
        self.placeholder.setAlignment(Qt.AlignCenter)
        right_layout.addWidget(self.placeholder)

        self.result_display = ResultTab()
        self.result_display.hide()
        right_layout.addWidget(self.result_display)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([300, 600])

        layout.addWidget(splitter)

    def refresh(self):
        self.list_widget.clear()
        self._plans = []
        self._worker = ApiWorker("GET", "/api/travel/history", params={"device_id": self.device_id})
        self._worker.finished.connect(self._on_loaded)
        self._worker.error.connect(lambda _: None)
        self._worker.start()

    def _on_loaded(self, data: dict):
        self._plans = data.get("plans", [])
        self.list_widget.clear()
        if not self._plans:
            self.list_widget.addItem("暂无记录")
            return
        for p in self._plans:
            text = (
                f"📍  {p['destination']}\n"
                f"     {p['start_date']} — {p['end_date']}  ·  {p['travelers']} 人"
            )
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, p["id"])
            self.list_widget.addItem(item)

    def _on_select(self, row: int):
        if row < 0 or row >= len(self._plans):
            return
        plan_id = self._plans[row]["id"]
        self._worker = ApiWorker(
            "GET",
            f"/api/travel/plan/{plan_id}",
            params={"device_id": self.device_id},
        )
        self._worker.finished.connect(self._on_detail)
        self._worker.error.connect(lambda msg: QMessageBox.warning(self, "加载失败", msg))
        self._worker.start()

    def _on_detail(self, data: dict):
        self.placeholder.hide()
        self.result_display.show()
        self.result_display.display_plan(data)

    def _delete_selected(self):
        row = self.list_widget.currentRow()
        if row < 0 or row >= len(self._plans):
            return
        plan_id = self._plans[row]["id"]
        dest = self._plans[row]["destination"]
        if QMessageBox.question(self, "确认", f"删除「{dest}」的规划？") != QMessageBox.Yes:
            return
        self._worker = ApiWorker(
            "DELETE",
            f"/api/travel/plan/{plan_id}",
            params={"device_id": self.device_id},
        )
        self._worker.finished.connect(lambda _data: self.refresh())
        self._worker.error.connect(lambda msg: QMessageBox.warning(self, "删除失败", msg))
        self._worker.start()
