import pygame

from colors import BLACK, WHITE, GRAY
from settings import COLS, ROWS, HIDDEN_ROWS, CELL, HEIGHT
from shapes import SHAPES, PIECE_COLORS

GRID_COLOR = (30, 30, 30)


def draw_block(screen, color, x, y):
    pygame.draw.rect(screen, color, (x, y, CELL, CELL))
    pygame.draw.rect(screen, BLACK, (x, y, CELL, CELL), 1)


def draw_preview(screen, kind, x, y):
    if kind is None:
        return
    cells = SHAPES[kind][0]
    min_x = min(cx for cx, _ in cells)
    min_y = min(cy for _, cy in cells)
    for cx, cy in cells:
        draw_block(screen, PIECE_COLORS[kind], x + (cx - min_x) * CELL, y + (cy - min_y) * CELL)


def draw_board(screen, board):
    for y in range(ROWS):
        for x in range(COLS):
            kind = board[y + HIDDEN_ROWS][x]
            if kind:
                draw_block(screen, PIECE_COLORS[kind], x * CELL, y * CELL)
            else:
                pygame.draw.rect(screen, GRID_COLOR, (x * CELL, y * CELL, CELL, CELL), 1)


def draw_piece(screen, game):
    color = PIECE_COLORS[game.piece.kind]

    for x, y in game.piece.cells(y=game.ghost_y()):
        if y >= HIDDEN_ROWS:
            pygame.draw.rect(screen, color, (x * CELL, (y - HIDDEN_ROWS) * CELL, CELL, CELL), 1)

    for x, y in game.piece.cells():
        if y >= HIDDEN_ROWS:
            draw_block(screen, color, x * CELL, (y - HIDDEN_ROWS) * CELL)


def draw_sidebar(screen, font, game):
    pygame.draw.line(screen, GRAY, (COLS * CELL, 0), (COLS * CELL, HEIGHT), 2)
    sx = COLS * CELL + 20

    screen.blit(font.render("Next:", True, WHITE), (sx, 20))
    draw_preview(screen, game.bag.peek()[0], sx, 50)

    screen.blit(font.render("Hold:", True, WHITE), (sx, 140))
    draw_preview(screen, game.hold, sx, 170)

    screen.blit(font.render(f"Score: {game.score}", True, WHITE), (sx, 270))
    screen.blit(font.render(f"Lines: {game.lines}", True, WHITE), (sx, 300))
    screen.blit(font.render(f"Level: {game.level}", True, WHITE), (sx, 330))


def draw_message(screen, font, title, hint):
    cx = COLS * CELL // 2
    text = font.render(title, True, WHITE)
    screen.blit(text, (cx - text.get_width() // 2, HEIGHT // 2 - 20))
    text = font.render(hint, True, GRAY)
    screen.blit(text, (cx - text.get_width() // 2, HEIGHT // 2 + 10))


def draw(screen, font, game):
    screen.fill(BLACK)
    draw_board(screen, game.board)
    if not game.game_over:
        draw_piece(screen, game)
    draw_sidebar(screen, font, game)

    if game.paused:
        draw_message(screen, font, "PAUSED", "P - resume")
    elif game.game_over:
        draw_message(screen, font, "GAME OVER", "R - restart")

    pygame.display.flip()
