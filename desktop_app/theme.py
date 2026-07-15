"""Application-wide visual theme for the desktop client."""

from PySide6.QtGui import QFont

COLORS = {
    "navy": "#123B5D",
    "teal": "#16A085",
    "coral": "#FF7A59",
    "mist": "#F4F7FB",
    "border": "#DCE5EC",
    "text": "#34495E",
    "muted": "#718096",
}


APP_STYLESHEET = """
* {
    font-family: "Microsoft YaHei UI", "PingFang SC", sans-serif;
    color: #34495E;
}

QMainWindow, QWidget#appShell { background: #F4F7FB; }
QWidget { font-size: 13px; }
QLabel { background: transparent; }

QTabWidget#mainTabs::pane {
    border: none;
    border-top: 1px solid #E8EEF3;
    background: #F4F7FB;
}
QTabWidget#mainTabs QTabBar { background: #FFFFFF; }
QTabWidget#mainTabs QTabBar::tab {
    min-width: 112px;
    padding: 15px 22px 13px 22px;
    margin: 0 4px;
    border: none;
    border-bottom: 3px solid transparent;
    background: transparent;
    color: #718096;
    font-size: 14px;
}
QTabWidget#mainTabs QTabBar::tab:selected {
    color: #123B5D;
    border-bottom-color: #FF7A59;
    font-weight: 700;
}
QTabWidget#mainTabs QTabBar::tab:hover { color: #16A085; }

QFrame#heroCard {
    border: none;
    border-radius: 18px;
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #123B5D, stop:1 #1B587A
    );
}
QFrame#heroCard QLabel#pageTitle {
    color: #FFFFFF;
    font-size: 25px;
    font-weight: 700;
}
QFrame#heroCard QLabel#pageSubtitle {
    color: #DDEAF2;
    font-size: 13px;
}

QLabel#pageTitle {
    color: #123B5D;
    font-size: 22px;
    font-weight: 700;
}
QLabel#pageSubtitle, QLabel#formStatus, QLabel#statusText {
    color: #718096;
}
QLabel#progressTitle {
    color: #123B5D;
    font-size: 14px;
    font-weight: 700;
}
QLabel#connectionStatus { color: #718096; font-weight: 600; }
QLabel#connectionStatus[state="connected"] { color: #16A085; }
QLabel#connectionStatus[state="warning"] { color: #D9962A; }
QLabel#connectionStatus[state="error"] { color: #D95D3E; }

QGroupBox#sectionCard {
    border: 1px solid #DCE5EC;
    border-radius: 15px;
    margin-top: 14px;
    padding: 20px 18px 17px 18px;
    background: #FFFFFF;
    color: #123B5D;
    font-size: 14px;
    font-weight: 700;
}
QGroupBox#sectionCard::title {
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 8px;
    background: #FFFFFF;
    color: #123B5D;
}
QGroupBox#sectionCard QLabel {
    color: #526777;
    font-weight: 400;
}

QFrame#topToolbar, QFrame#summaryBar, QFrame#progressCard,
QFrame#historySidebar, QFrame#historyDetail, QFrame#emptyState,
QFrame#resultCard {
    border: 1px solid #DCE5EC;
    border-radius: 14px;
    background: #FFFFFF;
}
QFrame#topToolbar { border-radius: 0; border-left: none; border-right: none; }
QFrame#summaryBar { background: #EAF7F4; border-color: #CBEAE3; }
QFrame#progressCard { background: #F8FBFD; }
QFrame#emptyState { border-style: dashed; background: #FAFCFE; }

QLabel#summaryChip {
    color: #123B5D;
    background: #FFFFFF;
    border: 1px solid #DCE5EC;
    border-radius: 13px;
    padding: 6px 12px;
    font-weight: 600;
}
QLabel#sectionTitle {
    color: #123B5D;
    font-size: 16px;
    font-weight: 700;
}
QLabel#resultBody { color: #34495E; font-size: 13px; }
QLabel#emptyIcon { color: #16A085; font-size: 48px; }
QLabel#emptyMessage { color: #8B9AA5; font-size: 14px; }
QFrame#divider { min-height: 1px; max-height: 1px; border: none; background: #E8EEF3; }

QFrame#resultCard[tone="navy"] { border-left: 4px solid #123B5D; }
QFrame#resultCard[tone="teal"] { border-left: 4px solid #16A085; }
QFrame#resultCard[tone="coral"] { border-left: 4px solid #FF7A59; }
QFrame#resultCard[tone="gold"] { border-left: 4px solid #E5A93D; }
QFrame#resultCard[tone="blue"] { border-left: 4px solid #4C86C6; }

QPushButton {
    min-height: 34px;
    border-radius: 9px;
    padding: 0 16px;
    font-weight: 600;
}
QPushButton#accent, QPushButton#primary {
    min-height: 44px;
    border: none;
    border-radius: 12px;
    padding: 0 28px;
    background: #FF7A59;
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 700;
}
QPushButton#accent:hover, QPushButton#primary:hover { background: #F06A49; }
QPushButton#accent:pressed, QPushButton#primary:pressed { background: #D95D3E; }
QPushButton#accent:disabled, QPushButton#primary:disabled {
    background: #C9D3DA;
    color: #F6F8FA;
}
QPushButton#secondary {
    border: 1px solid #DCE5EC;
    background: #FFFFFF;
    color: #123B5D;
}
QPushButton#secondary:hover { border-color: #16A085; color: #16A085; }
QPushButton#danger {
    border: 1px solid #F6C9BE;
    background: #FFF8F6;
    color: #D95D3E;
}
QPushButton#danger:hover { background: #FF7A59; color: #FFFFFF; }
QPushButton#tag {
    min-height: 30px;
    border: 1px solid #DCE5EC;
    border-radius: 16px;
    padding: 0 14px;
    background: #FFFFFF;
    color: #526777;
    font-weight: 500;
}
QPushButton#tag:hover { border-color: #16A085; color: #16A085; }
QPushButton#tag:checked { border-color: #16A085; background: #16A085; color: #FFFFFF; }
QPushButton#tag:disabled { background: #EEF2F5; color: #A4B0B8; }
QPushButton#quickDestination {
    min-height: 34px;
    border: 1px solid rgba(255, 255, 255, 90);
    border-radius: 10px;
    padding: 0 12px;
    background: rgba(255, 255, 255, 28);
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#quickDestination:hover {
    border-color: #FFFFFF;
    background: rgba(255, 255, 255, 55);
}

QLineEdit, QSpinBox, QDateEdit, QTextEdit {
    min-height: 36px;
    padding: 0 12px;
    border: 1px solid #DCE5EC;
    border-radius: 9px;
    background: #FFFFFF;
    color: #34495E;
    selection-background-color: #BFE8DE;
}
QTextEdit { padding: 9px 12px; }
QDateEdit { padding-left: 4px; padding-right: 4px; }
QLineEdit:focus, QSpinBox:focus, QDateEdit:focus, QTextEdit:focus {
    border: 1px solid #16A085;
    background: #FBFEFD;
}
QLineEdit:disabled, QSpinBox:disabled, QDateEdit:disabled, QTextEdit:disabled {
    background: #EEF2F5;
    color: #98A6AF;
}

QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }

QListWidget#historyList {
    border: 1px solid #DCE5EC;
    border-radius: 12px;
    background: #FFFFFF;
    outline: none;
}
QListWidget#historyList::item {
    min-height: 48px;
    padding: 11px 14px;
    border-bottom: 1px solid #EEF2F5;
    color: #526777;
}
QListWidget#historyList::item:selected {
    background: #EAF7F4;
    color: #123B5D;
    border-left: 3px solid #16A085;
}
QListWidget#historyList::item:hover { background: #F5FAF9; }

QProgressBar {
    min-height: 7px;
    max-height: 7px;
    border: none;
    border-radius: 3px;
    background: #E5EBEF;
    text-align: center;
}
QProgressBar::chunk { border-radius: 3px; background: #16A085; }

QSplitter::handle { background: #F4F7FB; width: 10px; }
QStatusBar {
    border-top: 1px solid #DCE5EC;
    background: #FFFFFF;
    color: #718096;
}
"""


def apply_theme(app) -> None:
    """Apply the shared font and stylesheet to a QApplication."""
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(APP_STYLESHEET)
