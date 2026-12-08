"""
Лабораторна робота № 14-15: Розробка Pet-проєкту (Team Project)
Тема (Варіант 12): Генератор випадкових рівнів для 2D-платформера
Модуль: level_generator.py — ядро процедурної генерації, валідації та експорту рівнів.
"""

from dataclasses import dataclass, field
import json
import random
from typing import Dict, List, Optional, Tuple


# Символи тайлів карти рівня
TILE_EMPTY = "."
TILE_GROUND = "#"
TILE_PLATFORM = "="
TILE_SPIKE = "^"
TILE_COIN = "o"
TILE_START = "S"
TILE_EXIT = "E"


@dataclass
class LevelConfig:
    """Конфігурація параметрів процедурної генерації рівня."""

    width: int = 60
    height: int = 16
    difficulty: str = "medium"
    seed: Optional[int] = None
    max_jump_height: int = 3
    max_jump_gap: int = 4

    def __post_init__(self) -> None:
        if self.width < 25 or self.height < 10:
            raise ValueError("Мінімальний розмір рівня: 25x10 тайлів.")
        if self.difficulty not in ("easy", "medium", "hard"):
            raise ValueError("Складність має бути 'easy', 'medium' або 'hard'.")


@dataclass
class PlatformerLevel:
    """Модель згенерованого 2D-рівня."""

    width: int
    height: int
    difficulty: str
    seed: int
    grid: List[List[str]] = field(default_factory=list)

    def to_ascii(self) -> str:
        """Повертає текстове (ASCII) представлення карти рівня."""
        return "\n".join("".join(row) for row in self.grid)

    def get_stats(self) -> Dict[str, int]:
        """Підраховує кількість об'єктів кожного типу на рівні."""
        flat = [cell for row in self.grid for cell in row]
        return {
            "width": self.width,
            "height": self.height,
            "ground_tiles": flat.count(TILE_GROUND),
            "platforms": flat.count(TILE_PLATFORM),
            "spikes": flat.count(TILE_SPIKE),
            "coins": flat.count(TILE_COIN),
            "has_start": flat.count(TILE_START),
            "has_exit": flat.count(TILE_EXIT),
        }

    def save_json(self, filepath: str) -> None:
        """Експортує рівень та його метадані у формат JSON."""
        payload = {
            "width": self.width,
            "height": self.height,
            "difficulty": self.difficulty,
            "seed": self.seed,
            "stats": self.get_stats(),
            "map": ["".join(row) for row in self.grid],
        }
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)


