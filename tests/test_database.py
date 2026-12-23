"""Тесты хранилища рекордов (SQLite)."""

from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from snake.database import ScoreDatabase


class ScoreDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "test_scores.db"
        self.db = ScoreDatabase(self.path)

    def tearDown(self) -> None:
        self.db.close()
        self._tmp.cleanup()

    def test_database_file_is_created(self) -> None:
        self.assertTrue(self.path.exists())

    def test_add_and_read_score(self) -> None:
        self.db.add_score("Никита", 50, "normal", "walls")
        entries = self.db.top_scores()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry.player, "Никита")
        self.assertEqual(entry.score, 50)
        self.assertEqual(entry.difficulty, "normal")
        self.assertEqual(entry.mode, "walls")

    def test_empty_name_becomes_default(self) -> None:
        self.db.add_score("   ", 10, "easy", "wrap")
        self.assertEqual(self.db.top_scores()[0].player, "Игрок")

    def test_top_scores_are_sorted(self) -> None:
        now = datetime(2026, 1, 1, 12, 0, 0)
        self.db.add_score("A", 10, "easy", "walls", created_at=now)
        self.db.add_score("B", 30, "easy", "walls", created_at=now + timedelta(minutes=1))
        self.db.add_score("C", 20, "easy", "walls", created_at=now + timedelta(minutes=2))
        scores = [entry.score for entry in self.db.top_scores()]
        self.assertEqual(scores, [30, 20, 10])

    def test_equal_scores_keep_earlier_first(self) -> None:
        now = datetime(2026, 1, 1, 12, 0, 0)
        self.db.add_score("Первый", 50, "normal", "walls", created_at=now)
        self.db.add_score("Второй", 50, "hard", "wrap", created_at=now + timedelta(minutes=5))
        names = [entry.player for entry in self.db.top_scores()]
        self.assertEqual(names, ["Первый", "Второй"])

    def test_limit(self) -> None:
        for index in range(15):
            self.db.add_score(f"Игрок{index}", index, "easy", "walls")
        entries = self.db.top_scores(limit=10)
        self.assertEqual(len(entries), 10)
        self.assertEqual(entries[0].score, 14)

    def test_best_score_and_games_count(self) -> None:
        self.assertEqual(self.db.best_score(), 0)
        self.assertEqual(self.db.games_count(), 0)
        self.db.add_score("A", 10, "easy", "walls")
        self.db.add_score("B", 70, "hard", "wrap")
        self.assertEqual(self.db.best_score(), 70)
        self.assertEqual(self.db.games_count(), 2)

    def test_clear(self) -> None:
        self.db.add_score("A", 10, "easy", "walls")
        self.db.clear()
        self.assertEqual(self.db.top_scores(), [])
        self.assertEqual(self.db.best_score(), 0)
        self.assertEqual(self.db.games_count(), 0)

    def test_created_at_display(self) -> None:
        self.db.add_score(
            "A",
            10,
            "easy",
            "walls",
            created_at=datetime(2026, 12, 20, 14, 5, 0),
        )
        entry = self.db.top_scores()[0]
        self.assertEqual(entry.created_at_display, "20.12.2026 14:05")

    def test_data_survives_reconnect(self) -> None:
        self.db.add_score("Никита", 90, "hard", "wrap")
        self.db.close()
        self.db = ScoreDatabase(self.path)
        self.assertEqual(self.db.best_score(), 90)
        self.assertEqual(self.db.top_scores()[0].player, "Никита")


if __name__ == "__main__":
    unittest.main()
