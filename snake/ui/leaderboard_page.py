"""Экран таблицы рекордов."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..config import DIFFICULTIES, MODES, TOP_SCORES_LIMIT
from ..database import ScoreDatabase, ScoreEntry
from .styles import ACCENT, BRONZE, GOLD, MUTED, SILVER, app_font
from .widgets import make_button, make_label


class LeaderboardPage(QWidget):
    """Таблица лучших результатов, хранящихся в SQLite."""

    back_requested = Signal()

    def __init__(self, db: ScoreDatabase, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db

        root = QVBoxLayout(self)
        root.setContentsMargins(48, 34, 48, 28)
        root.setSpacing(0)

        header = QHBoxLayout()
        back = make_button("←  Назад", "ghost")
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)
        header.addStretch(1)
        self.clear_button = make_button("Очистить таблицу", "dangerGhost")
        self.clear_button.setFont(app_font(12, QFont.Weight.DemiBold))
        self.clear_button.clicked.connect(self._confirm_clear)
        header.addWidget(self.clear_button)
        root.addLayout(header)
        root.addSpacing(18)

        title_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(4)
        title = QLabel("Таблица рекордов")
        title.setFont(app_font(42, QFont.Weight.Black))
        subtitle = make_label(
            f"Лучшие {TOP_SCORES_LIMIT} результатов за всё время", "muted"
        )
        subtitle.setFont(app_font(15))
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        title_row.addLayout(title_box)
        title_row.addStretch(1)

        pills = QHBoxLayout()
        pills.setSpacing(8)
        self.record_pill = make_label("РЕКОРД · 0", "pill")
        self.count_pill = make_label("ЗАПИСЕЙ · 0", "pill")
        for pill in (self.record_pill, self.count_pill):
            pill.setFont(app_font(11, QFont.Weight.Bold, 0.5))
            pills.addWidget(pill)
        pills_widget = QWidget()
        pills_widget.setLayout(pills)
        title_row.addWidget(pills_widget, alignment=Qt.AlignmentFlag.AlignBottom)
        root.addLayout(title_row)
        root.addSpacing(22)

        card = QFrame()
        card.setProperty("role", "card")
        card_box = QVBoxLayout(card)
        card_box.setContentsMargins(14, 10, 14, 10)

        self.stack = QStackedWidget()
        self.table = self._build_table()
        self.empty = self._build_empty()
        self.stack.addWidget(self.table)
        self.stack.addWidget(self.empty)
        card_box.addWidget(self.stack)
        root.addWidget(card, 1)

        footer = make_label(
            "Рекорды хранятся в базе данных SQLite (scores.db) и сохраняются между запусками.",
            "small",
        )
        footer.setFont(app_font(12))
        root.addSpacing(14)
        root.addWidget(footer)

    # ------------------------------------------------------------------ таблица
    def _build_table(self) -> QTableWidget:
        table = QTableWidget(0, 6)
        table.setHorizontalHeaderLabels(
            ["#", "Игрок", "Счёт", "Сложность", "Режим", "Дата"]
        )
        table.verticalHeader().setVisible(False)
        table.setShowGrid(False)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table.setWordWrap(False)
        table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        header = table.horizontalHeader()
        header.setHighlightSections(False)
        header.setFixedHeight(42)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(0, 52)
        table.setColumnWidth(2, 110)
        table.setColumnWidth(3, 140)
        table.setColumnWidth(4, 160)
        table.setColumnWidth(5, 170)

        for column in range(6):
            item = table.horizontalHeaderItem(column)
            alignment = (
                Qt.AlignmentFlag.AlignCenter
                if column in (0, 2)
                else Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )
            item.setTextAlignment(alignment)
        return table

    def _build_empty(self) -> QWidget:
        empty = QWidget()
        box = QVBoxLayout(empty)
        box.setContentsMargins(0, 0, 0, 0)
        box.addStretch(1)
        title = QLabel("Здесь пока пусто")
        title.setFont(app_font(22, QFont.Weight.DemiBold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = make_label(
            "Сыграйте партию и съешьте хотя бы одно яблоко —\nрезультат появится в таблице.",
            "muted",
        )
        hint.setFont(app_font(14))
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(title)
        box.addSpacing(6)
        box.addWidget(hint)
        box.addStretch(1)
        return empty

    # ------------------------------------------------------------------ данные
    def refresh(self) -> None:
        entries = self.db.top_scores(TOP_SCORES_LIMIT)
        self.record_pill.setText(f"РЕКОРД · {self.db.best_score()}")
        self.count_pill.setText(f"ЗАПИСЕЙ · {self.db.games_count()}")
        self.clear_button.setEnabled(bool(entries))
        if not entries:
            self.stack.setCurrentWidget(self.empty)
            return

        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            self._fill_row(row, entry)
        self.stack.setCurrentWidget(self.table)

    def _fill_row(self, row: int, entry: ScoreEntry) -> None:
        self.table.setRowHeight(row, 46)
        difficulty = DIFFICULTIES.get(entry.difficulty)
        mode = MODES.get(entry.mode)
        medal = (GOLD, SILVER, BRONZE)[row] if row < 3 else MUTED

        values = [
            (str(row + 1), medal, app_font(15, QFont.Weight.Black), Qt.AlignmentFlag.AlignCenter),
            (entry.player, None, app_font(15, QFont.Weight.DemiBold), None),
            (str(entry.score), ACCENT, app_font(17, QFont.Weight.Black), Qt.AlignmentFlag.AlignCenter),
            (
                difficulty.title if difficulty else entry.difficulty,
                MUTED,
                app_font(13),
                None,
            ),
            (mode.title if mode else entry.mode, MUTED, app_font(13), None),
            (entry.created_at_display, MUTED, app_font(12), None),
        ]

        for column, (text, color, font, alignment) in enumerate(values):
            item = QTableWidgetItem(text)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            item.setFont(font)
            if color:
                item.setForeground(QBrush(QColor(color)))
            if alignment is not None:
                item.setTextAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
            else:
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                )
            if row < 3:
                item.setBackground(QBrush(QColor("#16221B")))
            self.table.setItem(row, column, item)

    # ---------------------------------------------------------------- события
    def _confirm_clear(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("Очистить таблицу?")
        box.setText("Удалить все рекорды?")
        box.setInformativeText("Это действие нельзя отменить.")
        delete_button = box.addButton("Удалить", QMessageBox.ButtonRole.DestructiveRole)
        cancel_button = box.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel_button)
        box.exec()
        if box.clickedButton() is delete_button:
            self.db.clear()
            self.refresh()