class LevelGenerator:
    """Процедурний генератор рівнів для 2D-платформера."""

    DIFFICULTY_PARAMS = {
        "easy": {"pit_prob": 0.12, "spike_prob": 0.08, "coin_prob": 0.35, "platform_prob": 0.45},
        "medium": {"pit_prob": 0.22, "spike_prob": 0.16, "coin_prob": 0.30, "platform_prob": 0.55},
        "hard": {"pit_prob": 0.32, "spike_prob": 0.25, "coin_prob": 0.25, "platform_prob": 0.65},
    }

    def __init__(self, config: Optional[LevelConfig] = None) -> None:
        self.config = config or LevelConfig()

    def generate(self) -> PlatformerLevel:
        """Генерує новий рівень з урахуванням фізичних обмежень стрибка гравця."""
        actual_seed = (
            self.config.seed
            if self.config.seed is not None
            else random.randint(1, 999_999)
        )
        rng = random.Random(actual_seed)
        params = self.DIFFICULTY_PARAMS[self.config.difficulty]

        w, h = self.config.width, self.config.height
        grid = [[TILE_EMPTY for _ in range(w)] for _ in range(h)]

        # 1. Генерація базового рельєфу (землі) з безпечними зонами старту та фінішу
        ground_y = h - 2
        pit_streak = 0
        max_pit = min(self.config.max_jump_gap - 1, 3)

        for x in range(w):
            # Перші 4 та останні 4 стовпці завжди мають суцільну підлогу
            if x < 4 or x >= w - 4:
                self._fill_ground_column(grid, x, ground_y)
                pit_streak = 0
                continue

            if pit_streak < max_pit and rng.random() < params["pit_prob"]:
                pit_streak += 1
            else:
                pit_streak = 0
                # Плавна зміна висоти рельєфу в межах висоти стрибка
                delta_y = rng.choice([-1, 0, 0, 1])
                ground_y = max(h - 5, min(h - 2, ground_y + delta_y))
                self._fill_ground_column(grid, x, ground_y)

                # Додавання шипів на безпечній відстані від країв урвища
                if (
                    x > 5
                    and grid[ground_y][x - 1] == TILE_GROUND
                    and grid[ground_y - 1][x - 1] != TILE_SPIKE
                    and rng.random() < params["spike_prob"]
                ):
                    grid[ground_y - 1][x] = TILE_SPIKE
                elif rng.random() < params["coin_prob"]:
                    grid[ground_y - 1][x] = TILE_COIN

        # 2. Генерація підвісних платформ у верхньому та середньому ярусах
        x = 5
        while x < w - 7:
            if rng.random() < params["platform_prob"]:
                plat_len = rng.randint(3, 5)
                local_floor = self._find_surface_y(grid, x)
                plat_y = max(3, local_floor - rng.randint(2, self.config.max_jump_height))

                for px in range(x, min(w - 5, x + plat_len)):
                    if grid[plat_y][px] == TILE_EMPTY:
                        grid[plat_y][px] = TILE_PLATFORM
                        if plat_y - 1 >= 1 and rng.random() < params["coin_prob"] + 0.15:
                            grid[plat_y - 1][px] = TILE_COIN
                x += plat_len + rng.randint(2, 4)
            else:
                x += 2

        # 3. Розміщення точки старту (S) та фінішу (E)
        start_y = self._find_surface_y(grid, 1) - 1
        exit_y = self._find_surface_y(grid, w - 2) - 1
        grid[start_y][1] = TILE_START
        grid[exit_y][w - 2] = TILE_EXIT

        return PlatformerLevel(
            width=w,
            height=h,
            difficulty=self.config.difficulty,
            seed=actual_seed,
            grid=grid,
        )

    @staticmethod
    def _fill_ground_column(grid: List[List[str]], x: int, top_y: int) -> None:
        """Заповнює стовпець тайлами землі від рівня top_y до нижньої межі карти."""
        for y in range(top_y, len(grid)):
            grid[y][x] = TILE_GROUND

    @staticmethod
    def _find_surface_y(grid: List[List[str]], x: int) -> int:
        """Знаходить координату Y верхнього твердого блоку у стовпці x."""
        for y in range(len(grid)):
            if grid[y][x] in (TILE_GROUND, TILE_PLATFORM):
                return y
        return len(grid) - 2


def is_level_passable(level: PlatformerLevel, max_gap: int = 4) -> bool:
    """
    Перевіряє базову прохідність рівня: наявність старту, фінішу та відсутність
    непереборних проваль (ширших за max_gap).
    """
    stats = level.get_stats()
    if stats["has_start"] != 1 or stats["has_exit"] != 1:
        return False

    consecutive_pits = 0
    for x in range(level.width):
        has_support = any(
            level.grid[y][x] in (TILE_GROUND, TILE_PLATFORM)
            for y in range(level.height)
        )
        if not has_support:
            consecutive_pits += 1
            if consecutive_pits >= max_gap:
                return False
        else:
            consecutive_pits = 0
    return True


if __name__ == "__main__":
    try:
        cfg = LevelConfig(width=50, height=14, difficulty="medium", seed=42)
        generator = LevelGenerator(cfg)
        lvl = generator.generate()
        print(f"Згенеровано рівень (Seed: {lvl.seed}, Складність: {lvl.difficulty}):\n")
        print(lvl.to_ascii())
        print("\nСтатистика:", lvl.get_stats())
        print("Прохідність:", is_level_passable(lvl))
    finally:
        input("\nНатисніть Enter для виходу...")