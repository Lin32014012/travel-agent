"""旅游规划助手桌面客户端入口。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication

try:
    from .main_window import MainWindow
    from .theme import apply_theme
except ImportError:  # Support direct execution: python desktop_app/main.py
    from main_window import MainWindow
    from theme import apply_theme


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("旅游规划助手")
    apply_theme(app)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
