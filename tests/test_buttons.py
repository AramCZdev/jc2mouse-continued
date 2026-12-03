"""Tests for face-button mapping."""

from __future__ import annotations

import unittest

from jc2mouse.buttons import switch_face_to_xbox


class FaceButtonTests(unittest.TestCase):
    def test_nintendo_mode_keeps_printed_labels(self) -> None:
        # (south, east, west, north) = (A, B, X, Y)
        self.assertEqual(
            switch_face_to_xbox(True, False, False, False, mode="nintendo"),
            (True, False, False, False),
        )
        self.assertEqual(
            switch_face_to_xbox(False, True, False, False, mode="nintendo"),
            (False, True, False, False),
        )
        self.assertEqual(
            switch_face_to_xbox(False, False, True, False, mode="nintendo"),
            (False, False, True, False),
        )
        self.assertEqual(
            switch_face_to_xbox(False, False, False, True, mode="nintendo"),
            (False, False, False, True),
        )

    def test_positional_mode_uses_xbox_positions(self) -> None:
        # Physical A is east, B is south, X is north, Y is west.
        # south/east/west/north = (B, A, Y, X)
        self.assertEqual(
            switch_face_to_xbox(True, True, True, True, mode="positional"),
            (True, True, True, True),
        )
        self.assertEqual(
            switch_face_to_xbox(a=True, b=False, x=False, y=False, mode="positional"),
            (False, True, False, False),  # A -> east
        )
        self.assertEqual(
            switch_face_to_xbox(a=False, b=True, x=False, y=False, mode="positional"),
            (True, False, False, False),  # B -> south
        )
        self.assertEqual(
            switch_face_to_xbox(a=False, b=False, x=True, y=False, mode="positional"),
            (False, False, False, True),  # X -> north
        )
        self.assertEqual(
            switch_face_to_xbox(a=False, b=False, x=False, y=True, mode="positional"),
            (False, False, True, False),  # Y -> west
        )


if __name__ == "__main__":
    unittest.main()
