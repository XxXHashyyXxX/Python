from bag import Bag
from piece import Piece
from settings import COLS, ROWS, HIDDEN_ROWS, LINE_SCORES, LOCK_DELAY, MAX_LOCK_RESETS
from shapes import get_kicks
from utils import gravity_ms, empty_board


class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.board = empty_board(COLS, ROWS + HIDDEN_ROWS)
        self.bag = Bag()
        self.hold = None
        self.hold_used = False
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.spawn()

    def fits(self, cells):
        for x, y in cells:
            if x < 0 or x >= COLS or y >= ROWS + HIDDEN_ROWS:
                return False
            if y >= 0 and self.board[y][x] is not None:
                return False
        return True

    def on_ground(self):
        return not self.fits(self.piece.cells(y=self.piece.y + 1))

    def ghost_y(self):
        y = self.piece.y
        while self.fits(self.piece.cells(y=y + 1)):
            y += 1
        return y

    def spawn(self, kind=None):
        if kind is None:
            kind = self.bag.next()
        self.piece = Piece(kind)
        self.fall_timer = 0
        self.lock_timer = 0
        self.lock_resets = 0

        if not self.fits(self.piece.cells()):
            self.game_over = True
            return
        if not self.on_ground():
            self.piece.y += 1

    def lock(self):
        cells = self.piece.cells()
        for x, y in cells:
            if y >= 0:
                self.board[y][x] = self.piece.kind

        if all(y < HIDDEN_ROWS for _, y in cells):
            self.game_over = True
            return

        self.clear_lines()
        self.hold_used = False
        self.spawn()

    def clear_lines(self):
        full = [y for y, row in enumerate(self.board) if all(row)]
        if not full:
            return
        for y in full:
            del self.board[y]
            self.board.insert(0, [None] * COLS)

        self.score += LINE_SCORES[len(full)] * self.level
        self.lines += len(full)
        self.level = self.lines // 10 + 1

    def hold_piece(self):
        if self.hold_used:
            return
        current = self.piece.kind
        if self.hold is None:
            self.hold = current
            self.spawn()
        else:
            swapped = self.hold
            self.hold = current
            self.spawn(swapped)
        self.hold_used = True

    def reset_lock(self):
        if self.on_ground() and self.lock_resets < MAX_LOCK_RESETS:
            self.lock_timer = 0
            self.lock_resets += 1

    def move(self, dx):
        if not self.fits(self.piece.cells(x=self.piece.x + dx)):
            return False
        self.piece.x += dx
        self.reset_lock()
        return True

    def rotate(self, direction):
        p = self.piece
        if p.kind == "O":
            return
        new_rot = (p.rot + direction) % 4
        for dx, dy in get_kicks(p.kind, p.rot, new_rot):
            if self.fits(p.cells(rot=new_rot, x=p.x + dx, y=p.y + dy)):
                p.rot = new_rot
                p.x += dx
                p.y += dy
                self.reset_lock()
                return

    def soft_drop(self):
        if self.on_ground():
            return False
        self.piece.y += 1
        self.score += 1
        self.fall_timer = 0
        return True

    def hard_drop(self):
        target = self.ghost_y()
        self.score += 2 * (target - self.piece.y)
        self.piece.y = target
        self.lock()

    def update(self, dt):
        if self.game_over or self.paused:
            return

        if self.on_ground():
            self.lock_timer += dt
            if self.lock_timer >= LOCK_DELAY:
                self.lock()
            return

        self.lock_timer = 0
        self.fall_timer += dt
        interval = gravity_ms(self.level)
        while self.fall_timer >= interval:
            self.fall_timer -= interval
            if self.on_ground():
                break
            self.piece.y += 1
