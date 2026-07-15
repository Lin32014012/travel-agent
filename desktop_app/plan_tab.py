"""
规划旅行 Tab - 表单输入页。
"""

from PySide6.QtCore import QDate, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QDateEdit,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

try:
    from .api_worker import ApiWorker
except ImportError:  # Support direct execution: python desktop_app/main.py
    from api_worker import ApiWorker


def default_trip_dates(today: QDate | None = None) -> tuple[QDate, QDate]:
    """返回相对当天的默认出发和结束日期。"""
    base = today or QDate.currentDate()
    start = base.addDays(1)
    return start, start.addDays(2)


class TagButton(QPushButton):
    def __init__(self, text: str):
        super().__init__(text)
        self.setCheckable(True)
        self.setFixedSize(76, 34)
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("tag")


class QuickDestButton(QPushButton):
    """热门目的地快捷按钮。"""

    def __init__(self, icon: str, name: str):
        super().__init__(f"{icon} {name}")
        self.dest_name = name
        self.setObjectName("quickDestination")
        self.setFixedSize(88, 36)
        self.setCursor(Qt.PointingHandCursor)


class PlanTab(QWidget):
    plan_started = Signal()
    plan_ready = Signal(dict)

    INTERESTS = ["美食", "文化", "夜景", "建筑", "自然", "购物", "亲子", "历史", "摄影", "运动"]
    HOT_DESTS = [
        ("🏙️", "广州"),
        ("🏛️", "北京"),
        ("🌃", "上海"),
        ("🏯", "西安"),
        ("🌴", "成都"),
        ("⛰️", "杭州"),
        ("🎎", "东京"),
        ("🗼", "巴黎"),
    ]

    def __init__(self, device_id: str):
        super().__init__()
        self.device_id = device_id
        self._worker = None
        self._elapsed = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)
        self._init_ui()

    def _init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 26, 32, 32)
        layout.setSpacing(18)

        # ── 杂志风 Hero 与热门目的地 ──
        hero = QFrame()
        hero.setObjectName("heroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(26, 20, 24, 20)
        hero_layout.setSpacing(24)

        hero_copy = QVBoxLayout()
        hero_copy.setSpacing(7)
        header = QLabel("规划你的下一段旅程")
        header.setObjectName("pageTitle")
        sub = QLabel("告诉我们目的地与偏好，让 AI 为你整理一份清晰可执行的行程。")
        sub.setObjectName("pageSubtitle")
        sub.setWordWrap(True)
        hero_copy.addWidget(header)
        hero_copy.addWidget(sub)
        hero_copy.addStretch()
        hero_layout.addLayout(hero_copy, 5)

        hot_layout = QGridLayout()
        hot_layout.setHorizontalSpacing(8)
        hot_layout.setVerticalSpacing(8)
        for index, (icon, name) in enumerate(self.HOT_DESTS):
            btn = QuickDestButton(icon, name)
            btn.clicked.connect(lambda checked, n=name: self.dest_input.setText(n))
            hot_layout.addWidget(btn, index // 4, index % 4)
        hero_layout.addLayout(hot_layout, 4)
        layout.addWidget(hero)

        # ── 左右双栏信息卡 ──
        cards_row = QHBoxLayout()
        cards_row.setSpacing(16)

        card1 = self._make_card("📋 基本信息")
        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.dest_input = QLineEdit()
        self.dest_input.setPlaceholderText("输入目的地，如：广州、北京、东京")
        self.dest_input.setText("广州")
        form.addRow("目的地", self.dest_input)

        date_row = QHBoxLayout()
        date_row.setSpacing(12)
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        default_start, default_end = default_trip_dates()
        self.start_date.setMinimumDate(QDate.currentDate())
        self.start_date.setDate(default_start)
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.start_date.setMinimumWidth(118)
        date_row.addWidget(self.start_date)
        sep = QLabel("~")
        date_row.addWidget(sep)
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setMinimumDate(default_start)
        self.end_date.setDate(default_end)
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date.setMinimumWidth(118)
        self.start_date.dateChanged.connect(self._sync_end_date)
        date_row.addWidget(self.end_date)
        date_row.addStretch()
        form.addRow("出行日期", date_row)

        self.travelers = QSpinBox()
        self.travelers.setRange(1, 20)
        self.travelers.setValue(2)
        self.travelers.setFixedWidth(96)
        traveler_row = QHBoxLayout()
        traveler_row.addWidget(self.travelers)
        traveler_row.addWidget(QLabel("人"))
        traveler_row.addStretch()
        form.addRow("出行人数", traveler_row)

        self.budget_input = QLineEdit()
        self.budget_input.setPlaceholderText("如：每人2500元")
        self.budget_input.setText("每人2500元")
        form.addRow("旅行预算", self.budget_input)

        card1.layout().addLayout(form)
        cards_row.addWidget(card1, 1)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(14)

        card2 = self._make_card("🏷️ 兴趣标签（可多选）")
        tags_grid = QGridLayout()
        tags_grid.setSpacing(10)
        self.tag_buttons: list[TagButton] = []
        for i, tag in enumerate(self.INTERESTS):
            btn = TagButton(tag)
            self.tag_buttons.append(btn)
            tags_grid.addWidget(btn, i // 5, i % 5)
        card2.layout().addLayout(tags_grid)
        right_layout.addWidget(card2)

        card3 = self._make_card("✏️ 其他偏好")
        self.pref_input = QTextEdit()
        self.pref_input.setPlaceholderText(
            "如：舒适型酒店、靠近地铁、不吃辣、有老人同行、想去海边..."
        )
        self.pref_input.setFixedHeight(76)
        card3.layout().addWidget(self.pref_input)
        right_layout.addWidget(card3)
        cards_row.addWidget(right_panel, 1)
        layout.addLayout(cards_row)

        # ── 进度区 ──
        self.progress_frame = QFrame()
        self.progress_frame.setObjectName("progressCard")
        pf_layout = QVBoxLayout(self.progress_frame)
        pf_layout.setContentsMargins(20, 14, 20, 14)
        pf_layout.setSpacing(8)
        self.progress_label = QLabel("⏳ 正在调用 AI Agent 规划行程...")
        self.progress_label.setObjectName("progressTitle")
        self.progress_label.setAlignment(Qt.AlignCenter)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.timer_label = QLabel("")
        self.timer_label.setObjectName("formStatus")
        self.timer_label.setAlignment(Qt.AlignCenter)
        pf_layout.addWidget(self.progress_label)
        pf_layout.addWidget(self.progress_bar)
        pf_layout.addWidget(self.timer_label)
        self.progress_frame.hide()
        layout.addWidget(self.progress_frame)

        # ── 提交按钮 ──
        self.submit_btn = QPushButton("🚀 生成旅行方案")
        self.submit_btn.setObjectName("accent")
        self.submit_btn.setFixedHeight(52)
        self.submit_btn.setCursor(Qt.PointingHandCursor)
        self.submit_btn.clicked.connect(self._submit)
        layout.addWidget(self.submit_btn)

        # ── 状态 ──
        self.status_label = QLabel("")
        self.status_label.setObjectName("formStatus")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll)

        self._form_widgets = [
            self.dest_input,
            self.start_date,
            self.end_date,
            self.travelers,
            self.budget_input,
            self.pref_input,
        ] + self.tag_buttons

    def _make_card(self, title: str) -> QGroupBox:
        group = QGroupBox(title)
        group.setObjectName("sectionCard")
        inner = QVBoxLayout()
        inner.setSpacing(12)
        group.setLayout(inner)
        return group

    def _set_form_enabled(self, enabled: bool):
        for w in self._form_widgets:
            w.setEnabled(enabled)
        self.submit_btn.setEnabled(enabled)

    def _sync_end_date(self, start: QDate):
        """开始日期变化后同步结束日期下限。"""
        self.end_date.setMinimumDate(start)
        if self.end_date.date() < start:
            self.end_date.setDate(start.addDays(2))

    def _submit(self):
        dest = self.dest_input.text().strip()
        if not dest:
            QMessageBox.warning(self, "提示", "请输入目的地")
            return
        if self.end_date.date() < self.start_date.date():
            QMessageBox.warning(self, "提示", "结束日期不能早于开始日期")
            return

        interests = [btn.text() for btn in self.tag_buttons if btn.isChecked()]

        body = {
            "device_id": self.device_id,
            "destination": dest,
            "start_date": self.start_date.date().toString("yyyy-MM-dd"),
            "end_date": self.end_date.date().toString("yyyy-MM-dd"),
            "travelers": self.travelers.value(),
            "budget": self.budget_input.text().strip(),
            "interests": ",".join(interests),
            "preferences": self.pref_input.toPlainText().strip(),
        }

        self._set_form_enabled(False)
        self.submit_btn.setText("⏳ 规划中...")
        self.progress_frame.show()
        self.status_label.setText("")
        self._elapsed = 0
        self.timer_label.setText("已用时 0 秒")
        self._timer.start(1000)
        self.plan_started.emit()

        self._worker = ApiWorker("POST", "/api/travel/plan", body=body)
        self._worker.finished.connect(self._on_success)
        self._worker.error.connect(self._on_error)
        self._worker.progress.connect(lambda msg: self.progress_label.setText(f"⏳ {msg}"))
        self._worker.start()

    def _tick(self):
        self._elapsed += 1
        self.timer_label.setText(f"已用时 {self._elapsed} 秒")

    def _on_success(self, data: dict):
        self._reset()
        self.status_label.setText(f"✅ 规划完成！耗时 {self._elapsed} 秒")
        self.plan_ready.emit(data)

    def _on_error(self, msg: str):
        self._reset()
        self.status_label.setText(f"❌ {msg}")
        QMessageBox.critical(self, "规划失败", msg)

    def _reset(self):
        self._timer.stop()
        self.progress_frame.hide()
        self._set_form_enabled(True)
        self.submit_btn.setText("🚀 生成旅行方案")
