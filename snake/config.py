"""Конфигурация приложения: размеры поля, сложности, режимы и пути."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# --- Идентификация приложения -------------------------------------------------
APP_TITLE = "Змейка"
APP_VERSION = "1.0.0"
ORG_NAME = "Coursework"
APP_ID = "SnakeGame"

# --- Пути ---------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "scores.db"
SOUNDS_DIR = BASE_DIR / "assets" / "sounds"

# --- Игровое поле -------------------------------------------------------------
GRID_COLS = 24
GRID_ROWS = 18
CELL_SIZE = 30

# --- Правила игры -------------------------------------------------------------
FOOD_SCORE = 10          # очков за одно съеденное яблоко
SPEEDUP_EVERY = 5        # каждые N яблок змейка ускоряется
SPEEDUP_STEP_MS = 4      # на сколько миллисекунд уменьшается шаг
MIN_TICK_MS = 50         # минимальный интервал шага (максимальная скорость)
START_LENGTH = 3         # начальная длина змейки
TOP_SCORES_LIMIT = 10    # сколько строк показывать в таблице рекордов


@dataclass(frozen=True)
class Difficulty:
    """Описание уровня сложности."""

    key: str
    title: str
    tick_ms: int
    obstacles: int
    description: str


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty(
        key="easy",
        title="Лёгкий",
        tick_ms=160,
        obstacles=0,
        description="Спокойный темп: 160 мс на шаг, без препятствий.",
    ),
    "normal": Difficulty(
        key="normal",
        title="Средний",
        tick_ms=110,
        obstacles=4,
        description="Умеренная скорость: 110 мс на шаг, 4 препятствия.",
    ),
    "hard": Difficulty(
        key="hard",
        title="Сложный",
        tick_ms=75,
        obstacles=8,
        description="Быстрая игра: 75 мс на шаг, 8 препятствий.",
    ),
}
DEFAULT_DIFFICULTY = "normal"


@dataclass(frozen=True)
class GameMode:
    """Описание режима границ поля."""

    key: str
    title: str
    description: str


MODES: dict[str, GameMode] = {
    "walls": GameMode(
        key="walls",
        title="Стены",
        description="Столкновение со стеной завершает игру.",
    ),
    "wrap": GameMode(
        key="wrap",
        title="Сквозные края",
        description="Змейка выходит с противоположной стороны поля.",
    ),
}
DEFAULT_MODE = "walls"
