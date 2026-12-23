"""Небольшие переиспользуемые элементы интерфейса."""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPropertyAnimation,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from .styles import ACCENT, CARD, MUTED


def make_button(text: str, role: str = "secondary", parent: QWidget | None = None) -> QPushButton:
    """Создать кнопку с нужной ролью оформления."""
    button = QPushButton(text, parent)
    button.setProperty("role", role)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    return button


def make_label(
    text: str = "",
    role: str | None = None,
    parent: QWidget | None = None,
) -> QLabel:
    label = QLabel(text, parent)
    if role:
        label.setProperty("role", role)
    return label


def hline(parent: QWidget | None = None) -> QFrame:
    line = QFrame(parent)
    line.setProperty("role", "separator")
    line.setFixedHeight(1)
    return line


class SegmentedControl(QFrame):
    """Переключатель-«сегменты»: несколько взаимоисключающих вариантов."""

    value_changed = Signal(str)

    def __init__(
        self,
        options: list[tuple[str, str]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setProperty("role", "segmented")
        self._value = options[0][0] if options else ""
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        for key, title in options:
            button = QPushButton(title)
            button.setCheckable(True)
            button.setProperty("role", "segment")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda _=False, k=key: self._on_click(k))
            self._group.addButton(button)
            layout.addWidget(button, 1)
            self._buttons[key] = button

        if self._value in self._buttons:
            self._buttons[self._value].setChecked(True)

    def _on_click(self, key: str) -> None:
        if key != self._value:
            self._value = key
            self.value_changed.emit(key)

    def value(self) -> str:
        return self._value

    def set_value(self, key: str) -> None:
        """Установить значение без испускания сигнала."""
        if key in self._buttons:
            self._value = key
            self._buttons[key].setChecked(True)


class Switch(QAbstractButton):
    """Анимированный переключатель «включено/выключено»."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(54, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._offset = 0.0
        self._animation = QPropertyAnimation(self, b"offset", self)
        self._animation.setDuration(160)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, checked: bool) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._offset)
        self._animation.setEndValue(1.0 if checked else 0.0)
        self._animation.start()

    def get_offset(self) -> float:
        return self._offset

    def set_offset(self, value: float) -> None:
        self._offset = float(value)
        self.update()

    offset = Property(float, get_offset, set_offset)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        track = QColor(ACCENT) if self.isChecked() else QColor("#2B3B32")
        painter.setBrush(track)
        painter.drawRoundedRect(0, 2, 54, 26, 13, 13)

        knob_x = 4 + self._offset * 24
        painter.setBrush(QColor("#F4FFF7"))
        painter.drawEllipse(int(knob_x), 6, 18, 18)
        painter.end()

    def setChecked(self, checked: bool) -> None:
        super().setChecked(checked)
        self._offset = 1.0 if checked else 0.0
        self.update()


__all__ = [
    "ACCENT",
    "CARD",
    "MUTED",
    "SegmentedControl",
    "Switch",
    "hline",
    "make_button",
    "make_label",
]
