"""Интерфейсные тесты (off-screen): навигация, ввод, пауза, сохранение рекорда.

Тесты работают без реального окна: перед импортом PySide6 включается
платформа ``offscreen``. Звук отключён, база данных и настройки — временные.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from collections import deque
from pathlib import Path

if not os.environ.get("QT_QPA_PLATFORM"):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QEvent, QSettings, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from snake.database import ScoreDatabase
from snake.models import Direction
from snake.platform_setup import ensure_qt_plugins_visible
from snake.settings import SettingsStore
from snake.sounds import SoundManager
from snake.ui.main_window import MainWindow
from snake.ui.styles import apply_theme

_app: QApplication | None = None


def setUpModule() -> None:
    global _app
    ensure_qt_plugins_visible()
    _app = QApplication.instance() or QApplication([])
    apply_theme(_app)


class WindowTestCase(unittest.TestCase):
    """Общая подготовка: временные БД и настройки, новое окно."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.db = ScoreDatabase(tmp / "scores.db")
        self.qsettings = QSettings(str(tmp / "settings.ini"), QSettings.Format.IniFormat)
        self.settings = SettingsStore(self.qsettings)
        self.settings.player_name = "Тестер"
        self.settings.difficulty = "easy"
        self.settings.mode = "walls"
        self.settings.sound_enabled = False
        self.win = MainWindow(db=self.db, settings=self.settings, sounds=SoundManager(False))
        self.win.show()
        QApplication.processEvents()

    def tearDown(self) -> None:
        self.win.close()
        QApplication.processEvents()
        self._tmp.cleanup()

    def press(self, key: Qt.Key) -> None:
        QTest.keyClick(self.win.game_page, key)
        QApplication.processEvents()


class NavigationTests(WindowTestCase):
    def test_pages_navigation(self) -> None:
        win = self.win
        self.assertIs(win.stack.currentWidget(), win.menu_page)

        win.menu_page.settings_requested.emit()
        QApplication.processEvents()
        self.assertIs(win.stack.currentWidget(), win.settings_page)
        win.settings_page.back_requested.emit()
        QApplication.processEvents()
        self.assertIs(win.stack.currentWidget(), win.menu_page)

        win.menu_page.leaderboard_requested.emit()
        QApplication.processEvents()
        self.assertIs(win.stack.currentWidget(), win.leaderboard_page)
        self.assertIs(win.leaderboard_page.stack.currentWidget(), win.leaderboard_page.empty)
        win.leaderboard_page.back_requested.emit()
        QApplication.processEvents()
        self.assertIs(win.stack.currentWidget(), win.menu_page)

    def test_game_over_leaderboard_returns_to_game(self) -> None:
        win = self.win
        win._start_game()
        page = win.game_page
        page._finish(won=False)
        page.leaderboard_requested.emit()
        QApplication.processEvents()
        self.assertIs(win.stack.currentWidget(), win.leaderboard_page)
        win.leaderboard_page.back_requested.emit()
        QApplication.processEvents()
        self.assertIs(win.stack.currentWidget(), page)


