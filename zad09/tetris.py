#!/usr/bin/env python
import sys

import pygame

from drawing import draw
from game import Game
from settings import WIDTH, HEIGHT, FPS, DAS, ARR, SOFT_DROP


def quit_game():
    pygame.quit()
    sys.exit()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Tetris")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 30)

    game = Game()
    held_dir = 0
    das_timer = 0
    arr_timer = 0
    soft_timer = 0

    while True:
        dt = clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            if event.type != pygame.KEYDOWN:
                continue

            key = event.key
            if key == pygame.K_q:
                quit_game()

            if game.game_over:
                if key == pygame.K_r:
                    game.reset()
                continue

            if key in (pygame.K_p, pygame.K_ESCAPE):
                game.paused = not game.paused
                continue
            if game.paused:
                continue

            if key == pygame.K_LEFT:
                game.move(-1)
                held_dir, das_timer, arr_timer = -1, 0, 0
            elif key == pygame.K_RIGHT:
                game.move(1)
                held_dir, das_timer, arr_timer = 1, 0, 0
            elif key == pygame.K_DOWN:
                game.soft_drop()
                soft_timer = 0
            elif key in (pygame.K_UP, pygame.K_x):
                game.rotate(1)
            elif key == pygame.K_z:
                game.rotate(-1)
            elif key == pygame.K_SPACE:
                game.hard_drop()
            elif key in (pygame.K_c, pygame.K_LSHIFT, pygame.K_RSHIFT):
                game.hold_piece()

        if not game.game_over and not game.paused:
            keys = pygame.key.get_pressed()

            if held_dir == -1 and not keys[pygame.K_LEFT]:
                held_dir = 1 if keys[pygame.K_RIGHT] else 0
                das_timer = arr_timer = 0
            elif held_dir == 1 and not keys[pygame.K_RIGHT]:
                held_dir = -1 if keys[pygame.K_LEFT] else 0
                das_timer = arr_timer = 0

            if held_dir:
                das_timer += dt
                if das_timer >= DAS:
                    arr_timer += dt
                    while arr_timer >= ARR:
                        arr_timer -= ARR
                        if not game.move(held_dir):
                            break

            if keys[pygame.K_DOWN]:
                soft_timer += dt
                while soft_timer >= SOFT_DROP:
                    soft_timer -= SOFT_DROP
                    game.soft_drop()

        game.update(dt)
        draw(screen, font, game)


if __name__ == "__main__":
    main()
