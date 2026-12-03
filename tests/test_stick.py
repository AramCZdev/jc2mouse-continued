"""Tests for per-direction stick scaling."""

from __future__ import annotations

import math
import unittest

from jc2mouse.stick import STICK_SPAN_SEED, StickScaler


class StickScalerTests(unittest.TestCase):
    def test_center_is_zero(self) -> None:
        s = StickScaler()
        self.assertEqual(s.normalize(0, 0), (0, 0))

    def test_full_deflection_reaches_edge(self) -> None:
        # Measured Joy-Con 2 rest and travel.
        cx, cy = 2080, 2157
        left, right = 900, 3400
        down, up = 890, 3360

        for raw, expected in (
            (left, (-2048, 0)),
            (right, (2048, 0)),
        ):
            s = StickScaler()
            for _ in range(3):
                out = s.normalize(raw - cx, 0)
            self.assertEqual(out, expected)

        s = StickScaler()
        for _ in range(3):
            self.assertEqual(s.normalize(0, down - cy), (0, -2048))
        s = StickScaler()
        for _ in range(3):
            self.assertEqual(s.normalize(0, up - cy), (0, 2048))

    def test_half_deflection_is_near_half(self) -> None:
        s = StickScaler()
        # Learn the right-hand span first.
        for _ in range(3):
            s.normalize(3400 - 2080, 0)
        half = 660  # half of the 1320 right-hand travel
        nx, ny = s.normalize(half, 0)
        self.assertEqual(ny, 0)
        self.assertAlmostEqual(nx, 1024, delta=8)

    def test_span_widens_but_does_not_shrink(self) -> None:
        s = StickScaler()
        for _ in range(3):
            s.normalize(1400, 0)
        self.assertEqual(s.span_x_pos, 1400)
        for _ in range(10):
            s.normalize(200, 0)
        self.assertEqual(s.span_x_pos, 1400)

    def test_single_outlier_does_not_widen(self) -> None:
        s = StickScaler()
        s.normalize(2047, 0)  # one stray packet
        for _ in range(3):
            s.normalize(1200, 0)
        self.assertEqual(s.span_x_pos, 1200)

    def test_diagonal_stays_inside_unit_circle(self) -> None:
        s = StickScaler()
        for _ in range(3):
            nx, ny = s.normalize(3400 - 2080, 3360 - 2157)
        self.assertLessEqual(math.hypot(nx, ny), 2048.0)
        self.assertGreaterEqual(min(abs(nx), abs(ny)), 1000)

    def test_seed_is_below_measured_travel(self) -> None:
        # If the seed were larger than real travel, a full push would never
        # reach the edge before the span is learned.
        self.assertLess(STICK_SPAN_SEED, 1180)


if __name__ == "__main__":
    unittest.main()
