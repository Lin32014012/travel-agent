"""
规划结果 Tab - 结构化展示旅游方案。
"""

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

try:
    from .text_format import bold_text, markdown_to_html, table_to_html
except ImportError:  # 直接运行 desktop_app/main.py
    from text_format import bold_text, markdown_to_html, table_to_html


class SectionCard(QFrame):
    """内容卡片。"""

    def __init__(self, title: str, icon: str = "", tone: str = "navy"):
        super().__init__()
        self.setObjectName("resultCard")
        self.setProperty("tone", tone)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 20)
        layout.setSpacing(10)

        header = QLabel(f"{icon}  {title}" if icon else title)
        header.setObjectName("sectionTitle")
        header.setTextFormat(Qt.PlainText)
        layout.addWidget(header)

        line = QFrame()
        line.setObjectName("divider")
        line.setFrameShape(QFrame.HLine)
        layout.addWidget(line)

        self.content_layout = QVBoxLayout()
        self.content_layout.setSpacing(10)
        layout.addLayout(self.content_layout)

    def add_text(self, text: str):
        label = QLabel(text)
        label.setObjectName("resultBody")
        label.setWordWrap(True)
        label.setTextFormat(Qt.RichText)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        label.setMinimumHeight(30)
        self.content_layout.addWidget(label)

    def add_separator(self):
        line = QFrame()
        line.setObjectName("divider")
        line.setFrameShape(QFrame.HLine)
        self.content_layout.addWidget(line)


