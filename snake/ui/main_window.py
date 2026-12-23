"""Главное окно приложения и навигация между экранами."""

from __future__ import annotations

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from ..config import APP_TITLE
from ..database import ScoreDatabase
from ..settings import SettingsStore
from ..sounds import SoundManager
from .game_page import GamePage
from .icon import make_app_icon
from .leaderboard_page import LeaderboardPage
from .menu_page import MenuPage
from .settings_page import SettingsPage


class MainWindow(QMainWindow):
    """Окно с четырьмя экранами: меню, игра, рекорды и настройки."""

    def __init__(
        self,
        db: ScoreDatabase | None = None,
        settings: SettingsStore | None = None,
        sounds: SoundManager | None = None,
    ) -> None:
        super().__init__()
        self.settings = settings or SettingsStore()
        self.db = db or ScoreDatabase()
        self.sounds = sounds or SoundManager(self.settings.sound_enabled)

        self.setWindowTitle(f"{APP_TITLE} — курсовой проект")
        self.setWindowIcon(make_app_icon())
        self.setFixedSize(1120, 760)

        root = QWidget()
        root.setObjectName("root")
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        self.setCentralWidget(root)

        self.menu_page = MenuPage(self.settings, self.db)
        self.game_page = GamePage(self.settings, self.db, self.sounds)
        self.leaderboard_page = LeaderboardPage(self.db)
        self.settings_page = SettingsPage(self.settings, self.sounds)

        for page in (
            self.menu_page,
            self.game_page,
            self.leaderboard_page,
            self.settings_page,
        ):
            self.stack.addWidget(page)

        self._leaderboard_return = "menu"

        self.menu_page.play_requested.connect(self._start_game)
        self.menu_page.leaderboard_requested.connect(
            lambda: self._show_leaderboard("menu")
        )
        self.menu_page.settings_requested.connect(lambda: self.show_page("settings"))

        self.game_page.back_requested.connect(self._leave_game)
        self.game_page.leaderboard_requested.connect(
            lambda: self._show_leaderboard("game")
        )

        self.leaderboard_page.back_requested.connect(self._leaderboard_back)
        self.settings_page.back_requested.connect(lambda: self.show_page("menu"))

        self.show_page("menu")

    # ------------------------------------------------------------- навигация
    def show_page(self, name: str) -> None:
        pages = {
            "menu": self.menu_page,
            "game": self.game_page,
            "leaderboard": self.leaderboard_page,
            "settings": self.settings_page,
        }
        page = pages[name]

        if name == "menu":
            self.menu_page.refresh()
        elif name == "leaderboard":
            self.leaderboard_page.refresh()
        elif name == "settings":
            self.settings_page.refresh()

        self.stack.setCurrentWidget(page)
        if name == "game":
            self.game_page.setFocus()

    def _start_game(self) -> None:
        self.game_page.start_new_game()
        self.show_page("game")
        self.game_page.setFocus()

    def _leave_game(self) -> None:
        self.game_page.stop()
        self.show_page("menu")

    def _show_leaderboard(self, return_to: str) -> None:
        self._leaderboard_return = return_to
        self.show_page("leaderboard")

    def _leaderboard_back(self) -> None:
        self.show_page(self._leaderboard_return)
        if self._leaderboard_return == "game":
            self.game_page.setFocus()

    # ---------------------------------------------------------------- события
    def event(self, event) -> bool:
        if (
            event.type() == QEvent.Type.WindowDeactivate
            and self.stack.currentWidget() is self.game_page
        ):
            self.game_page.pause_if_running()
        return super().event(event)

    def closeEvent(self, event) -> None:
        self.game_page.stop()
        self.settings.sync()
        self.db.close()
        super().closeEvent(event)
