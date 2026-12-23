"""Игровая логика «Змейки». Модуль не зависит от графической библиотеки.

Основной класс — :class:`SnakeGame`. Он хранит состояние партии (тело змейки,
яблоко, препятствия, счёт) и продвигает игру на один шаг методом
:meth:`SnakeGame.step`. Благодаря независимости от Qt логику можно
тестировать отдельно от интерфейса.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto

from .config import (
    DEFAULT_DIFFICULTY,
    DEFAULT_MODE,
    DIFFICULTIES,
    FOOD_SCORE,
    GRID_COLS,
    GRID_ROWS,
    MIN_TICK_MS,
    SPEEDUP_EVERY,
    SPEEDUP_STEP_MS,
    START_LENGTH,
    Difficulty,
)

Point = tuple[int, int]


class Direction(Enum):
    """Направление движения змейки и смещение головы на один шаг."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def dx(self) -> int:
        return self.value[0]

    @property
    def dy(self) -> int:
        return self.value[1]

    def is_opposite(self, other: Direction) -> bool:
        """True, если направления противоположны (разворот на 180°)."""
        return self.dx == -other.dx and self.dy == -other.dy


class GameStatus(Enum):
    """Состояние партии."""

    RUNNING = auto()
    GAME_OVER = auto()
    WON = auto()


class StepEvent(Enum):
    """Событие, произошедшее за один шаг игры (используется интерфейсом)."""

    NONE = auto()
    MOVED = auto()
    ATE = auto()
    DIED = auto()
    WON = auto()


@dataclass(frozen=True)
class StepResult:
    """Результат шага: событие и очки, полученные за шаг."""

    event: StepEvent
    gained: int = 0


