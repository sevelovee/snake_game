"""Главное меню игры."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..config import DIFFICULTIES, MODES
from ..database import ScoreDatabase, ScoreEntry
from ..settings import SettingsStore
from .icon import make_app_icon
from .styles import ACCENT, BRONZE, GOLD, SILVER, app_font
from .widgets import hline, make_button, make_label


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            # Сначала убираем виджет с экрана, чтобы старые строки не
            # накладывались на новые до обработки очереди удаления.
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            _clear_layout(item.layout())


class MenuPage(QWidget):
    """Стартовый экран: название игры, статистика, кнопки и топ-3."""

    play_requested = Signal()
    leaderboard_requested = Signal()
    settings_requested = Signal()

    def __init__(
        self,
        settings: SettingsStore,
        db: ScoreDatabase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.db = db

        root = QVBoxLayout(self)
        root.setContentsMargins(48, 34, 48, 28)
        root.setSpacing(0)

        root.addLayout(self._build_header())
        root.addSpacing(18)

        content = QHBoxLayout()
        content.setSpacing(48)
        content.addLayout(self._build_left(), 1)
        content.addLayout(self._build_right(), 0)
        root.addLayout(content, 1)

        footer = make_label(
            "Управление: ← ↑ ↓ → или WASD · Пробел — пауза · R — заново",
            "small",
        )
        footer.setFont(app_font(12))
        root.addWidget(footer)

        self.refresh()

    # ------------------------------------------------------------------ шапка
    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(10)

        logo = QLabel()
        logo.setPixmap(make_app_icon().pixmap(28, 28))
        header.addWidget(logo)

        wordmark = QLabel("ЗМЕЙКА")
        wordmark.setFont(app_font(15, QFont.Weight.Bold, 2.6))
        header.addWidget(wordmark)

        version = make_label("v1.0", "small")
        version.setFont(app_font(11))
        header.addWidget(version)
        header.addStretch(1)

        self.player_button = make_button("Игрок: Игрок", "ghost")
        self.player_button.setToolTip("Изменить имя игрока")
        self.player_button.clicked.connect(self._edit_name)
        header.addWidget(self.player_button)
        return header

    # ------------------------------------------------------------- левая часть
    def _build_left(self) -> QVBoxLayout:
        left = QVBoxLayout()
        left.setSpacing(0)
        left.addStretch(1)

        eyebrow = QLabel("КУРСОВОЙ ПРОЕКТ · PYTHON · PYSIDE6 · SQLITE")
        eyebrow.setFont(app_font(11, QFont.Weight.Bold, 1.6))
        eyebrow.setStyleSheet(f"color: {ACCENT};")
        left.addWidget(eyebrow)
        left.addSpacing(14)

        title = QLabel(f'Змейка<span style="color:{ACCENT}">.</span>')
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setFont(app_font(86, QFont.Weight.Black))
        left.addWidget(title)
        left.addSpacing(12)

        subtitle = QLabel(
            "Классика на Python с таблицей рекордов. Съешьте яблоко, "
            "не врежьтесь в себя — и попадите в топ."
        )
        subtitle.setProperty("role", "muted")
        subtitle.setFont(app_font(17))
        subtitle.setWordWrap(True)
        subtitle.setMaximumWidth(540)
        left.addWidget(subtitle)
        left.addSpacing(26)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        best_card, self.best_value = self._stat_card("РЕКОРД")
        games_card, self.games_value = self._stat_card("РЕЗУЛЬТАТОВ")
        stats.addWidget(best_card)
        stats.addWidget(games_card)
        stats.addStretch(1)
        left.addLayout(stats)
        left.addSpacing(30)

        play = make_button("Играть", "primary")
        play.setFont(app_font(18, QFont.Weight.Bold))
        play.setFixedSize(320, 58)
        play.clicked.connect(self.play_requested.emit)
        left.addWidget(play)
        left.addSpacing(10)

        leaderboard = make_button("Таблица рекордов", "secondary")
        leaderboard.setFont(app_font(15, QFont.Weight.DemiBold))
        leaderboard.setFixedSize(320, 48)
        leaderboard.clicked.connect(self.leaderboard_requested.emit)
        left.addWidget(leaderboard)
        left.addSpacing(2)

        settings = make_button("Настройки", "ghost")
        settings.setFixedSize(320, 40)
        settings.clicked.connect(self.settings_requested.emit)
        left.addWidget(settings)

        left.addStretch(1)
        return left

    def _stat_card(self, caption: str) -> tuple[QFrame, QLabel]:
        card = QFrame()
        card.setProperty("role", "stat")
        card.setFixedSize(170, 76)
        box = QVBoxLayout(card)
        box.setContentsMargins(16, 11, 16, 11)
        box.setSpacing(0)

        title = make_label(caption, "caption")
        title.setFont(app_font(10, QFont.Weight.Bold, 1.2))
        value = QLabel("0")
        value.setFont(app_font(24, QFont.Weight.Black))
        box.addWidget(title)
        box.addWidget(value)
        return card, value

    # ------------------------------------------------------------ правая часть
    def _build_right(self) -> QVBoxLayout:
        right = QVBoxLayout()
        right.setSpacing(16)
        right.addStretch(1)

        card = QFrame()
        card.setProperty("role", "card")
        card.setFixedWidth(360)
        box = QVBoxLayout(card)
        box.setContentsMargins(24, 22, 24, 18)
        box.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("Лучшие результаты")
        title.setFont(app_font(17, QFont.Weight.DemiBold))
        header.addWidget(title)
        header.addStretch(1)
        badge = make_label("ТОП-3", "pill")
        badge.setFont(app_font(11, QFont.Weight.Bold, 0.6))
        header.addWidget(badge)
        box.addLayout(header)

        self.top_rows = QVBoxLayout()
        self.top_rows.setSpacing(13)
        box.addLayout(self.top_rows)

        box.addWidget(hline())

        link = make_button("Вся таблица →", "link")
        link.setFont(app_font(13, QFont.Weight.Bold))
        link.clicked.connect(self.leaderboard_requested.emit)
        box.addWidget(link, alignment=Qt.AlignmentFlag.AlignLeft)

        right.addWidget(card)

        tip = QFrame()
        tip.setProperty("role", "tip")
        tip.setFixedWidth(360)
        tip_box = QVBoxLayout(tip)
        tip_box.setContentsMargins(20, 16, 20, 16)
        tip_box.setSpacing(5)
        tip_title = QLabel("СОВЕТ")
        tip_title.setFont(app_font(10, QFont.Weight.Bold, 1.4))
        tip_title.setStyleSheet(f"color: {ACCENT};")
        tip_text = make_label(
            "Каждое пятое яблоко ускоряет змейку. На среднем и сложном "
            "уровнях на поле появляются препятствия.",
            "small",
        )
        tip_text.setFont(app_font(12))
        tip_text.setWordWrap(True)
        tip_box.addWidget(tip_title)
        tip_box.addWidget(tip_text)
        right.addWidget(tip)

        right.addStretch(1)
        return right

    # --------------------------------------------------------------- данные
    def refresh(self) -> None:
        name = self.settings.player_name.strip() or "Игрок"
        self.player_button.setText(f"Игрок: {name}  ✎")
        self.best_value.setText(str(self.db.best_score()))
        self.games_value.setText(str(self.db.games_count()))

        _clear_layout(self.top_rows)
        entries = self.db.top_scores(3)
        if not entries:
            empty = QWidget()
            empty_box = QVBoxLayout(empty)
            empty_box.setContentsMargins(0, 6, 0, 6)
            empty_box.setSpacing(4)
            title = QLabel("Пока нет рекордов")
            title.setFont(app_font(15, QFont.Weight.DemiBold))
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint = make_label("Сыграйте первую партию —\nи ваше имя появится здесь.", "small")
            hint.setFont(app_font(12))
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_box.addWidget(title)
            empty_box.addWidget(hint)
            self.top_rows.addWidget(empty)
            return

        rank_colors = (GOLD, SILVER, BRONZE)
        for index, entry in enumerate(entries):
            self.top_rows.addWidget(self._score_row(index + 1, entry, rank_colors[index]))

    def _score_row(self, rank: int, entry: ScoreEntry, color: str) -> QWidget:
        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)

        rank_label = QLabel(str(rank))
        rank_label.setFixedWidth(22)
        rank_label.setFont(app_font(18, QFont.Weight.Black))
        rank_label.setStyleSheet(f"color: {color};")
        rank_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        box.addWidget(rank_label)

        info = QVBoxLayout()
        info.setSpacing(1)
        name = QLabel(entry.player)
        name.setFont(app_font(15, QFont.Weight.DemiBold))
        difficulty = DIFFICULTIES.get(entry.difficulty)
        mode = MODES.get(entry.mode)
        meta = make_label(
            f"{difficulty.title if difficulty else entry.difficulty} · "
            f"{mode.title if mode else entry.mode}",
            "small",
        )
        meta.setFont(app_font(11))
        info.addWidget(name)
        info.addWidget(meta)
        box.addLayout(info, 1)

        score = QLabel(str(entry.score))
        score.setFont(app_font(17, QFont.Weight.Black))
        score.setStyleSheet(f"color: {ACCENT};")
        box.addWidget(score, alignment=Qt.AlignmentFlag.AlignTop)
        return row

    # ---------------------------------------------------------------- события
    def _edit_name(self) -> None:
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Имя игрока")
        dialog.setLabelText("Как вас зовут?")
        dialog.setTextValue(self.settings.player_name)
        dialog.setOkButtonText("Сохранить")
        dialog.setCancelButtonText("Отмена")
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.settings.player_name = dialog.textValue()
            self.refresh()
