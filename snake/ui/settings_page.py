"""Экран настроек: имя игрока, сложность, режим поля и звук."""

from __future__ import annotations

import platform

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from ..config import APP_VERSION, DIFFICULTIES, MODES
from ..settings import SettingsStore
from ..sounds import SoundManager
from .styles import MUTED, app_font
from .widgets import SegmentedControl, Switch, hline, make_button, make_label


class SettingsPage(QWidget):
    """Настройки сохраняются автоматически при любом изменении."""

    back_requested = Signal()

    def __init__(
        self,
        settings: SettingsStore,
        sounds: SoundManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.sounds = sounds

        root = QVBoxLayout(self)
        root.setContentsMargins(48, 34, 48, 28)
        root.setSpacing(0)

        header = QHBoxLayout()
        back = make_button("←  Назад", "ghost")
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)
        header.addStretch(1)
        note = make_label("Настройки сохраняются автоматически", "small")
        note.setFont(app_font(12))
        header.addWidget(note)
        root.addLayout(header)
        root.addSpacing(18)

        title = QLabel("Настройки")
        title.setFont(app_font(42, QFont.Weight.Black))
        root.addWidget(title)
        subtitle = make_label("Сделайте игру удобной под себя", "muted")
        subtitle.setFont(app_font(15))
        root.addWidget(subtitle)
        root.addSpacing(22)

        card = QFrame()
        card.setProperty("role", "card")
        card.setMaximumWidth(880)
        box = QVBoxLayout(card)
        box.setContentsMargins(30, 24, 30, 24)
        box.setSpacing(18)

        # --- имя игрока ---------------------------------------------------
        name_row = QHBoxLayout()
        name_info = QVBoxLayout()
        name_info.setSpacing(3)
        name_title = QLabel("Имя игрока")
        name_title.setFont(app_font(16, QFont.Weight.DemiBold))
        name_hint = make_label("Отображается в таблице рекордов", "small")
        name_hint.setFont(app_font(12))
        name_info.addWidget(name_title)
        name_info.addWidget(name_hint)
        name_row.addLayout(name_info, 1)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Игрок")
        self.name_edit.setMaxLength(24)
        self.name_edit.setFixedWidth(280)
        self.name_edit.textEdited.connect(self._on_name_changed)
        name_row.addWidget(self.name_edit, alignment=Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(name_row)

        box.addWidget(hline())

        # --- сложность ----------------------------------------------------
        diff_row = QHBoxLayout()
        diff_info = QVBoxLayout()
        diff_info.setSpacing(3)
        diff_title = QLabel("Сложность")
        diff_title.setFont(app_font(16, QFont.Weight.DemiBold))
        diff_hint = make_label("Скорость змейки и количество препятствий", "small")
        diff_hint.setFont(app_font(12))
        diff_info.addWidget(diff_title)
        diff_info.addWidget(diff_hint)
        diff_row.addLayout(diff_info, 1)

        self.difficulty_control = SegmentedControl(
            [(key, item.title) for key, item in DIFFICULTIES.items()]
        )
        self.difficulty_control.setFixedWidth(430)
        self.difficulty_control.value_changed.connect(self._on_difficulty_changed)
        diff_row.addWidget(self.difficulty_control, alignment=Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(diff_row)

        self.difficulty_hint = make_label("", "small")
        self.difficulty_hint.setFont(app_font(12))
        self.difficulty_hint.setStyleSheet(f"color: {MUTED};")
        box.addWidget(self.difficulty_hint)

        box.addWidget(hline())

        # --- режим поля ---------------------------------------------------
        mode_row = QHBoxLayout()
        mode_info = QVBoxLayout()
        mode_info.setSpacing(3)
        mode_title = QLabel("Границы поля")
        mode_title.setFont(app_font(16, QFont.Weight.DemiBold))
        mode_hint = make_label("Что происходит на краю поля", "small")
        mode_hint.setFont(app_font(12))
        mode_info.addWidget(mode_title)
        mode_info.addWidget(mode_hint)
        mode_row.addLayout(mode_info, 1)

        self.mode_control = SegmentedControl(
            [(key, item.title) for key, item in MODES.items()]
        )
        self.mode_control.setFixedWidth(320)
        self.mode_control.value_changed.connect(self._on_mode_changed)
        mode_row.addWidget(self.mode_control, alignment=Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(mode_row)

        self.mode_hint = make_label("", "small")
        self.mode_hint.setFont(app_font(12))
        self.mode_hint.setStyleSheet(f"color: {MUTED};")
        box.addWidget(self.mode_hint)

        box.addWidget(hline())

        # --- звук ---------------------------------------------------------
        sound_row = QHBoxLayout()
        sound_info = QVBoxLayout()
        sound_info.setSpacing(3)
        sound_title = QLabel("Звуковые эффекты")
        sound_title.setFont(app_font(16, QFont.Weight.DemiBold))
        sound_hint = make_label("Поедание яблока, пауза и конец игры", "small")
        sound_hint.setFont(app_font(12))
        sound_info.addWidget(sound_title)
        sound_info.addWidget(sound_hint)
        sound_row.addLayout(sound_info, 1)

        self.sound_switch = Switch()
        self.sound_switch.clicked.connect(self._on_sound_clicked)
        sound_row.addWidget(self.sound_switch, alignment=Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(sound_row)

        box.addWidget(hline())
        version = make_label(
            f"Версия {APP_VERSION} · Python {platform.python_version()} · PySide6 · SQLite",
            "caption",
        )
        version.setFont(app_font(10))
        box.addWidget(version)

        root.addWidget(card, alignment=Qt.AlignmentFlag.AlignHCenter)
        root.addStretch(1)

        self.refresh()

    # ------------------------------------------------------------------ данные
    def refresh(self) -> None:
        self.name_edit.setText(self.settings.player_name)
        self.difficulty_control.set_value(self.settings.difficulty)
        self.mode_control.set_value(self.settings.mode)
        self.sound_switch.setChecked(self.settings.sound_enabled)
        self._update_hints()

    def _update_hints(self) -> None:
        self.difficulty_hint.setText(DIFFICULTIES[self.settings.difficulty].description)
        self.mode_hint.setText(MODES[self.settings.mode].description)

    # ---------------------------------------------------------------- события
    def _on_name_changed(self, text: str) -> None:
        self.settings.player_name = text

    def _on_difficulty_changed(self, key: str) -> None:
        self.settings.difficulty = key
        self._update_hints()
        self.sounds.play("click")

    def _on_mode_changed(self, key: str) -> None:
        self.settings.mode = key
        self._update_hints()
        self.sounds.play("click")

    def _on_sound_clicked(self, checked: bool) -> None:
        self.settings.sound_enabled = checked
        self.sounds.set_enabled(checked)
        if checked:
            self.sounds.play("click")
