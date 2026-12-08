"""
Лабораторна робота № 14-15: Розробка Pet-проєкту (Team Project)
Модуль: game_viewer.py — графічний 2D-рушій та візуалізатор згенерованих рівнів на Pygame.

Керування:
  A / D або Стрілки Вліво/Вправо — рух персонажа
  Space / W / Стрілка Вгору     — стрибок
  R                             — згенерувати новий випадковий рівень
  1 / 2 / 3                     — змінити складність (Easy / Medium / Hard)
  S                             — зберегти поточний рівень у JSON-файл
"""

import os
import subprocess
import sys

try:
    import pygame
except ImportError:
    print("[!] Бібліотеку pygame не знайдено. Встановлюю автоматично...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pygame"])
    import pygame

from level_generator import (
    LevelConfig,
    LevelGenerator,
    TILE_COIN,
    TILE_EXIT,
    TILE_GROUND,
    TILE_PLATFORM,
    TILE_SPIKE,
    TILE_START,
)

TILE_SIZE = 32
FPS = 60
GRAVITY = 0.65
JUMP_STRENGTH = -12.5
PLAYER_SPEED = 4.5

# Кольорова палітра (RGB)
COLOR_BG = (24, 30, 44)
COLOR_GROUND = (76, 110, 88)
COLOR_GROUND_TOP = (106, 168, 79)
COLOR_PLATFORM = (140, 98, 57)
COLOR_SPIKE = (230, 57, 70)
COLOR_COIN = (255, 209, 102)
COLOR_EXIT = (56, 189, 248)
COLOR_PLAYER = (248, 250, 252)
COLOR_TEXT = (226, 232, 240)


