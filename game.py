import random
from pathlib import Path

import pygame


pygame.init()

CELL = 24
COLS, ROWS = 30, 20
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL

BG = (12, 18, 28)
GRID = (24, 34, 48)
GREEN = (98, 200, 120)
GREEN_DARK = (54, 150, 78)
RED = (240, 90, 90)
WHITE = (245, 248, 252)
GOLD = (255, 196, 92)
OVERLAY = (8, 12, 20)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 25, bold=True)
large_font = pygame.font.SysFont("Arial", 48, bold=True)
small_font = pygame.font.SysFont("Arial", 20)

score_file = Path(__file__).with_name(".snake_highscore")


def load_high_score():
    try:
        return max(0, int(score_file.read_text(encoding="utf-8").strip()))
    except (OSError, ValueError):
        return 0


def save_high_score(value):
    try:
        score_file.write_text(str(value), encoding="utf-8")
    except OSError:
        pass


def random_food(snake):
    available = [
        (x, y)
        for y in range(ROWS)
        for x in range(COLS)
        if (x, y) not in snake
    ]
    return random.choice(available) if available else None


def reset_game():
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2),
             (COLS // 2 - 2, ROWS // 2)]
    return {
        "snake": snake,
        "direction": (1, 0),
        "pending_direction": (1, 0),
        "food": random_food(snake),
        "score": 0,
        "state": "ready",
    }


def draw_board(game):
    screen.fill(BG)
    for x in range(COLS):
        pygame.draw.line(screen, GRID, (x * CELL, 0), (x * CELL, HEIGHT), 1)
    for y in range(ROWS):
        pygame.draw.line(screen, GRID, (0, y * CELL), (WIDTH, y * CELL), 1)

    for index, (x, y) in enumerate(game["snake"]):
        rect = pygame.Rect(x * CELL + 2, y * CELL + 2, CELL - 4, CELL - 4)
        color = GREEN if index else (130, 225, 150)
        pygame.draw.rect(screen, color, rect, border_radius=7)

        if index == 0:
            dx, dy = game["direction"]
            eye_x = x * CELL + (CELL // 2) + dx * 6
            eye_y = y * CELL + (CELL // 2) + dy * 6
            for offset in (-4, 4):
                eye = (eye_x + (offset if dy else 0),
                       eye_y + (offset if dx else 0))
                pygame.draw.circle(screen, WHITE, eye, 2)

    if game["food"]:
        fx, fy = game["food"]
        center = (fx * CELL + CELL // 2, fy * CELL + CELL // 2)
        pygame.draw.circle(screen, RED, center, CELL // 2 - 3)
        pygame.draw.circle(screen, (255, 180, 150), (center[0] - 4, center[1] - 4), 3)

    score_surface = font.render(f"Score: {game['score']}", True, WHITE)
    screen.blit(score_surface, (12, 8))
    best_surface = font.render(f"Best: {high_score}", True, GOLD)
    screen.blit(best_surface, (WIDTH - best_surface.get_width() - 12, 8))


def draw_overlay(title, subtitle):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((*OVERLAY, 210))
    screen.blit(overlay, (0, 0))

    title_surface = large_font.render(title, True, WHITE)
    subtitle_surface = small_font.render(subtitle, True, (205, 212, 224))
    title_rect = title_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 25))
    subtitle_rect = subtitle_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 35))
    screen.blit(title_surface, title_rect)
    screen.blit(subtitle_surface, subtitle_rect)


game = reset_game()
high_score = load_high_score()
running = True

while running:
    speed = min(18, 9 + game["score"] // 3)
    clock.tick(speed)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                if game["state"] == "playing":
                    game["state"] = "paused"
                elif game["state"] == "paused":
                    game["state"] = "playing"
            elif event.key in (pygame.K_r, pygame.K_RETURN):
                if game["state"] in ("ready", "gameover"):
                    game = reset_game()
                    game["state"] = "playing"
            elif game["state"] == "ready" and event.key in (
                pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d,
            ):
                game["state"] = "playing"

            current = game["direction"]
            controls = {
                pygame.K_UP: (0, -1),
                pygame.K_w: (0, -1),
                pygame.K_DOWN: (0, 1),
                pygame.K_s: (0, 1),
                pygame.K_LEFT: (-1, 0),
                pygame.K_a: (-1, 0),
                pygame.K_RIGHT: (1, 0),
                pygame.K_d: (1, 0),
            }
            if event.key in controls:
                new_direction = controls[event.key]
                if (new_direction[0] != -current[0]
                        or new_direction[1] != -current[1]):
                    game["pending_direction"] = new_direction

    if game["state"] == "playing":
        game["direction"] = game["pending_direction"]
        dx, dy = game["direction"]
        head_x, head_y = game["snake"][0]
        head = (head_x + dx, head_y + dy)

        wall_hit = not (0 <= head[0] < COLS and 0 <= head[1] < ROWS)
        eating = head == game["food"]
        body = game["snake"] if eating else game["snake"][:-1]

        if wall_hit or head in body:
            game["state"] = "gameover"
            if game["score"] > high_score:
                high_score = game["score"]
                save_high_score(high_score)
        else:
            game["snake"].insert(0, head)
            if eating:
                game["score"] += 1
                if game["score"] > high_score:
                    high_score = game["score"]
                    save_high_score(high_score)
                game["food"] = random_food(game["snake"])
                if game["food"] is None:
                    game["state"] = "gameover"
            else:
                game["snake"].pop()

    draw_board(game)
    if game["state"] == "ready":
        draw_overlay("SNAKE", "Press Enter or an arrow key to start")
    elif game["state"] == "paused":
        draw_overlay("PAUSED", "Press P or Esc to continue")
    elif game["state"] == "gameover":
        draw_overlay("GAME OVER", "Press R or Enter to restart")

    pygame.display.flip()

pygame.quit()