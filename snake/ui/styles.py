"""Тёмная тема приложения: цвета, шрифты и таблица стилей Qt (QSS)."""

from __future__ import annotations

from string import Template

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

# ------------------------------------------------------------------- палитра
BG = "#0B110E"
BG_2 = "#101A15"
CARD = "#141F19"
CARD_2 = "#101915"
BORDER = "#24342B"
BORDER_LIGHT = "#2E4236"
TEXT = "#EAF3ED"
MUTED = "#8EA396"
ACCENT = "#5EE08A"
ACCENT_HOVER = "#7BF0A2"
ACCENT_PRESSED = "#46C973"
DARK_TEXT = "#07130C"
DANGER = "#F08080"
GOLD = "#F2C94C"
SILVER = "#C7D3CC"
BRONZE = "#D08B5B"
BOARD_BG = "#0F1813"
BOARD_CHECKER = "#111C16"
GRID = "#18251E"
SNAKE_HEAD = "#8CF5A8"
SNAKE_TAIL = "#2E9E5B"
APPLE = "#F2545B"
APPLE_DARK = "#C9333D"
OBSTACLE = "#3C4E44"

_FONT_FAMILY = "Helvetica Neue"


def pick_font_family() -> str:
    """Выбрать первый доступный шрифт из списка предпочтений."""
    available = set(QFontDatabase.families())
    for family in ("Inter", "SF Pro Display", "Segoe UI", "Helvetica Neue", "Arial"):
        if family in available:
            return family
    return QApplication.font().family()


def app_font(
    size: int,
    weight: QFont.Weight = QFont.Weight.Normal,
    letter_spacing: float | None = None,
) -> QFont:
    """Шрифт приложения заданного размера (в пикселях)."""
    font = QFont(_FONT_FAMILY)
    font.setPixelSize(size)
    font.setWeight(weight)
    if letter_spacing is not None:
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, letter_spacing)
    return font


