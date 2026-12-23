"""Работа с таблицей рекордов (SQLite).

Класс :class:`ScoreDatabase` инкапсулирует подключение к базе данных и
SQL-запросы. Интерфейс не знает о SQL — он пользуется методами класса.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Self

from .config import DB_PATH, TOP_SCORES_LIMIT


@dataclass(frozen=True)
class ScoreEntry:
    """Одна запись таблицы рекордов."""

    id: int
    player: str
    score: int
    difficulty: str
    mode: str
    created_at: str

    @property
    def created_at_display(self) -> str:
        """Дата в формате ДД.ММ.ГГГГ ЧЧ:ММ (для отображения)."""
        try:
            return datetime.fromisoformat(self.created_at).strftime("%d.%m.%Y %H:%M")
        except ValueError:
            return self.created_at


class ScoreDatabase:
    """Хранилище рекордов на основе встроенной базы данных SQLite."""

    def __init__(self, path: Path | str = DB_PATH) -> None:
        self.path = Path(path)
        if self.path != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
        self._create_schema()

    # ------------------------------------------------------------------ схема
    def _create_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scores (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    player     TEXT    NOT NULL,
                    score      INTEGER NOT NULL CHECK (score >= 0),
                    difficulty TEXT    NOT NULL,
                    mode       TEXT    NOT NULL,
                    created_at TEXT    NOT NULL
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scores_score ON scores (score DESC)"
            )

    # ------------------------------------------------------------- операции
    def add_score(
        self,
        player: str,
        score: int,
        difficulty: str,
        mode: str,
        created_at: datetime | None = None,
    ) -> int:
        """Добавить результат и вернуть его идентификатор."""
        name = (player or "").strip() or "Игрок"
        moment = (created_at or datetime.now()).isoformat(timespec="seconds")
        with self._conn:
            cursor = self._conn.execute(
                """
                INSERT INTO scores (player, score, difficulty, mode, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name[:24], int(score), difficulty, mode, moment),
            )
        return int(cursor.lastrowid)

    def top_scores(self, limit: int = TOP_SCORES_LIMIT) -> list[ScoreEntry]:
        """Лучшие результаты: по убыванию очков, ранние — выше при равенстве."""
        rows = self._conn.execute(
            """
            SELECT id, player, score, difficulty, mode, created_at
            FROM scores
            ORDER BY score DESC, created_at ASC, id ASC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [ScoreEntry(**dict(row)) for row in rows]

    def best_score(self) -> int:
        """Максимальный результат (0, если рекордов ещё нет)."""
        row = self._conn.execute("SELECT MAX(score) AS best FROM scores").fetchone()
        return int(row["best"] or 0)

    def games_count(self) -> int:
        """Количество сохранённых результатов."""
        row = self._conn.execute("SELECT COUNT(*) AS total FROM scores").fetchone()
        return int(row["total"])

    def clear(self) -> None:
        """Удалить все записи (используется кнопкой «Очистить»)."""
        with self._conn:
            self._conn.execute("DELETE FROM scores")

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