class PlatformerApp:
    """Головний клас інтерактивного 2D-платформера."""

    def __init__(self) -> None:
        pygame.init()
        self.difficulty = "medium"
        self.level_width = 45
        self.level_height = 16
        self.screen_w = 1120
        self.screen_h = self.level_height * TILE_SIZE + 60
        self.screen = pygame.display.set_mode((self.screen_w, self.screen_h))
        pygame.display.set_caption("Procedural 2D Platformer Level Generator — Lab 14-15")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 18, bold=True)

        self.status_message = "R - новий рівень | 1/2/3 - складність | S - зберегти JSON"
        self.coins_collected = 0
        self.total_coins = 0
        self.generate_new_level()

    def generate_new_level(self) -> None:
        """Генерує новий рівень та скидає позицію гравця на старт."""
        config = LevelConfig(
            width=self.level_width,
            height=self.level_height,
            difficulty=self.difficulty,
        )
        self.level = LevelGenerator(config).generate()
        self.solid_rects = []
        self.spikes = []
        self.coins = []
        self.exit_rect = pygame.Rect(0, 0, TILE_SIZE, TILE_SIZE)
        start_pos = (TILE_SIZE, TILE_SIZE)

        for y, row in enumerate(self.level.grid):
            for x, tile in enumerate(row):
                rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if tile in (TILE_GROUND, TILE_PLATFORM):
                    self.solid_rects.append((rect, tile))
                elif tile == TILE_SPIKE:
                    spike_rect = pygame.Rect(
                        x * TILE_SIZE + 6, y * TILE_SIZE + 12, TILE_SIZE - 12, TILE_SIZE - 12
                    )
                    self.spikes.append(spike_rect)
                elif tile == TILE_COIN:
                    coin_rect = pygame.Rect(
                        x * TILE_SIZE + 8, y * TILE_SIZE + 8, TILE_SIZE - 16, TILE_SIZE - 16
                    )
                    self.coins.append(coin_rect)
                elif tile == TILE_START:
                    start_pos = (x * TILE_SIZE + 4, y * TILE_SIZE + 2)
                elif tile == TILE_EXIT:
                    self.exit_rect = rect

        self.player = pygame.Rect(start_pos[0], start_pos[1], TILE_SIZE - 8, TILE_SIZE - 4)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.on_ground = False
        self.coins_collected = 0
        self.total_coins = len(self.coins)

    def handle_input(self) -> bool:
        """Обробка клавіатури та подій вікна."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    self.generate_new_level()
                    self.status_message = f"Згенеровано новий рівень (Seed: {self.level.seed})"
                elif event.key == pygame.K_1:
                    self.difficulty = "easy"
                    self.generate_new_level()
                elif event.key == pygame.K_2:
                    self.difficulty = "medium"
                    self.generate_new_level()
                elif event.key == pygame.K_3:
                    self.difficulty = "hard"
                    self.generate_new_level()
                elif event.key == pygame.K_s:
                    base_dir = os.path.dirname(os.path.abspath(__file__))
                    filename = os.path.join(base_dir, f"level_{self.level.seed}.json")
                    self.level.save_json(filename)
                    self.status_message = f"Збережено у level_{self.level.seed}.json!"

        keys = pygame.key.get_pressed()
        self.vel_x = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vel_x = -PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vel_x = PLAYER_SPEED
        if (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]) and self.on_ground:
            self.vel_y = JUMP_STRENGTH
            self.on_ground = False

        return True

    def update_physics(self) -> None:
        """Оновлення фізики руху гравця, колізій та ігрових подій."""
        # Рух по осі X
        self.player.x += int(self.vel_x)
        self.player.x = max(0, min(self.level.width * TILE_SIZE - self.player.width, self.player.x))
        for rect, _ in self.solid_rects:
            if self.player.colliderect(rect):
                if self.vel_x > 0:
                    self.player.right = rect.left
                elif self.vel_x < 0:
                    self.player.left = rect.right

        # Гравітація та рух по осі Y
        self.vel_y = min(14.0, self.vel_y + GRAVITY)
        self.player.y += int(self.vel_y)
        self.on_ground = False

        for rect, _ in self.solid_rects:
            if self.player.colliderect(rect):
                if self.vel_y > 0:
                    self.player.bottom = rect.top
                    self.vel_y = 0
                    self.on_ground = True
                elif self.vel_y < 0:
                    self.player.top = rect.bottom
                    self.vel_y = 0

        # Збір монет
        for coin in self.coins[:]:
            if self.player.colliderect(coin):
                self.coins.remove(coin)
                self.coins_collected += 1

        # Падіння в прірву або зіткнення з шипами
        if self.player.top > self.level.height * TILE_SIZE or any(
            self.player.colliderect(s) for s in self.spikes
        ):
            self.status_message = "Гравець загинув! Натисніть R або спробуйте ще раз."
            self.generate_new_level()

        # Досягнення фінішу
        if self.player.colliderect(self.exit_rect):
            self.status_message = (
                f"Рівень пройдено! Монет: {self.coins_collected}/{self.total_coins}. "
                "Генеруємо наступний..."
            )
            self.generate_new_level()

    def draw(self) -> None:
        """Відмальовування рівня, камери та інтерфейсу користувача."""
        self.screen.fill(COLOR_BG)

        # Плавне зміщення камери за гравцем по горизонталі
        max_cam_x = max(0, self.level.width * TILE_SIZE - self.screen_w)
        cam_x = max(0, min(max_cam_x, self.player.centerx - self.screen_w // 2))

        for rect, tile in self.solid_rects:
            draw_rect = rect.move(-cam_x, 0)
            if tile == TILE_GROUND:
                pygame.draw.rect(self.screen, COLOR_GROUND, draw_rect)
                pygame.draw.rect(
                    self.screen, COLOR_GROUND_TOP, (draw_rect.x, draw_rect.y, TILE_SIZE, 6)
                )
            else:
                pygame.draw.rect(self.screen, COLOR_PLATFORM, draw_rect, border_radius=4)

        for spike in self.spikes:
            s = spike.move(-cam_x, 0)
            points = [(s.left, s.bottom), (s.centerx, s.top), (s.right, s.bottom)]
            pygame.draw.polygon(self.screen, COLOR_SPIKE, points)

        for coin in self.coins:
            c = coin.move(-cam_x, 0)
            pygame.draw.ellipse(self.screen, COLOR_COIN, c)

        # Портал виходу (фініш)
        pygame.draw.rect(self.screen, COLOR_EXIT, self.exit_rect.move(-cam_x, 0), border_radius=6)

        # Персонаж
        pygame.draw.rect(self.screen, COLOR_PLAYER, self.player.move(-cam_x, 0), border_radius=5)

        # Нижня панель статусу (HUD)
        hud_y = self.level.height * TILE_SIZE + 10
        info_text = (
            f"Складність: {self.difficulty.upper()} | Seed: {self.level.seed} | "
            f"Монети: {self.coins_collected}/{self.total_coins}"
        )
        hud_surf = self.font.render(info_text, True, COLOR_COIN)
        hint_surf = self.font.render(self.status_message, True, COLOR_TEXT)
        self.screen.blit(hud_surf, (16, hud_y))
        self.screen.blit(hint_surf, (16, hud_y + 24))

        pygame.display.flip()

    def run(self) -> None:
        """Головний ігровий цикл."""
        running = True
        while running:
            running = self.handle_input()
            self.update_physics()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()


if __name__ == "__main__":
    try:
        app = PlatformerApp()
        app.run()
    except Exception as err:
        print(f"\n[ПОМИЛКА ЗАПУСКУ]: {err}")
        input("\nНатисніть Enter для виходу...")