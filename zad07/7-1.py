import math
import unittest


class Frac:
    def __init__(self, num: int = 0, den: int = 1) -> None:
        if not isinstance(num, int) or not isinstance(den, int):
            raise TypeError("numerator and denominator must be integers")
        if den == 0:
            raise ValueError("denominator cannot be zero")
        if den < 0:
            num, den = -num, -den
        divisor = math.gcd(num, den)
        self.num = num // divisor
        self.den = den // divisor

    @staticmethod
    def _convert(other: "Frac | int | float") -> "Frac":
        if isinstance(other, Frac):
            return other
        if isinstance(other, int):
            return Frac(other)
        if isinstance(other, float):
            return Frac(*other.as_integer_ratio())
        raise TypeError(f"unsupported type: {type(other).__name__}")

    def __str__(self) -> str:
        if self.den == 1:
            return str(self.num)
        return f"{self.num}/{self.den}"

    def __repr__(self) -> str:
        return f"Frac({self.num}, {self.den})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, (Frac, int, float)):
            return NotImplemented
        other = Frac._convert(other)
        return self.num == other.num and self.den == other.den

    def __ne__(self, other: object) -> bool:
        result = self.__eq__(other)
        if result is NotImplemented:
            return result
        return not result

    def __lt__(self, other: "Frac | int | float") -> bool:
        other = Frac._convert(other)
        return self.num * other.den < other.num * self.den

    def __le__(self, other: "Frac | int | float") -> bool:
        other = Frac._convert(other)
        return self.num * other.den <= other.num * self.den

    def __gt__(self, other: "Frac | int | float") -> bool:
        other = Frac._convert(other)
        return self.num * other.den > other.num * self.den

    def __ge__(self, other: "Frac | int | float") -> bool:
        other = Frac._convert(other)
        return self.num * other.den >= other.num * self.den

    def __add__(self, other: "Frac | int | float") -> "Frac":
        other = Frac._convert(other)
        return Frac(self.num * other.den + other.num * self.den, self.den * other.den)

    __radd__ = __add__

    def __sub__(self, other: "Frac | int | float") -> "Frac":
        other = Frac._convert(other)
        return Frac(self.num * other.den - other.num * self.den, self.den * other.den)

    def __rsub__(self, other: "Frac | int | float") -> "Frac":
        return Frac._convert(other) - self

    def __mul__(self, other: "Frac | int | float") -> "Frac":
        other = Frac._convert(other)
        return Frac(self.num * other.num, self.den * other.den)

    __rmul__ = __mul__

    def __truediv__(self, other: "Frac | int | float") -> "Frac":
        other = Frac._convert(other)
        if other.num == 0:
            raise ZeroDivisionError("division by zero fraction")
        return Frac(self.num * other.den, self.den * other.num)

    def __rtruediv__(self, other: "Frac | int | float") -> "Frac":
        return Frac._convert(other) / self

    __div__ = __truediv__
    __rdiv__ = __rtruediv__

    def __pos__(self) -> "Frac":
        return self

    def __neg__(self) -> "Frac":
        return Frac(-self.num, self.den)

    def __invert__(self) -> "Frac":
        if self.num == 0:
            raise ZeroDivisionError("zero has no inverse")
        return Frac(self.den, self.num)

    def __float__(self) -> float:
        return self.num / self.den

    def __hash__(self) -> int:
        return hash(float(self))


