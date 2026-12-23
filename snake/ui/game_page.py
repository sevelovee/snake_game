"""Игровой экран: поле, панель счёта, пауза и окно окончания партии."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..config import CELL_SIZE, DIFFICULTIES, GRID_COLS, GRID_ROWS, MODES
from ..database import ScoreDatabase
from ..models import Direction, SnakeGame, StepEvent
from ..settings import SettingsStore
from ..sounds import SoundManager
from .board import BoardWidget
from .styles import ACCENT, GOLD, app_font
from .widgets import hline, make_button, make_label

# Стрелки, WASD и те же клавиши на русской раскладке (ц/ф/ы/в).
KEY_DIRECTIONS: dict[int, Direction] = {
    int(Qt.Key.Key_Up): Direction.UP,
    int(Qt.Key.Key_Down): Direction.DOWN,
    int(Qt.Key.Key_Left): Direction.LEFT,
    int(Qt.Key.Key_Right): Direction.RIGHT,
    int(Qt.Key.Key_W): Direction.UP,
    int(Qt.Key.Key_S): Direction.DOWN,
    int(Qt.Key.Key_A): Direction.LEFT,
    int(Qt.Key.Key_D): Direction.RIGHT,
}
for _letter, _direction in (
    ("ц", Direction.UP),
    ("ф", Direction.LEFT),
    ("ы", Direction.DOWN),
    ("в", Direction.RIGHT),
):
    KEY_DIRECTIONS[ord(_letter)] = _direction
    KEY_DIRECTIONS[ord(_letter.upper())] = _direction


class GameOverOverlay(QWidget):
    """Полупрозрачный слой поверх поля с итогами партии."""

    restart_requested = Signal()
    leaderboard_requested = Signal()
    menu_requested = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 28)
        root.addStretch(1)

        panel = QFrame()
        panel.setProperty("role", "card")
        panel.setFixedWidth(420)
        box = QVBoxLayout(panel)
        box.setContentsMargins(30, 26, 30, 26)
        box.setSpacing(6)

        self.title = QLabel("Игра окончена")
        self.title.setFont(app_font(30, QFont.Weight.Black))
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.subtitle = make_label("", "muted")
        self.subtitle.setFont(app_font(13))
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle.setWordWrap(True)

        score_caption = make_label("СЧЁТ", "caption")
        score_caption.setFont(app_font(10, QFont.Weight.Bold, 1.5))
        score_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.score_value = QLabel("0")
        self.score_value.setFont(app_font(56, QFont.Weight.Black))
        self.score_value.setStyleSheet(f"color: {ACCENT};")
        self.score_value.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.record_label = make_label("НОВЫЙ РЕКОРД", "record")
        self.record_label.setFont(app_font(10, QFont.Weight.Bold, 1.5))
        self.record_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.record_label.hide()

        box.addWidget(self.title)
        box.addWidget(self.subtitle)
        box.addSpacing(6)
        box.addWidget(score_caption)
        box.addWidget(self.score_value)
        box.addWidget(self.record_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        box.addSpacing(14)

        restart = make_button("Играть снова", "primary")
        restart.setFont(app_font(15, QFont.Weight.Bold))
        restart.setFixedHeight(48)
        restart.clicked.connect(self.restart_requested.emit)
        box.addWidget(restart)

        leaderboard = make_button("Таблица рекордов", "secondary")
        leaderboard.setFont(app_font(13, QFont.Weight.DemiBold))
        leaderboard.setFixedHeight(44)
        leaderboard.clicked.connect(self.leaderboard_requested.emit)
        box.addWidget(leaderboard)

        menu = make_button("В меню", "ghost")
        menu.setFont(app_font(13))
        menu.clicked.connect(self.menu_requested.emit)
        box.addWidget(menu)

        root.addWidget(panel, alignment=Qt.AlignmentFlag.AlignHCenter)
        root.addStretch(1)
        self.hide()

    def show_result(self, score: int, is_record: bool, won: bool, saved: bool) -> None:
        self.title.setText("Победа!" if won else "Игра окончена")
        if won:
            subtitle = "Поле заполнено целиком. Идеальная партия!"
        elif is_record:
            subtitle = "Новый рекорд! Результат сохранён в таблице."
        elif saved:
            subtitle = "Результат добавлен в таблицу рекордов."
        else:
            subtitle = "Ни одного яблока. В следующий раз получится!"
        self.subtitle.setText(subtitle)

        self.score_value.setText(str(score))
        self.score_value.setStyleSheet(f"color: {GOLD if is_record else ACCENT};")
        self.record_label.setVisible(is_record)
        self.show()
        self.raise_()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(5, 9, 7, 205))
        painter.drawRoundedRect(
            QRectF(self.rect()).adjusted(0, 0, -1, -1), 18, 18
        )
        painter.end()


class GamePage(QWidget):
    """Управляет партией: таймеры, ввод, счёт и сохранение результата."""

    back_requested = Signal()
    leaderboard_requested = Signal()

    def __init__(
        self,
        settings: SettingsStore,
        db: ScoreDatabase,
        sounds: SoundManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.db = db
        self.sounds = sounds

        self.game: SnakeGame | None = None
        self._started = False
        self._paused = False
        self._over = False
        self._countdown_left = 0
        self._record_before = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)
        self.countdown_timer = QTimer(self)
        self.countdown_timer.setInterval(650)
        self.countdown_timer.timeout.connect(self._on_countdown)

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._build_ui()

    # -------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 34, 40, 26)
        root.setSpacing(0)

        header = QHBoxLayout()
        header.setSpacing(10)
        back = make_button("←  В меню", "ghost")
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)
        header.addStretch(1)
        self.player_pill = make_label("Игрок: Игрок", "pill")
        self.info_pill = make_label("Средний · Стены", "pill")
        for pill in (self.player_pill, self.info_pill):
            pill.setFont(app_font(11, QFont.Weight.DemiBold))
            header.addWidget(pill)
        root.addLayout(header)
        root.addSpacing(18)

        content = QHBoxLayout()
        content.setSpacing(24)

        self.board_container = QFrame()
        self.board_container.setProperty("role", "boardFrame")
        self.board_container.setFixedSize(
            GRID_COLS * CELL_SIZE + 20, GRID_ROWS * CELL_SIZE + 20
        )
        board_box = QVBoxLayout(self.board_container)
        board_box.setContentsMargins(10, 10, 10, 10)
        self.board = BoardWidget(GRID_COLS, GRID_ROWS, CELL_SIZE)
        board_box.addWidget(self.board)
        self.overlay = GameOverOverlay(self.board_container)
        content.addWidget(self.board_container)

        content.addWidget(self._build_side())
        root.addLayout(content)
        root.addStretch(1)

        footer = make_label(
            "Стрелки или WASD — движение · Пробел / Esc — пауза · R — заново",
            "small",
        )
        footer.setFont(app_font(12))
        root.addWidget(footer)

        self.overlay.restart_requested.connect(self.start_new_game)
        self.overlay.leaderboard_requested.connect(self.leaderboard_requested.emit)
        self.overlay.menu_requested.connect(self.back_requested.emit)

    def _build_side(self) -> QWidget:
        side = QWidget()
        side.setFixedWidth(276)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        # --- карточка счёта ------------------------------------------------
        score_card = QFrame()
        score_card.setProperty("role", "card")
        score_box = QVBoxLayout(score_card)
        score_box.setContentsMargins(20, 18, 20, 18)
        score_box.setSpacing(4)

        caption = make_label("СЧЁТ", "caption")
        caption.setFont(app_font(10, QFont.Weight.Bold, 1.5))
        self.score_value = QLabel("0")
        self.score_value.setFont(app_font(54, QFont.Weight.Black))
        score_box.addWidget(caption)
        score_box.addWidget(self.score_value)
        score_box.addSpacing(2)
        score_box.addWidget(hline())
        score_box.addSpacing(4)

        self.best_value = QLabel("0")
        self.best_value.setFont(app_font(14, QFont.Weight.Bold))
        self.best_value.setStyleSheet(f"color: {ACCENT};")
        self.length_value = QLabel("3")
        self.length_value.setFont(app_font(14, QFont.Weight.Bold))
        self.speed_value = QLabel("×1")
        self.speed_value.setFont(app_font(14, QFont.Weight.Bold))

        score_box.addLayout(self._stat_row("Рекорд", self.best_value))
        score_box.addLayout(self._stat_row("Длина", self.length_value))
        score_box.addLayout(self._stat_row("Скорость", self.speed_value))
        layout.addWidget(score_card)

        # --- карточка управления ------------------------------------------
        controls_card = QFrame()
        controls_card.setProperty("role", "card")
        controls_box = QVBoxLayout(controls_card)
        controls_box.setContentsMargins(18, 16, 18, 16)
        controls_box.setSpacing(7)

        controls_caption = make_label("УПРАВЛЕНИЕ", "caption")
        controls_caption.setFont(app_font(10, QFont.Weight.Bold, 1.5))
        controls_box.addWidget(controls_caption)
        controls_box.addSpacing(2)

        for keys, action in (
            ("← ↑ ↓ → / WASD", "движение"),
            ("Пробел / Esc", "пауза"),
            ("R", "начать заново"),
        ):
            row = QHBoxLayout()
            row.setSpacing(8)
            key_label = make_label(keys, "kbd")
            key_label.setFont(app_font(10, QFont.Weight.DemiBold))
            action_label = make_label(action, "small")
            action_label.setFont(app_font(12))
            row.addWidget(key_label)
            row.addWidget(action_label)
            row.addStretch(1)
            controls_box.addLayout(row)
        layout.addWidget(controls_card)
        layout.addStretch(1)

        self.pause_button = make_button("Старт", "secondary")
        self.pause_button.setFont(app_font(14, QFont.Weight.DemiBold))
        self.pause_button.setFixedHeight(44)
        self.pause_button.clicked.connect(self.toggle_pause)
        layout.addWidget(self.pause_button)

        self.restart_button = make_button("Заново", "ghost")
        self.restart_button.setFont(app_font(13))
        self.restart_button.setFixedHeight(38)
        self.restart_button.clicked.connect(self.start_new_game)
        layout.addWidget(self.restart_button)
        return side

    def _stat_row(self, title: str, value: QLabel) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(6)
        label = make_label(title, "small")
        label.setFont(app_font(12))
        row.addWidget(label)
        row.addStretch(1)
        row.addWidget(value)
        return row

    # ------------------------------------------------------------------ партия
    def start_new_game(self) -> None:
        """Начать новую партию с текущими настройками."""
        self._stop_timers()
        self.game = SnakeGame(
            difficulty=DIFFICULTIES[self.settings.difficulty],
            mode=self.settings.mode,
        )
        self.board.set_game(self.game)
        self._started = False
        self._paused = False
        self._over = False
        self._countdown_left = 0
        self._record_before = self.db.best_score()
        self.overlay.hide()
        self.pause_button.setEnabled(True)
        self.pause_button.setText("Старт")
        self.board.show_overlay("Готовы?", "Пробел или стрелка — начать")
        self._update_hud()
        self.setFocus()

    def begin(self) -> None:
        """Запустить отсчёт 3–2–1 перед началом движения."""
        if self.game is None or self._started or self._over:
            return
        self._started = True
        self._paused = False
        self._countdown_left = 3
        self.board.show_overlay("3", "Приготовьтесь…")
        self.countdown_timer.start()
        self.pause_button.setText("Пауза")
        self.sounds.play("start")

    def toggle_pause(self) -> None:
        """Пауза/продолжение; до старта — запуск партии."""
        if self.game is None or self._over:
            return
        if not self._started:
            self.begin()
            return
        if self._countdown_left > 0:
            return
        if self._paused:
            self._resume()
        else:
            self._pause()

    def _pause(self) -> None:
        self._paused = True
        self.timer.stop()
        self.board.show_overlay("Пауза", "Пробел — продолжить")
        self.pause_button.setText("Продолжить")
        self.sounds.play("click")

    def _resume(self) -> None:
        if self.game is None:
            return
        self._paused = False
        self.board.clear_overlay()
        self.timer.start(self.game.tick_ms)
        self.pause_button.setText("Пауза")
        self.sounds.play("click")

    def pause_if_running(self) -> None:
        """Поставить на паузу, если окно потеряло фокус."""
        if (
            self.game is not None
            and self._started
            and not self._over
            and not self._paused
            and self._countdown_left == 0
            and self.timer.isActive()
        ):
            self._pause()

    def stop(self) -> None:
        """Остановить таймеры (при уходе с экрана)."""
        self._stop_timers()

    def _stop_timers(self) -> None:
        self.timer.stop()
        self.countdown_timer.stop()
        self._countdown_left = 0

    # ------------------------------------------------------------------ события
    def _on_countdown(self) -> None:
        if self.game is None:
            self.countdown_timer.stop()
            return
        self._countdown_left -= 1
        if self._countdown_left <= 0:
            self.countdown_timer.stop()
            self.board.clear_overlay()
            self.timer.start(self.game.tick_ms)
        else:
            self.board.show_overlay(str(self._countdown_left), "Приготовьтесь…")
            self.sounds.play("click")

    def _on_tick(self) -> None:
        if self.game is None:
            return
        result = self.game.step()
        self.board.update()

        if result.event is StepEvent.ATE:
            self.sounds.play("eat")
            self.timer.setInterval(self.game.tick_ms)
        elif result.event is StepEvent.DIED:
            self._finish(won=False)
            return
        elif result.event is StepEvent.WON:
            self._finish(won=True)
            return
        self._update_hud()

    def _finish(self, won: bool) -> None:
        if self.game is None:
            return
        self._stop_timers()
        self._started = True
        self._paused = False
        self._over = True

        score = self.game.score
        is_record = score > self._record_before and score > 0
        saved = score > 0
        if saved:
            self.db.add_score(
                self.settings.player_name,
                score,
                self.game.difficulty.key,
                self.game.mode,
            )

        self.pause_button.setEnabled(False)
        self.pause_button.setText("Пауза")
        self._update_hud()
        self.overlay.show_result(score, is_record, won, saved)
        self.sounds.play("record" if is_record else "game_over")

    def _update_hud(self) -> None:
        if self.game is None:
            return
        name = self.settings.player_name.strip() or "Игрок"
        self.player_pill.setText(f"Игрок: {name}")
        self.info_pill.setText(
            f"{self.game.difficulty.title} · {MODES[self.game.mode].title}"
        )
        self.score_value.setText(str(self.game.score))
        self.best_value.setText(str(max(self._record_before, self.game.score)))
        self.length_value.setText(str(len(self.game.snake)))
        self.speed_value.setText(f"×{self.game.speed_level}")

    # ---------------------------------------------------------------- клавиши
    def keyPressEvent(self, event) -> None:
        if self.game is None:
            super().keyPressEvent(event)
            return

        key = event.key()
        if key == int(Qt.Key.Key_Escape):
            if not self._over:
                self.toggle_pause()
            return
        if key == int(Qt.Key.Key_Space):
            if not self._over:
                self.toggle_pause()
            return
        if key == int(Qt.Key.Key_R):
            self.start_new_game()
            return

        direction = KEY_DIRECTIONS.get(key)
        if direction is not None:
            if self._over:
                return
            if not self._started:
                self.begin()
            if self._paused:
                return
            self.game.set_direction(direction)
            return

        super().keyPressEvent(event)
