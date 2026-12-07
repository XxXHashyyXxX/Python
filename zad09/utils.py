def gravity_ms(level):
    return max(50, int(1000 * (0.8 - (level - 1) * 0.007) ** (level - 1)))


def empty_board(cols, rows):
    return [[None] * cols for _ in range(rows)]
