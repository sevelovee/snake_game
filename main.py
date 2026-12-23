"""Точка входа в игру «Змейка».

Запуск:
    python main.py
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from snake.config import APP_ID, APP_TITLE, APP_VERSION, ORG_NAME
from snake.platform_setup import ensure_qt_plugins_visible
from snake.ui.main_window import MainWindow
from snake.ui.styles import apply_theme


def main() -> int:
    ensure_qt_plugins_visible()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    app.setApplicationDisplayName(APP_TITLE)
    app.setOrganizationName(ORG_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setDesktopFileName(APP_ID)
    apply_theme(app)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
