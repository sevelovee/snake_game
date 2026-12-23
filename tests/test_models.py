"""Тесты игровой логики (без графического интерфейса)."""

from __future__ import annotations

import random
import unittest
from collections import deque

from snake.config import DIFFICULTIES, MIN_TICK_MS, SPEEDUP_STEP_MS
from snake.models import Direction, GameStatus, SnakeGame, StepEvent


def make_game(
    mode: str = "walls",
    difficulty: str = "easy",
    seed: int = 42,
) -> SnakeGame:
    return SnakeGame(
        difficulty=DIFFICULTIES[difficulty],
        mode=mode,
        rng=random.Random(seed),
    )


def fill_except(game: SnakeGame, free: set[tuple[int, int]]) -> None:
    """Заполнить всё поле телом змейки, оставив свободными только ``free``."""
    busy = free | game.obstacles
    game.snake = deque(
        (x, y)
        for y in range(game.rows)
        for x in range(game.cols)
        if (x, y) not in busy
    )


class InitialStateTests(unittest.TestCase):
    def test_initial_state(self) -> None:
        game = make_game()
        self.assertEqual(len(game.snake), 3)
        self.assertEqual(game.score, 0)
        self.assertEqual(game.eaten, 0)
        self.assertIs(game.status, GameStatus.RUNNING)
        self.assertIs(game.direction, Direction.RIGHT)
        self.assertNotIn(game.food, game.snake)
        self.assertNotIn(game.food, game.obstacles)

    def test_easy_has_no_obstacles(self) -> None:
        game = make_game(difficulty="easy")
        self.assertEqual(game.obstacles, set())

    def test_obstacle_count_and_placement(self) -> None:
        game = make_game(difficulty="hard")
        self.assertEqual(len(game.obstacles), DIFFICULTIES["hard"].obstacles)
        center = (game.cols // 2, game.rows // 2)
        for x, y in game.obstacles:
            self.assertNotIn((x, y), game.snake)
            distance = max(abs(x - center[0]), abs(y - center[1]))
            self.assertGreaterEqual(distance, 5)

    def test_obstacles_are_not_adjacent(self) -> None:
        game = make_game(difficulty="hard", seed=7)
        cells = list(game.obstacles)
        for index, (x, y) in enumerate(cells):
            for other_x, other_y in cells[index + 1 :]:
                self.assertGreater(
                    max(abs(x - other_x), abs(y - other_y)),
                    1,
                    "Препятствия не должны стоять вплотную друг к другу",
                )


class FoodSpawnTests(unittest.TestCase):
    """Яблоко не должно попадать в статические клетки-тупики."""

    def test_food_avoids_corner_trap(self) -> None:
        # Угол (0, 0) и препятствие (1, 0): единственный выход из угла —
        # клетка (0, 1), которая после входа будет занята шеей змейки.
        game = make_game()
        game.obstacles = {(1, 0)}
        fill_except(game, {(0, 0), (4, 4)})
        for _ in range(20):
            game._spawn_food()
            self.assertEqual(game.food, (4, 4))

    def test_food_avoids_edge_pocket(self) -> None:
        # «Карман» у левой стены: препятствия сверху и снизу, один выход.
        game = make_game()
        game.obstacles = {(0, 3), (0, 5)}
        fill_except(game, {(0, 4), (4, 4)})
        for _ in range(20):
            game._spawn_food()
            self.assertEqual(game.food, (4, 4))

    def test_food_falls_back_to_dead_end_when_no_safe_cells(self) -> None:
        # Если безопасных клеток не осталось, яблоко всё равно появляется.
        game = make_game()
        game.obstacles = {(0, 3), (0, 5)}
        fill_except(game, {(0, 4)})
        game._spawn_food()
        self.assertEqual(game.food, (0, 4))
        self.assertIs(game.status, GameStatus.RUNNING)


class MovementTests(unittest.TestCase):
    def test_step_moves_head(self) -> None:
        game = make_game()
        head_x, head_y = game.head
        game.food = (0, 0)
        result = game.step()
        self.assertIs(result.event, StepEvent.MOVED)
        self.assertEqual(game.head, (head_x + 1, head_y))
        self.assertEqual(len(game.snake), 3)

    def test_reverse_direction_is_ignored(self) -> None:
        game = make_game()
        self.assertFalse(game.set_direction(Direction.LEFT))
        head_x, head_y = game.head
        game.food = (0, 0)
        game.step()
        self.assertEqual(game.head, (head_x + 1, head_y))

    def test_direction_change(self) -> None:
        game = make_game()
        self.assertTrue(game.set_direction(Direction.UP))
        head_x, head_y = game.head
        game.food = (0, 0)
        game.step()
        self.assertEqual(game.head, (head_x, head_y - 1))

    def test_eating_grows_snake_and_adds_score(self) -> None:
        game = make_game()
        head_x, head_y = game.head
        game.food = (head_x + 1, head_y)
        result = game.step()
        self.assertIs(result.event, StepEvent.ATE)
        self.assertEqual(result.gained, 10)
        self.assertEqual(game.score, 10)
        self.assertEqual(game.eaten, 1)
        self.assertEqual(len(game.snake), 4)
        self.assertNotIn(game.food, game.snake)
        self.assertNotIn(game.food, game.obstacles)

    def test_speed_increases_every_five_apples(self) -> None:
        game = make_game(difficulty="normal")
        base = game.tick_ms
        game.eaten = 5
        self.assertEqual(game.tick_ms, base - SPEEDUP_STEP_MS)
        self.assertEqual(game.speed_level, 2)
        game.eaten = 500
        self.assertEqual(game.tick_ms, MIN_TICK_MS)

    def test_tail_cell_is_free_when_not_growing(self) -> None:
        game = make_game()
        game.obstacles.clear()
        game.snake = deque([(5, 5), (4, 5), (4, 6), (5, 6)])
        game.direction = Direction.DOWN
        game._pending = Direction.DOWN
        game.food = (0, 0)
        result = game.step()
        self.assertIs(result.event, StepEvent.MOVED)
        self.assertEqual(game.head, (5, 6))
        self.assertIs(game.status, GameStatus.RUNNING)


class CollisionTests(unittest.TestCase):
    def test_wall_collision_ends_game(self) -> None:
        game = make_game(mode="walls")
        game.obstacles.clear()
        game.snake = deque([(game.cols - 1, 5), (game.cols - 2, 5), (game.cols - 3, 5)])
        game.direction = Direction.RIGHT
        game._pending = Direction.RIGHT
        game.food = (0, 0)
        result = game.step()
        self.assertIs(result.event, StepEvent.DIED)
        self.assertIs(game.status, GameStatus.GAME_OVER)

    def test_wrap_mode_moves_to_opposite_edge(self) -> None:
        game = make_game(mode="wrap")
        game.obstacles.clear()
        game.snake = deque([(game.cols - 1, 5), (game.cols - 2, 5), (game.cols - 3, 5)])
        game.direction = Direction.RIGHT
        game._pending = Direction.RIGHT
        game.food = (0, 0)
        result = game.step()
        self.assertIs(result.event, StepEvent.MOVED)
        self.assertEqual(game.head, (0, 5))
        self.assertIs(game.status, GameStatus.RUNNING)

    def test_self_collision_ends_game(self) -> None:
        game = make_game()
        game.obstacles.clear()
        game.snake = deque([(5, 5), (4, 5), (4, 6), (5, 6), (6, 6), (6, 5)])
        game.direction = Direction.DOWN
        game._pending = Direction.DOWN
        game.food = (0, 0)
        result = game.step()
        self.assertIs(result.event, StepEvent.DIED)
        self.assertIs(game.status, GameStatus.GAME_OVER)

    def test_obstacle_collision_ends_game(self) -> None:
        game = make_game()
        head_x, head_y = game.head
        game.food = (0, 0)
        game.obstacles.add((head_x + 1, head_y))
        result = game.step()
        self.assertIs(result.event, StepEvent.DIED)
        self.assertIs(game.status, GameStatus.GAME_OVER)

    def test_no_steps_after_game_over(self) -> None:
        game = make_game()
        game.status = GameStatus.GAME_OVER
        result = game.step()
        self.assertIs(result.event, StepEvent.NONE)


class WinConditionTests(unittest.TestCase):
    def test_no_free_cells_means_victory(self) -> None:
        game = make_game()
        game.obstacles.clear()
        game.snake = deque(
            (x, y) for y in range(game.rows) for x in range(game.cols)
        )
        game.food = None
        game._spawn_food()
        self.assertIs(game.status, GameStatus.WON)
        self.assertIsNone(game.food)


if __name__ == "__main__":
    unittest.main()
