"""Tests for the player-LED command."""

from __future__ import annotations

import unittest

from jc2mouse.leds import PLAYER_LED_PAYLOAD, set_player_led


class PlayerLedPayloadTests(unittest.TestCase):
    def test_player_one_mask(self) -> None:
        self.assertEqual(PLAYER_LED_PAYLOAD[8], 0x01)

    def test_frame_header(self) -> None:
        self.assertEqual(PLAYER_LED_PAYLOAD[:8], bytes([0x09, 0x91, 0x01, 0x07, 0x00, 0x08, 0x00, 0x00]))
        self.assertEqual(len(PLAYER_LED_PAYLOAD), 16)


class SetPlayerLedTests(unittest.IsolatedAsyncioTestCase):
    async def test_retries_until_success(self) -> None:
        writes: list[bytes] = []

        async def write(data: bytes) -> None:
            writes.append(data)

        ok = await set_player_led(write, attempts=3, delay=0.0)
        self.assertTrue(ok)
        self.assertEqual(writes, [PLAYER_LED_PAYLOAD] * 3)

    async def test_stops_on_error(self) -> None:
        writes: list[bytes] = []
        errors: list[Exception] = []

        async def write(data: bytes) -> None:
            writes.append(data)
            raise RuntimeError("boom")

        ok = await set_player_led(
            write, attempts=3, delay=0.0, on_error=errors.append
        )
        self.assertFalse(ok)
        self.assertEqual(writes, [PLAYER_LED_PAYLOAD])
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
