"""Иконка приложения, нарисованная программно (без внешних файлов)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

from .styles import ACCENT


def _render_icon(size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    margin = size * 0.05
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#101A15"))
    painter.drawRoundedRect(
        QRectF(margin, margin, size - 2 * margin, size - 2 * margin),
        size * 0.24,
        size * 0.24,
    )

    # Тело змейки в форме буквы S.
    path = QPainterPath()
    path.moveTo(size * 0.30, size * 0.32)
    path.cubicTo(size * 0.64, size * 0.28, size * 0.36, size * 0.56, size * 0.58, size * 0.62)
    path.cubicTo(size * 0.72, size * 0.66, size * 0.70, size * 0.76, size * 0.62, size * 0.80)

    pen = QPen(QColor(ACCENT), size * 0.105)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)

    # Голова и глаз.
    head = QPointF(size * 0.62, size * 0.80)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(ACCENT))
    painter.drawEllipse(head, size * 0.085, size * 0.085)
    painter.setBrush(QColor("#07130C"))
    painter.drawEllipse(
        head + QPointF(size * 0.028, -size * 0.018),
        size * 0.016,
        size * 0.016,
    )

    # Яблоко.
    painter.setBrush(QColor("#F2545B"))
    painter.drawEllipse(QPointF(size * 0.755, size * 0.245), size * 0.055, size * 0.055)
    painter.setBrush(QColor(ACCENT))
    painter.drawEllipse(QPointF(size * 0.80, size * 0.185), size * 0.022, size * 0.011)

    painter.end()
    return pixmap


def make_app_icon() -> QIcon:
    icon = QIcon()
    for size in (32, 64, 128, 256, 512):
        icon.addPixmap(_render_icon(size))
    return icon