class ResultTab(QWidget):

    def __init__(self):
        super().__init__()
        self._raw_markdown = ""
        self._destination = ""
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # ── 顶部工具栏 ──
        toolbar = QFrame()
        toolbar.setObjectName("topToolbar")
        toolbar.setFixedHeight(58)
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(20, 0, 20, 0)

        self.title_label = QLabel("📋 规划结果")
        self.title_label.setObjectName("sectionTitle")
        self.title_label.setTextFormat(Qt.PlainText)
        tb.addWidget(self.title_label)
        tb.addStretch()

        for text, slot in [
            ("📄 完整方案", self._show_full),
            ("📋 复制方案", self._copy),
            ("💾 导出文件", self._export),
        ]:
            btn = QPushButton(text)
            btn.setObjectName("secondary")
            btn.setFixedHeight(32)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(slot)
            tb.addWidget(btn)

        layout.addWidget(toolbar)

        # ── 方案摘要 ──
        self.summary_bar = QFrame()
        self.summary_bar.setObjectName("summaryBar")
        summary_layout = QHBoxLayout(self.summary_bar)
        summary_layout.setContentsMargins(20, 8, 20, 8)
        summary_layout.setSpacing(10)
        self.destination_chip = QLabel()
        self.destination_chip.setObjectName("summaryChip")
        self.date_chip = QLabel()
        self.date_chip.setObjectName("summaryChip")
        summary_layout.addWidget(self.destination_chip)
        summary_layout.addWidget(self.date_chip)
        summary_layout.addStretch()
        self.summary_bar.hide()
        layout.addWidget(self.summary_bar)

        # ── 滚动内容 ──
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.container = QWidget()
        self.vbox = QVBoxLayout(self.container)
        self.vbox.setContentsMargins(28, 24, 28, 24)
        self.vbox.setSpacing(14)

        self._show_placeholder()
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

    def _clear(self):
        while self.vbox.count():
            item = self.vbox.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _show_placeholder(self):
        frame = QFrame()
        frame.setObjectName("emptyState")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(40, 60, 40, 60)
        icon = QLabel("🗺️")
        icon.setObjectName("emptyIcon")
        icon.setAlignment(Qt.AlignCenter)
        fl.addWidget(icon)
        msg = QLabel("请先在「规划旅行」页提交需求\nAI 为你生成专属旅行方案")
        msg.setObjectName("emptyMessage")
        msg.setAlignment(Qt.AlignCenter)
        fl.addWidget(msg)
        self.vbox.addWidget(frame)
        self.vbox.addStretch()

    def display_plan(self, data: dict):
        self._clear()

        self._destination = data.get("destination", "")
        self._raw_markdown = data.get("result_markdown", "")
        s = data.get("result_structured", {})

        self.title_label.setText(f"📋 {self._destination} 旅行方案")
        self.destination_chip.setText(f"目的地  {self._destination}")
        start_date = data.get("start_date", "")
        end_date = data.get("end_date", "")
        self.date_chip.setText(f"日期  {start_date} — {end_date}")
        self.summary_bar.show()

        # 行程概览
        if s.get("overview"):
            self._add_card("行程概览", "🗺️", s["overview"], "navy")

        # 每日安排
        for i, day in enumerate(s.get("daily_plans", [])):
            content = day.get("content", "").strip()
            if content:
                self._add_card(day.get("title", f"第{i + 1}天"), "📅", content, "teal")

        # 景点
        if s.get("spots"):
            card = SectionCard("景点推荐", "🎯", "coral")
            for spot in s["spots"]:
                name = spot.get("name", "")
                detail = spot.get("detail", "").strip()
                if name:
                    card.add_text(bold_text(name))
                if detail:
                    card.add_text(markdown_to_html(detail))
                card.add_separator()
            self.vbox.addWidget(card)

        # 住宿
        if s.get("accommodation"):
            self._add_card("住宿建议", "🏨", s["accommodation"], "blue")

        # 餐饮
        foods = s.get("food", [])
        if foods:
            card = SectionCard("餐饮推荐", "🍽️", "gold")
            for j, food in enumerate(foods):
                name = food.get("name", "")
                detail = food.get("detail", "").strip()
                if name:
                    card.add_text(bold_text(name))
                if detail:
                    card.add_text(markdown_to_html(detail))
                if j < len(foods) - 1:
                    card.add_separator()
            self.vbox.addWidget(card)

        # 交通
        if s.get("transport"):
            self._add_card("交通方案", "🚇", s["transport"], "teal")

        # 费用
        cost = s.get("cost_table", [])
        if cost:
            card = SectionCard("费用估算", "💰", "coral")
            card.add_text(table_to_html(cost))
            self.vbox.addWidget(card)

        # 提醒
        if s.get("tips"):
            self._add_card("实用提醒", "💡", s["tips"], "gold")

        # 需求确认
        if s.get("assumptions"):
            self._add_card("需求确认", "📋", s["assumptions"], "blue")

        # 兜底
        if not s.get("overview") and not s.get("daily_plans"):
            self._add_card("完整方案", "📄", self._raw_markdown, "navy")

        self.vbox.addStretch()
        self.scroll.verticalScrollBar().setValue(0)

    def _add_card(self, title: str, icon: str, content: str, tone: str = "navy"):
        card = SectionCard(title, icon, tone)
        card.add_text(markdown_to_html(content))
        self.vbox.addWidget(card)

    def _copy(self):
        if not self._raw_markdown:
            QMessageBox.information(self, "提示", "没有可复制的内容")
            return
        QGuiApplication.clipboard().setText(self._raw_markdown)
        QMessageBox.information(self, "复制成功", "规划方案已复制到剪贴板")

    def _show_full(self):
        if not self._raw_markdown:
            QMessageBox.information(self, "提示", "没有内容")
            return
        dlg = QMessageBox(self)
        dlg.setWindowTitle(f"📄 {self._destination} 完整方案")
        dlg.setTextFormat(Qt.PlainText)
        dlg.setText(self._raw_markdown)
        dlg.setStyleSheet("QMessageBox { min-width: 600px; min-height: 400px; }")
        dlg.setTextInteractionFlags(Qt.TextSelectableByMouse)
        dlg.exec()

    def _export(self):
        if not self._raw_markdown:
            QMessageBox.information(self, "提示", "没有可导出的内容")
            return
        default = f"{self._destination}旅行方案_{datetime.now().strftime('%Y%m%d')}.md"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出方案", default, "Markdown (*.md);;文本文件 (*.txt)"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._raw_markdown)
            QMessageBox.information(self, "导出成功", f"已保存到：\n{path}")