class SnakeGame:
    """Состояние и правила одной партии «Змейки».

    Координаты клеток — пары ``(x, y)``, где ``x`` растёт вправо, ``y`` — вниз.
    Тело змейки хранится в ``deque``: первый элемент — голова.
    """

    def __init__(
        self,
        cols: int = GRID_COLS,
        rows: int = GRID_ROWS,
        difficulty: Difficulty | None = None,
        mode: str = DEFAULT_MODE,
        rng: random.Random | None = None,
    ) -> None:
        if cols < 8 or rows < 8:
            raise ValueError("Размер поля должен быть не меньше 8×8 клеток")
        if mode not in ("walls", "wrap"):
            raise ValueError(f"Неизвестный режим поля: {mode!r}")

        self.cols = cols
        self.rows = rows
        self.difficulty: Difficulty = difficulty or DIFFICULTIES[DEFAULT_DIFFICULTY]
        self.mode = mode
        self._rng = rng or random.Random()

        self.snake: deque[Point] = deque()
        self.food: Point | None = None
        self.obstacles: set[Point] = set()
        self.direction: Direction = Direction.RIGHT
        self._pending: Direction = Direction.RIGHT
        self.score: int = 0
        self.eaten: int = 0
        self.status: GameStatus = GameStatus.RUNNING

        self.reset()

    # ------------------------------------------------------------------ сброс
    def reset(self) -> None:
        """Начать новую партию: расставить змейку, препятствия и яблоко."""
        cx, cy = self.cols // 2, self.rows // 2
        self.snake = deque(
            (cx - i, cy) for i in range(START_LENGTH)
        )
        self.direction = Direction.RIGHT
        self._pending = Direction.RIGHT
        self.score = 0
        self.eaten = 0
        self.status = GameStatus.RUNNING
        self.obstacles = set()
        self.food = None

        self._spawn_obstacles(self.difficulty.obstacles)
        self._spawn_food()

    # -------------------------------------------------------------- свойства
    @property
    def head(self) -> Point:
        return self.snake[0]

    @property
    def tick_ms(self) -> int:
        """Текущий интервал шага с учётом ускорения от съеденных яблок."""
        steps = self.eaten // SPEEDUP_EVERY
        return max(MIN_TICK_MS, self.difficulty.tick_ms - steps * SPEEDUP_STEP_MS)

    @property
    def speed_level(self) -> int:
        """Уровень скорости: 1 — начальный, растёт каждые 5 яблок."""
        return 1 + self.eaten // SPEEDUP_EVERY

    @property
    def is_over(self) -> bool:
        return self.status is not GameStatus.RUNNING

    # ------------------------------------------------------------- управление
    def set_direction(self, direction: Direction) -> bool:
        """Задать новое направление.

        Разворот на 180° запрещён: новое направление сравнивается с текущим
        (уже применённым) направлением движения. Возвращает True, если
        направление принято.
        """
        if direction.is_opposite(self.direction):
            return False
        self._pending = direction
        return True

    def step(self) -> StepResult:
        """Продвинуть игру на один шаг и вернуть событие шага."""
        if self.status is not GameStatus.RUNNING:
            return StepResult(StepEvent.NONE)

        self.direction = self._pending
        hx, hy = self.snake[0]
        nx = hx + self.direction.dx
        ny = hy + self.direction.dy

        # 1. Границы поля.
        if not (0 <= nx < self.cols and 0 <= ny < self.rows):
            if self.mode == "walls":
                self.status = GameStatus.GAME_OVER
                return StepResult(StepEvent.DIED)
            nx %= self.cols
            ny %= self.rows

        new_head = (nx, ny)
        growing = new_head == self.food

        # 2. Столкновение с телом. Если змейка не растёт, хвост за этот шаг
        #    освобождает свою клетку, поэтому она не считается занятой.
        occupied = set(self.snake)
        if not growing:
            occupied.discard(self.snake[-1])
        if new_head in occupied or new_head in self.obstacles:
            self.status = GameStatus.GAME_OVER
            return StepResult(StepEvent.DIED)

        # 3. Движение.
        self.snake.appendleft(new_head)
        if not growing:
            self.snake.pop()
            return StepResult(StepEvent.MOVED)

        # 4. Змейка съела яблоко.
        self.score += FOOD_SCORE
        self.eaten += 1
        self._spawn_food()
        if self.status is GameStatus.WON:
            return StepResult(StepEvent.WON, gained=FOOD_SCORE)
        return StepResult(StepEvent.ATE, gained=FOOD_SCORE)

    # ------------------------------------------------------------ генерация
    def _free_cells(self) -> list[Point]:
        """Клетки, свободные от змейки и препятствий."""
        busy = set(self.snake) | self.obstacles
        return [
            (x, y)
            for y in range(self.rows)
            for x in range(self.cols)
            if (x, y) not in busy
        ]

    def _open_neighbours(self, cell: Point) -> int:
        """Сколько соседних по стороне клеток не занято стенами и препятствиями.

        Тело змейки не учитывается: оно движется, а проверяется статическая
        геометрия поля. Клетки за границей поля считаются закрытыми.
        """
        x, y = cell
        count = 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (
                0 <= nx < self.cols
                and 0 <= ny < self.rows
                and (nx, ny) not in self.obstacles
            ):
                count += 1
        return count

    def _spawn_food(self) -> None:
        """Поместить яблоко в случайную свободную клетку без тупиков.

        Клетка-тупик — это клетка, у которой меньше двух свободных соседей
        по стороне (например, угол поля с препятствием рядом или «карман»
        у края). Войдя в неё, змейка не смогла бы выйти: единственный
        свободный сосед занят её шеей. Такие клетки исключаются, чтобы
        яблоко не создавало безвыходную ситуацию. Если безопасных клеток
        не осталось (редкий случай в конце партии), выбирается любая
        свободная клетка.
        """
        free = self._free_cells()
        if not free:
            self.food = None
            self.status = GameStatus.WON
            return
        safe = [cell for cell in free if self._open_neighbours(cell) >= 2]
        self.food = self._rng.choice(safe or free)

    def _spawn_obstacles(self, count: int) -> None:
        """Расставить препятствия вдали от стартовой позиции змейки.

        Препятствия не ставятся рядом со стартом (радиус 5 клеток), вплотную
        друг к другу и на тело змейки — так поле остаётся проходимым.
        """
        if count <= 0:
            return
        cx, cy = self.cols // 2, self.rows // 2
        occupied = set(self.snake)
        candidates: list[Point] = []
        for y in range(self.rows):
            for x in range(self.cols):
                if max(abs(x - cx), abs(y - cy)) < 5:
                    continue  # зона старта должна оставаться свободной
                if (x, y) in occupied:
                    continue
                candidates.append((x, y))

        self._rng.shuffle(candidates)
        for cell in candidates:
            if len(self.obstacles) >= count:
                break
            x, y = cell
            neighbours = {
                (x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            }
            if neighbours & self.obstacles:
                continue
            self.obstacles.add(cell)