_QSS = Template(
    """
    QWidget {
        color: $TEXT;
    }
    QMainWindow, QWidget#root {
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 $BG, stop: 0.55 $BG_2, stop: 1 #0D1511
        );
    }
    QLabel {
        background: transparent;
    }
    QLabel[role="muted"] {
        color: $MUTED;
    }
    QLabel[role="small"] {
        color: $MUTED;
        font-size: 13px;
    }
    QLabel[role="caption"] {
        color: $MUTED;
        font-size: 11px;
        font-weight: 700;
    }
    QLabel[role="accent"] {
        color: $ACCENT;
    }
    QLabel[role="gold"] {
        color: $GOLD;
    }
    QLabel[role="kbd"] {
        background: #18241E;
        border: 1px solid $BORDER;
        border-radius: 7px;
        padding: 2px 8px;
        color: $TEXT;
        font-size: 12px;
        font-weight: 600;
    }
    QLabel[role="pill"] {
        background: #16221C;
        color: $MUTED;
        border: 1px solid $BORDER;
        border-radius: 10px;
        padding: 5px 11px;
        font-size: 12px;
        font-weight: 600;
    }
    QLabel[role="record"] {
        background: rgba(242, 201, 76, 26);
        color: $GOLD;
        border: 1px solid rgba(242, 201, 76, 90);
        border-radius: 10px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: 800;
    }
    QFrame[role="card"] {
        background: $CARD;
        border: 1px solid $BORDER;
        border-radius: 20px;
    }
    QFrame[role="boardFrame"] {
        background: #0D1510;
        border: 1px solid $BORDER;
        border-radius: 20px;
    }
    QFrame[role="stat"] {
        background: $CARD_2;
        border: 1px solid $BORDER;
        border-radius: 14px;
    }
    QFrame[role="tip"] {
        background: rgba(94, 224, 138, 10);
        border: 1px solid rgba(94, 224, 138, 42);
        border-radius: 16px;
    }
    QFrame[role="separator"] {
        background: $BORDER;
        border: none;
    }
    QPushButton {
        background: #18241E;
        color: $TEXT;
        border: 1px solid $BORDER_LIGHT;
        border-radius: 12px;
        padding: 12px 22px;
        font-weight: 600;
    }
    QPushButton:hover {
        background: #1F2E26;
        border-color: #3A5144;
    }
    QPushButton:pressed {
        background: #142019;
    }
    QPushButton:disabled {
        color: #5C6E63;
        background: #131C17;
        border-color: #1E2B24;
    }
    QPushButton[role="primary"] {
        background: $ACCENT;
        color: $DARK_TEXT;
        border: none;
        font-weight: 800;
    }
    QPushButton[role="primary"]:hover {
        background: $ACCENT_HOVER;
    }
    QPushButton[role="primary"]:pressed {
        background: $ACCENT_PRESSED;
    }
    QPushButton[role="secondary"] {
        background: #18241E;
        color: $TEXT;
        border: 1px solid $BORDER_LIGHT;
    }
    QPushButton[role="secondary"]:hover {
        background: #1F2E26;
        border-color: #3A5144;
    }
    QPushButton[role="ghost"] {
        background: transparent;
        color: $MUTED;
        border: none;
        padding: 8px 14px;
    }
    QPushButton[role="ghost"]:hover {
        color: $TEXT;
        background: #16211C;
    }
    QPushButton[role="link"] {
        background: transparent;
        color: $ACCENT;
        border: none;
        padding: 6px 0;
        font-weight: 700;
    }
    QPushButton[role="link"]:hover {
        color: $ACCENT_HOVER;
    }
    QPushButton[role="dangerGhost"] {
        background: transparent;
        color: $DANGER;
        border: 1px solid rgba(240, 128, 128, 70);
        padding: 8px 16px;
    }
    QPushButton[role="dangerGhost"]:hover {
        background: rgba(240, 128, 128, 22);
        border-color: rgba(240, 128, 128, 120);
    }
    QFrame[role="segmented"] {
        background: $CARD_2;
        border: 1px solid $BORDER;
        border-radius: 14px;
    }
    QPushButton[role="segment"] {
        background: transparent;
        border: none;
        border-radius: 10px;
        padding: 9px 14px;
        color: $MUTED;
        font-weight: 600;
        font-size: 14px;
    }
    QPushButton[role="segment"]:hover {
        color: $TEXT;
    }
    QPushButton[role="segment"]:checked {
        background: #213429;
        color: $ACCENT;
    }
    QLineEdit {
        background: $CARD_2;
        border: 1px solid $BORDER;
        border-radius: 12px;
        padding: 12px 14px;
        color: $TEXT;
        selection-background-color: $ACCENT;
        selection-color: $DARK_TEXT;
    }
    QLineEdit:focus {
        border: 1px solid #3E7A55;
    }
    QTableWidget {
        background: transparent;
        border: none;
        color: $TEXT;
        selection-background-color: transparent;
    }
    QTableWidget::item {
        padding-left: 10px;
        padding-right: 10px;
        border: none;
    }
    QTableWidget::item:selected {
        background: transparent;
    }
    QHeaderView::section {
        background: transparent;
        color: $MUTED;
        border: none;
        border-bottom: 1px solid $BORDER;
        padding: 10px;
        font-size: 11px;
        font-weight: 700;
    }
    QTableCornerButton::section {
        background: transparent;
        border: none;
    }
    QScrollBar:vertical {
        background: transparent;
        width: 8px;
        margin: 4px;
    }
    QScrollBar::handle:vertical {
        background: #2C4034;
        border-radius: 4px;
        min-height: 30px;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0;
    }
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
        background: transparent;
    }
    QToolTip {
        background: #18241E;
        color: $TEXT;
        border: 1px solid $BORDER_LIGHT;
        padding: 6px;
    }
    QDialog {
        background: $BG_2;
    }
    QMessageBox {
        background: $BG_2;
    }
    QMessageBox QLabel {
        color: $TEXT;
    }
    """
)


def build_qss() -> str:
    colors = {
        "BG": BG,
        "BG_2": BG_2,
        "CARD": CARD,
        "CARD_2": CARD_2,
        "BORDER": BORDER,
        "BORDER_LIGHT": BORDER_LIGHT,
        "TEXT": TEXT,
        "MUTED": MUTED,
        "ACCENT": ACCENT,
        "ACCENT_HOVER": ACCENT_HOVER,
        "ACCENT_PRESSED": ACCENT_PRESSED,
        "DARK_TEXT": DARK_TEXT,
        "DANGER": DANGER,
        "GOLD": GOLD,
    }
    return _QSS.substitute(colors)


def apply_theme(app: QApplication) -> None:
    """Применить Fusion-стиль, шрифт, палитру и QSS ко всему приложению."""
    global _FONT_FAMILY
    app.setStyle("Fusion")
    _FONT_FAMILY = pick_font_family()

    font = app_font(15)
    app.setFont(font)

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG_2))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Base, QColor(CARD_2))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(CARD))
    palette.setColor(QPalette.ColorRole.Text, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Button, QColor(CARD))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(DARK_TEXT))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(CARD))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(MUTED))
    app.setPalette(palette)

    app.setStyleSheet(build_qss())
