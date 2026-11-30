from __future__ import annotations

from typing import override

from points import Point


class Rectangle:
    pt1: Point
    pt2: Point

    def __init__(self, pt1: Point, pt2: Point):
        self.pt1 = pt1
        self.pt2 = pt2

    @override
    def __str__(self) -> str:
        return f"[{self.pt1}, {self.pt2}]"

    @override
    def __repr__(self) -> str:
        return f"Rectangle({self.pt1}, {self.pt2})"

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Rectangle):
            return NotImplemented

        return self.bottomleft == other.bottomleft and self.topright == other.topright

    @override
    def __ne__(self, other: object) -> bool:
        if not isinstance(other, Rectangle):
            return NotImplemented

        return not self == other

    @classmethod
    def from_points(cls, points: list[Point] | tuple[Point, Point]) -> Rectangle:
        if not isinstance(points, (list, tuple)):
            raise TypeError("points must be a list or a tuple")
        if len(points) != 2:
            raise ValueError("exactly two points are required")
        a, b = points
        if not isinstance(a, Point) or not isinstance(b, Point):
            raise TypeError("both elements must be Point instances")

        bottom_left = Point(min(a.x, b.x), min(a.y, b.y))
        top_right = Point(max(a.x, b.x), max(a.y, b.y))
        return cls(bottom_left, top_right)

    @property
    def left(self) -> float:
        return min(self.pt1.x, self.pt2.x)

    @property
    def right(self) -> float:
        return max(self.pt1.x, self.pt2.x)

    @property
    def bottom(self) -> float:
        return min(self.pt1.y, self.pt2.y)

    @property
    def top(self) -> float:
        return max(self.pt1.y, self.pt2.y)

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.top - self.bottom

    @property
    def topleft(self) -> Point:
        return Point(self.left, self.top)

    @property
    def bottomleft(self) -> Point:
        return Point(self.left, self.bottom)

    @property
    def topright(self) -> Point:
        return Point(self.right, self.top)

    @property
    def bottomright(self) -> Point:
        return Point(self.right, self.bottom)

    @property
    def center(self) -> Point:
        return (self.pt1 + self.pt2) / 2

    def area(self) -> float:
        t = self.pt2 - self.pt1
        return abs(t.x * t.y)

    def circumference(self) -> float:
        t = self.pt2 - self.pt1
        return 2 * (abs(t.x) + abs(t.y))

    def move(self, vec: Point):
        self.pt1 += vec
        self.pt2 += vec
