"""
Модульні тести (unittest) для перевірки генератора рівнів 2D-платформера.
"""

import json
import os
import tempfile
import unittest
from level_generator import (
    LevelConfig,
    LevelGenerator,
    is_level_passable,
)


class TestLevelGenerator(unittest.TestCase):
    """Тести процедурної генерації, детермінованості та прохідності рівнів."""

    def test_invalid_config_raises_value_error(self):
        """Перевірка валідації розмірів карти та рівня складності."""
        with self.assertRaises(ValueError):
            LevelConfig(width=10, height=8)
        with self.assertRaises(ValueError):
            LevelConfig(width=40, height=15, difficulty="nightmare")

    def test_deterministic_generation_with_seed(self):
        """Перевірка відтворюваності рівня при однаковому значенні seed."""
        cfg = LevelConfig(width=40, height=14, difficulty="medium", seed=12345)
        lvl1 = LevelGenerator(cfg).generate()
        lvl2 = LevelGenerator(cfg).generate()
        self.assertEqual(lvl1.to_ascii(), lvl2.to_ascii())

    def test_level_dimensions_and_markers(self):
        """Перевірка розмірів сітки та наявності єдиного старту і фінішу."""
        cfg = LevelConfig(width=50, height=15, difficulty="hard", seed=777)
        lvl = LevelGenerator(cfg).generate()
        self.assertEqual(len(lvl.grid), 15)
        self.assertEqual(len(lvl.grid[0]), 50)

        stats = lvl.get_stats()
        self.assertEqual(stats["has_start"], 1)
        self.assertEqual(stats["has_exit"], 1)

    def test_generated_levels_are_passable(self):
        """Перевірка прохідності 30 випадкових рівнів на різних складностях."""
        for difficulty in ("easy", "medium", "hard"):
            for seed in range(1, 11):
                cfg = LevelConfig(width=55, height=16, difficulty=difficulty, seed=seed)
                lvl = LevelGenerator(cfg).generate()
                self.assertTrue(
                    is_level_passable(lvl, max_gap=cfg.max_jump_gap),
                    f"Рівень непрохідний (difficulty={difficulty}, seed={seed})",
                )

    def test_export_to_json(self):
        """Перевірка збереження згенерованого рівня у JSON-файл."""
        cfg = LevelConfig(width=35, height=12, difficulty="easy", seed=99)
        lvl = LevelGenerator(cfg).generate()

        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
            tmp_path = tmp.name

        try:
            lvl.save_json(tmp_path)
            with open(tmp_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["seed"], 99)
            self.assertEqual(data["width"], 35)
            self.assertEqual(len(data["map"]), 12)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2, exit=False)
    finally:
        input("\nНатисніть Enter для виходу...")