import random

from shapes import SHAPES


class Bag:
    def __init__(self):
        self.queue = []

    def refill(self, n):
        while len(self.queue) < n:
            pieces = list(SHAPES)
            random.shuffle(pieces)
            self.queue += pieces

    def next(self):
        self.refill(7)
        return self.queue.pop(0)

    def peek(self, n=1):
        self.refill(n)
        return self.queue[:n]