class GameInputTests(WindowTestCase):
    def test_space_starts_countdown_and_pause(self) -> None:
        win = self.win
        win.menu_page.play_requested.emit()
        QApplication.processEvents()
        page = win.game_page
        self.assertIs(win.stack.currentWidget(), page)
        self.assertFalse(page._started)
        self.assertEqual(page.board._overlay_title, "Готовы?")

        self.press(Qt.Key.Key_Space)
        self.assertTrue(page._started)
        self.assertEqual(page._countdown_left, 3)
        self.assertEqual(page.board._overlay_title, "3")

        # Во время отсчёта пауза не срабатывает.
        self.press(Qt.Key.Key_Space)
        self.assertEqual(page._countdown_left, 3)

        # Досчитываем отсчёт вручную и проверяем, что таймер запустился.
        page._countdown_left = 1
        page._on_countdown()
        self.assertTrue(page.timer.isActive())
        self.assertEqual(page.board._overlay_title, "")

        # Пауза останавливает таймер и движение.
        self.press(Qt.Key.Key_Space)
        self.assertTrue(page._paused)
        self.assertFalse(page.timer.isActive())
        self.assertEqual(page.pause_button.text(), "Продолжить")
        head = page.game.head
        QTest.qWait(220)
        self.assertEqual(page.game.head, head)

        # Escape продолжает игру.
        self.press(Qt.Key.Key_Escape)
        self.assertFalse(page._paused)
        self.assertTrue(page.timer.isActive())
        page.stop()

    def test_window_deactivate_pauses_running_game(self) -> None:
        win = self.win
        win._start_game()
        page = win.game_page
        page.countdown_timer.stop()
        page._started = True
        page._countdown_left = 0
        page.board.clear_overlay()
        page.timer.start(page.game.tick_ms)
        self.assertFalse(page._paused)

        # Потеря фокуса окном ставит идущую партию на паузу.
        QApplication.sendEvent(win, QEvent(QEvent.Type.WindowDeactivate))
        self.assertTrue(page._paused)
        self.assertFalse(page.timer.isActive())
        self.assertEqual(page.board._overlay_title, "Пауза")

        # На других экранах событие не должно влиять на игру.
        win.show_page("menu")
        QApplication.sendEvent(win, QEvent(QEvent.Type.WindowDeactivate))
        self.assertTrue(page._paused)
        page.stop()

    def test_arrows_and_restart(self) -> None:
        win = self.win
        win._start_game()
        page = win.game_page
        # Стрелка влево — разворот против текущего движения вправо, он запрещён,
        # но отсчёт при этом уже запускается.
        self.press(Qt.Key.Key_Left)
        self.assertTrue(page._started)
        self.assertIs(page.game._pending, Direction.RIGHT)
        # Стрелка вверх задаёт допустимое направление.
        self.press(Qt.Key.Key_Up)
        self.assertIs(page.game._pending, Direction.UP)
        # R запускает новую партию в состоянии «Готовы?».
        self.press(Qt.Key.Key_R)
        self.assertFalse(page._started)
        self.assertEqual(page.game.score, 0)
        self.assertEqual(page.board._overlay_title, "Готовы?")


class GameResultTests(WindowTestCase):
    def test_eating_updates_hud(self) -> None:
        win = self.win
        win._start_game()
        page = win.game_page
        page.countdown_timer.stop()
        page._started = True
        page._countdown_left = 0
        page.board.clear_overlay()

        head_x, head_y = page.game.head
        page.game.food = (head_x + 1, head_y)
        page._on_tick()

        self.assertEqual(page.game.score, 10)
        self.assertEqual(len(page.game.snake), 4)
        self.assertEqual(page.score_value.text(), "10")
        self.assertEqual(page.length_value.text(), "4")
        self.assertEqual(page.best_value.text(), "10")

    def test_game_over_saves_score_and_restart_works(self) -> None:
        win = self.win
        win._start_game()
        page = win.game_page
        page.countdown_timer.stop()

        # Съедаем яблоко, затем врезаемся в правую стену.
        head_x, head_y = page.game.head
        page.game.food = (head_x + 1, head_y)
        page._on_tick()
        page.game.snake = deque([(23, 5), (22, 5), (21, 5)])
        page.game.direction = Direction.RIGHT
        page.game._pending = Direction.RIGHT
        page.game.food = (0, 0)
        page._on_tick()

        self.assertTrue(page._over)
        self.assertTrue(page.overlay.isVisible())
        self.assertEqual(page.overlay.title.text(), "Игра окончена")
        self.assertFalse(page.pause_button.isEnabled())
        self.assertTrue(page.overlay.record_label.isVisibleTo(page.overlay))

        entries = self.db.top_scores()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].player, "Тестер")
        self.assertEqual(entries[0].score, 10)
        self.assertEqual(entries[0].difficulty, "easy")
        self.assertEqual(entries[0].mode, "walls")

        # Меню и таблица рекордов видят новый результат.
        win.show_page("menu")
        self.assertEqual(win.menu_page.best_value.text(), "10")
        self.assertEqual(win.menu_page.games_value.text(), "1")
        win.show_page("leaderboard")
        self.assertEqual(win.leaderboard_page.table.rowCount(), 1)
        self.assertIs(win.leaderboard_page.stack.currentWidget(), win.leaderboard_page.table)

        # R после проигрыша начинает новую партию.
        win.show_page("game")
        self.press(Qt.Key.Key_R)
        self.assertFalse(page._over)
        self.assertFalse(page.overlay.isVisible())
        self.assertEqual(page.game.score, 0)
        self.assertTrue(page.pause_button.isEnabled())


