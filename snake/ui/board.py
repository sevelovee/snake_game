"""Виджет игрового поля: вся отрисовка выполняется вручную через QPainter."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from ..config import CELL_SIZE, GRID_COLS, GRID_ROWS
from ..models import SnakeGame
from .styles import (
    ACCENT,
    APPLE,
    APPLE_DARK,
    BOARD_BG,
    BOARD_CHECKER,
    MUTED,
    OBSTACLE,
    SNAKE_HEAD,
    SNAKE_TAIL,
    TEXT,
    app_font,
)


def _mix(first: QColor, second: QColor, t: float) -> QColor:
    """Линейно смешать два цвета (t от 0 до 1)."""
    t = max(0.0, min(1.0, t))
    return QColor(
        round(first.red() + (second.red() - first.red()) * t),
        round(first.green() + (second.green() - first.green()) * t),
        round(first.blue() + (second.blue() - first.blue()) * t),
    )


class BoardWidget(QWidget):
    """Поле игры: сетка, препятствия, яблоко, змейка и оверлеи паузы."""

    def __init__(
        self,
        cols: int = GRID_COLS,
        rows: int = GRID_ROWS,
        cell: int = CELL_SIZE,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.cols = cols
        self.rows = rows
        self.cell = cell
        self.setFixedSize(cols * cell, rows * cell)
        self.game: SnakeGame | None = None
        self._overlay_title = ""
        self._overlay_hint = ""

    # ------------------------------------------------------------- состояние
    def set_game(self, game: SnakeGame | None) -> None:
        self.game = game
        self.clear_overlay()
        self.update()

    def show_overlay(self, title: str, hint: str = "") -> None:
        self._overlay_title = title
        self._overlay_hint = hint
        self.update()

    def clear_overlay(self) -> None:
        self._overlay_title = ""
        self._overlay_hint = ""
        self.update()

    # ------------------------------------------------------------ отрисовка
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )

        rect = QRectF(self.rect())
        radius = 14.0
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(BOARD_BG))
        painter.drawRoundedRect(rect.adjusted(0, 0, -1, -1), radius, radius)

        if self.game is None:
            painter.end()
            return

        clip = QPainterPath()
        clip.addRoundedRect(rect, radius, radius)
        painter.setClipPath(clip)

        self._draw_cells(painter)
        self._draw_obstacles(painter)
        self._draw_food(painter)
        self._draw_snake(painter)

        if self._overlay_title:
            self._draw_overlay(painter)

        painter.end()

    # -------------------------------------------------------------- элементы
    def _draw_cells(self, painter: QPainter) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(BOARD_CHECKER))
        for y in range(self.rows):
            for x in range(self.cols):
                if (x + y) % 2 == 0:
                    painter.drawRect(x * self.cell, y * self.cell, self.cell, self.cell)

    def _draw_obstacles(self, painter: QPainter) -> None:
        assert self.game is not None
        cell = self.cell
        for x, y in self.game.obstacles:
            rect = QRectF(
                x * cell + cell * 0.13,
                y * cell + cell * 0.13,
                cell * 0.74,
                cell * 0.74,
            )
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0.0, QColor("#4B6054"))
            gradient.setColorAt(1.0, QColor(OBSTACLE).darker(120))
            painter.setBrush(gradient)
            painter.setPen(QPen(QColor("#5C7466"), 1))
            painter.drawRoundedRect(rect, cell * 0.18, cell * 0.18)

            painter.setPen(QPen(QColor(20, 30, 24, 150), 1.2))
            painter.drawLine(
                QPointF(rect.left() + rect.width() * 0.25, rect.top() + rect.height() * 0.30),
                QPointF(rect.left() + rect.width() * 0.45, rect.top() + rect.height() * 0.55),
            )
            painter.drawLine(
                QPointF(rect.left() + rect.width() * 0.45, rect.top() + rect.height() * 0.55),
                QPointF(rect.left() + rect.width() * 0.38, rect.top() + rect.height() * 0.78),
            )

    def _draw_food(self, painter: QPainter) -> None:
        assert self.game is not None
        if self.game.food is None:
            return
        cell = self.cell
        fx, fy = self.game.food
        center = QPointF(fx * cell + cell / 2, fy * cell + cell / 2)
        radius = cell * 0.32

        glow = QRadialGradient(center, cell * 0.64)
        glow.setColorAt(0.0, QColor(242, 84, 91, 75))
        glow.setColorAt(1.0, QColor(242, 84, 91, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(center, cell * 0.64, cell * 0.64)

        gradient = QRadialGradient(
            QPointF(center.x() - radius * 0.35, center.y() - radius * 0.35),
            radius * 1.7,
        )
        gradient.setColorAt(0.0, QColor("#FF8B90"))
        gradient.setColorAt(0.55, QColor(APPLE))
        gradient.setColorAt(1.0, QColor(APPLE_DARK))
        painter.setBrush(gradient)
        painter.drawEllipse(center, radius, radius)

        # Черешок и листик.
        painter.setPen(
            QPen(
                QColor("#7A5638"),
                max(1.4, cell * 0.055),
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
        )
        painter.drawLine(
            QPointF(center.x() + radius * 0.10, center.y() - radius * 0.92),
            QPointF(center.x() + radius * 0.22, center.y() - radius * 1.32),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ACCENT))
        painter.save()
        painter.translate(center.x() + radius * 0.52, center.y() - radius * 1.10)
        painter.rotate(-28)
        painter.drawEllipse(QRectF(-radius * 0.36, -radius * 0.15, radius * 0.72, radius * 0.30))
        painter.restore()

        # Блик.
        painter.setBrush(QColor(255, 255, 255, 120))
        painter.drawEllipse(
            QPointF(center.x() - radius * 0.34, center.y() - radius * 0.38),
            radius * 0.22,
            radius * 0.22,
        )

    def _draw_snake(self, painter: QPainter) -> None:
        assert self.game is not None
        cell = self.cell
        cells = list(self.game.snake)
        if not cells:
            return

        points = [
            QPointF(x * cell + cell / 2, y * cell + cell / 2) for x, y in cells
        ]
        count = len(points)
        head_color = QColor(SNAKE_HEAD)
        tail_color = QColor(SNAKE_TAIL)

        # Соединители между сегментами (кроме «разрывов» на сквозных краях).
        for index in range(count - 1):
            first, second = points[index], points[index + 1]
            if (
                abs(first.x() - second.x()) > cell * 1.5
                or abs(first.y() - second.y()) > cell * 1.5
            ):
                continue
            t = index / max(1, count - 1)
            color = _mix(head_color, tail_color, t)
            width = cell * (0.63 - 0.14 * t)
            painter.setPen(
                QPen(
                    color,
                    width,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            painter.drawLine(first, second)

        # Сегменты тела.
        painter.setPen(Qt.PenStyle.NoPen)
        for index, point in enumerate(points):
            t = index / max(1, count - 1)
            radius = cell * (0.34 - 0.08 * t)
            painter.setBrush(_mix(head_color, tail_color, t))
            painter.drawEllipse(point, radius, radius)

        # Голова.
        head = points[0]
        head_rect = QRectF(
            head.x() - cell * 0.42,
            head.y() - cell * 0.42,
            cell * 0.84,
            cell * 0.84,
        )
        head_gradient = QLinearGradient(head_rect.topLeft(), head_rect.bottomRight())
        head_gradient.setColorAt(0.0, QColor("#A6F9BC"))
        head_gradient.setColorAt(1.0, QColor(SNAKE_HEAD))
        painter.setBrush(head_gradient)
        painter.drawRoundedRect(head_rect, cell * 0.32, cell * 0.32)

        # Глаза смотрят по направлению движения.
        direction = self.game.direction
        dx, dy = direction.dx, direction.dy
        px, py = -dy, dx
        for sign in (-1, 1):
            eye = QPointF(
                head.x() + dx * cell * 0.14 + px * cell * 0.18 * sign,
                head.y() + dy * cell * 0.14 + py * cell * 0.18 * sign,
            )
            painter.setBrush(QColor("#F4FFF7"))
            painter.drawEllipse(eye, cell * 0.095, cell * 0.095)
            pupil = QPointF(eye.x() + dx * cell * 0.030, eye.y() + dy * cell * 0.030)
            painter.setBrush(QColor("#0A1510"))
            painter.drawEllipse(pupil, cell * 0.045, cell * 0.045)

    def _draw_overlay(self, painter: QPainter) -> None:
        rect = QRectF(self.rect())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(5, 10, 7, 200))
        painter.drawRoundedRect(rect.adjusted(0, 0, -1, -1), 14, 14)

        title_size = 76 if len(self._overlay_title) <= 2 else 44
        painter.setFont(app_font(title_size, QFont.Weight.Black))
        painter.setPen(QColor(TEXT))
        painter.drawText(
            QRectF(0, rect.height() / 2 - 88, rect.width(), 110),
            int(Qt.AlignmentFlag.AlignCenter),
            self._overlay_title,
        )

        if self._overlay_hint:
            painter.setFont(app_font(15, QFont.Weight.Medium))
            painter.setPen(QColor(MUTED))
            painter.drawText(
                QRectF(0, rect.height() / 2 + 22, rect.width(), 40),
                int(Qt.AlignmentFlag.AlignCenter),
                self._overlay_hint,
            )