class TestFrac(unittest.TestCase):
    def setUp(self) -> None:
        self.zero = Frac(0, 1)
        self.half = Frac(1, 2)
        self.third = Frac(1, 3)

    def test_init(self) -> None:
        self.assertEqual((Frac().num, Frac().den), (0, 1))
        self.assertEqual((Frac(5).num, Frac(5).den), (5, 1))
        self.assertRaises(ValueError, Frac, 1, 0)
        self.assertRaises(TypeError, Frac, 1.5, 2)
        self.assertRaises(TypeError, Frac, 1, "2")

    def test_simplify(self) -> None:
        f = Frac(6, 8)
        self.assertEqual((f.num, f.den), (3, 4))
        f = Frac(0, 5)
        self.assertEqual((f.num, f.den), (0, 1))
        f = Frac(-10, -4)
        self.assertEqual((f.num, f.den), (5, 2))

    def test_sign(self) -> None:
        f = Frac(1, -2)
        self.assertEqual((f.num, f.den), (-1, 2))
        f = Frac(-3, 6)
        self.assertEqual((f.num, f.den), (-1, 2))
        f = Frac(0, -7)
        self.assertEqual((f.num, f.den), (0, 1))

    def test_str(self) -> None:
        self.assertEqual(str(Frac(1, 2)), "1/2")
        self.assertEqual(str(Frac(-3, 1)), "-3")
        self.assertEqual(str(Frac(4, 2)), "2")
        self.assertEqual(str(Frac(2, -6)), "-1/3")

    def test_repr(self) -> None:
        self.assertEqual(repr(Frac(1, 2)), "Frac(1, 2)")
        self.assertEqual(repr(Frac(2, -4)), "Frac(-1, 2)")

    def test_eq(self) -> None:
        self.assertEqual(Frac(1, 2), Frac(2, 4))
        self.assertEqual(Frac(4, 2), 2)
        self.assertEqual(Frac(1, 4), 0.25)
        self.assertNotEqual(Frac(1, 2), Frac(1, 3))
        self.assertNotEqual(Frac(1, 2), "1/2")

    def test_cmp(self) -> None:
        self.assertTrue(self.third < self.half)
        self.assertTrue(self.third <= Frac(2, 6))
        self.assertTrue(self.half > self.third)
        self.assertTrue(self.half >= Frac(3, 6))
        self.assertTrue(Frac(-1, 2) < 0)
        self.assertTrue(Frac(3, 2) > 1)
        self.assertTrue(self.half < 0.75)

    def test_add(self) -> None:
        self.assertEqual(self.half + self.third, Frac(5, 6))
        self.assertEqual(self.half + 1, Frac(3, 2))
        self.assertEqual(1 + self.half, Frac(3, 2))
        self.assertEqual(self.half + 0.25, Frac(3, 4))
        self.assertEqual(0.25 + self.half, Frac(3, 4))
        self.assertEqual(self.half + Frac(-1, 2), self.zero)

    def test_sub(self) -> None:
        self.assertEqual(self.half - self.third, Frac(1, 6))
        self.assertEqual(self.half - 1, Frac(-1, 2))
        self.assertEqual(1 - self.half, Frac(1, 2))
        self.assertEqual(self.third - self.half, Frac(-1, 6))
        self.assertEqual(0.5 - self.third, Frac(1, 6))

    def test_mul(self) -> None:
        self.assertEqual(self.half * self.third, Frac(1, 6))
        self.assertEqual(self.half * 4, 2)
        self.assertEqual(4 * self.half, 2)
        self.assertEqual(self.half * 0.5, Frac(1, 4))
        self.assertEqual(Frac(-2, 3) * Frac(3, -4), self.half)

    def test_div(self) -> None:
        self.assertEqual(self.half / self.third, Frac(3, 2))
        self.assertEqual(self.half / 2, Frac(1, 4))
        self.assertEqual(2 / self.half, 4)
        self.assertEqual(self.half / 0.25, 2)
        self.assertRaises(ZeroDivisionError, lambda: self.half / 0)
        self.assertRaises(ZeroDivisionError, lambda: 1 / self.zero)

    def test_unary(self) -> None:
        self.assertEqual(+self.half, self.half)
        self.assertEqual(-self.half, Frac(-1, 2))
        self.assertEqual(-Frac(-1, 2), self.half)
        self.assertEqual(~Frac(2, 3), Frac(3, 2))
        self.assertEqual(~Frac(-2, 3), Frac(-3, 2))
        self.assertEqual((~Frac(-2, 3)).den, 2)
        self.assertRaises(ZeroDivisionError, lambda: ~self.zero)

    def test_float(self) -> None:
        self.assertEqual(float(self.half), 0.5)
        self.assertEqual(float(Frac(-3, 4)), -0.75)
        self.assertEqual(float(Frac(4, 2)), 2.0)

    def test_hash(self) -> None:
        self.assertEqual(hash(Frac(1, 2)), hash(Frac(2, 4)))
        self.assertEqual({2}, {Frac(2)})
        self.assertEqual(len({Frac(1, 2), Frac(2, 4), Frac(-1, -2)}), 1)

    def test_unsupported(self) -> None:
        self.assertRaises(TypeError, lambda: self.half + "1")
        self.assertRaises(TypeError, lambda: self.half * [1])


if __name__ == "__main__":
    unittest.main()
