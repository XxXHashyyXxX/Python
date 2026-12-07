from settings import HIDDEN_ROWS
from shapes import SHAPES


class Piece:
    def __init__(self, kind):
        self.kind = kind
        self.rot = 0
        self.x = 3
        self.y = HIDDEN_ROWS - 1

    def cells(self, rot=None, x=None, y=None):
        if rot is None:
            rot = self.rot
        if x is None:
            x = self.x
        if y is None:
            y = self.y
        return [(x + cx, y + cy) for cx, cy in SHAPES[self.kind][rot]]
