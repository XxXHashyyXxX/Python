import pytest

from points import Point
from rect import Rectangle


@pytest.fixture
def rect() -> Rectangle:
    # bottom-left (1, 2), top-right (5, 8)
    return Rectangle(Point(1, 2), Point(5, 8))


# --- basics ---


def test_str(rect: Rectangle):
    assert str(rect) == "[(1, 2), (5, 8)]"


def test_repr(rect: Rectangle):
    assert repr(rect) == "Rectangle((1, 2), (5, 8))"


def test_eq(rect: Rectangle):
    assert rect == Rectangle(Point(1, 2), Point(5, 8))
    assert rect == Rectangle(Point(5, 8), Point(1, 2))
    # the other diagonal describes the same rectangle
    assert rect == Rectangle(Point(1, 8), Point(5, 2))
    assert not rect == Rectangle(Point(0, 0), Point(5, 8))


def test_ne(rect: Rectangle):
    assert rect != Rectangle(Point(0, 0), Point(5, 8))
    assert not rect != Rectangle(Point(5, 8), Point(1, 2))


def test_eq_other_type(rect: Rectangle):
    assert rect != "not a rectangle"
    assert not rect == 42


def test_area(rect: Rectangle):
    assert rect.area() == 24


def test_circumference(rect: Rectangle):
    assert rect.circumference() == 20


def test_move(rect: Rectangle):
    rect.move(Point(-1, 3))
    assert rect == Rectangle(Point(0, 5), Point(4, 11))


# --- from_points ---


@pytest.mark.parametrize(
    "p1, p2",
    [
        (Point(1, 2), Point(5, 8)),  # already bottom-left, top-right
        (Point(5, 8), Point(1, 2)),  # top-right, bottom-left
        (Point(1, 8), Point(5, 2)),  # top-left, bottom-right
        (Point(5, 2), Point(1, 8)),  # bottom-right, top-left
    ],
)
def test_from_points_any_order(p1: Point, p2: Point):
    r = Rectangle.from_points((p1, p2))
    assert r.pt1 == Point(1, 2)
    assert r.pt2 == Point(5, 8)


def test_from_points_list():
    r = Rectangle.from_points([Point(3, 3), Point(-1, -1)])
    assert r.pt1 == Point(-1, -1)
    assert r.pt2 == Point(3, 3)


def test_from_points_returns_rectangle():
    assert isinstance(Rectangle.from_points((Point(0, 0), Point(1, 1))), Rectangle)


@pytest.mark.parametrize(
    "points",
    [
        (),
        (Point(0, 0),),
        (Point(0, 0), Point(1, 1), Point(2, 2)),
    ],
)
def test_from_points_wrong_count(points):
    with pytest.raises(ValueError):
        Rectangle.from_points(points)


def test_from_points_wrong_container():
    with pytest.raises(TypeError):
        Rectangle.from_points({Point(0, 0), Point(1, 1)})


def test_from_points_not_points():
    with pytest.raises(TypeError):
        Rectangle.from_points(((0, 0), (1, 1)))


# --- coordinate properties ---


def test_coordinates(rect: Rectangle):
    assert rect.left == 1
    assert rect.right == 5
    assert rect.bottom == 2
    assert rect.top == 8
    assert rect.width == 4
    assert rect.height == 6


def test_coordinates_unordered_corners():
    r = Rectangle(Point(5, 2), Point(1, 8))
    assert (r.left, r.bottom, r.right, r.top) == (1, 2, 5, 8)
    assert (r.width, r.height) == (4, 6)


def test_corners(rect: Rectangle):
    assert rect.topleft == Point(1, 8)
    assert rect.bottomleft == Point(1, 2)
    assert rect.topright == Point(5, 8)
    assert rect.bottomright == Point(5, 2)


def test_center(rect: Rectangle):
    assert rect.center == Point(3, 5)


def test_properties_follow_move(rect: Rectangle):
    rect.move(Point(10, 10))
    assert rect.left == 11
    assert rect.topright == Point(15, 18)
    assert rect.center == Point(13, 15)


@pytest.mark.parametrize(
    "name",
    [
        "top", "left", "bottom", "right", "width", "height",
        "topleft", "bottomleft", "topright", "bottomright", "center",
    ],
)
def test_properties_read_only(rect: Rectangle, name: str):
    with pytest.raises(AttributeError):
        setattr(rect, name, 0)


def test_corner_copy_does_not_change_rectangle(rect: Rectangle):
    corner = rect.topleft
    corner.x = 100
    assert rect.topleft == Point(1, 8)