class LeaderboardTests(WindowTestCase):
    def test_clear_with_confirmation(self) -> None:
        self.db.add_score("Никита", 50, "normal", "walls")
        self.db.add_score("Мария", 30, "easy", "wrap")
        win = self.win
        win.show_page("leaderboard")
        page = win.leaderboard_page
        self.assertEqual(page.table.rowCount(), 2)
        self.assertTrue(page.clear_button.isEnabled())

        # Отменяем удаление: данные остаются на месте.
        def reject() -> None:
            box = QApplication.activeModalWidget()
            cancel = next(b for b in box.buttons() if b.text() == "Отмена")
            cancel.click()

        QTimer.singleShot(0, reject)
        page._confirm_clear()
        self.assertEqual(self.db.games_count(), 2)
        self.assertEqual(page.table.rowCount(), 2)

        # Подтверждаем удаление: таблица пустеет, показывается заглушка.
        def confirm() -> None:
            box = QApplication.activeModalWidget()
            delete = next(b for b in box.buttons() if b.text() == "Удалить")
            delete.click()

        QTimer.singleShot(0, confirm)
        page._confirm_clear()
        self.assertEqual(self.db.games_count(), 0)
        self.assertEqual(self.db.best_score(), 0)
        self.assertIs(page.stack.currentWidget(), page.empty)
        self.assertFalse(page.clear_button.isEnabled())
        self.assertEqual(page.record_pill.text(), "РЕКОРД · 0")
        self.assertEqual(page.count_pill.text(), "ЗАПИСЕЙ · 0")


class SettingsTests(WindowTestCase):
    def test_settings_change_and_persist(self) -> None:
        win = self.win
        win.show_page("settings")
        page = win.settings_page

        buttons = {b.text(): b for b in page.difficulty_control.findChildren(QPushButton)}
        buttons["Сложный"].click()
        self.assertEqual(self.settings.difficulty, "hard")
        self.assertIn("75", page.difficulty_hint.text())

        mode_buttons = {b.text(): b for b in page.mode_control.findChildren(QPushButton)}
        mode_buttons["Сквозные края"].click()
        self.assertEqual(self.settings.mode, "wrap")
        self.assertIn("противоположной", page.mode_hint.text())

        page.name_edit.setText("Мария")
        page.name_edit.textEdited.emit("Мария")
        self.assertEqual(self.settings.player_name, "Мария")

        page.sound_switch.click()
        self.assertTrue(self.settings.sound_enabled)
        page.sound_switch.click()
        self.assertFalse(self.settings.sound_enabled)

        # Настройки сохранились в файл QSettings.
        self.settings.sync()
        reread = SettingsStore(
            QSettings(str(Path(self._tmp.name) / "settings.ini"), QSettings.Format.IniFormat)
        )
        self.assertEqual(reread.difficulty, "hard")
        self.assertEqual(reread.mode, "wrap")
        self.assertEqual(reread.player_name, "Мария")
        self.assertFalse(reread.sound_enabled)

        # Новая партия использует выбранные сложность и режим.
        self.settings.difficulty = "normal"
        self.settings.mode = "walls"
        win._start_game()
        game = win.game_page.game
        self.assertEqual(game.difficulty.key, "normal")
        self.assertEqual(game.mode, "walls")
        self.assertEqual(len(game.obstacles), 4)

        win.show_page("menu")
        self.assertIn("Мария", win.menu_page.player_button.text())


if __name__ == "__main__":
    unittest.main()
