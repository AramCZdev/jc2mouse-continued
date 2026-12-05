"""Tests for Nintendo Joy-Con 1 virtual identities and driver uinput setup."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from evdev import ecodes as e

from jc2mouse.buttons import resolve_face_mode
from jc2mouse.driver import JC2OpticalMouse, _CombinedUInput
from jc2mouse.identity import (
    BUS_BLUETOOTH,
    BUS_USB,
    BUS_VIRTUAL,
    NINTENDO_COMBINED,
    NINTENDO_JOYCON_L,
    NINTENDO_JOYCON_R,
    NINTENDO_PRO,
    XBOX_COMBINED,
    XBOX_PRO,
    XBOX_SINGLE,
    combined_identity,
    pro_identity,
    single_identity,
)
from jc2mouse.ns2pro import NS2ProGamepad


def _sdl_crc16(name: str) -> int:
    crc = 0
    for byte in name.encode("utf-8"):
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if (crc & 1) else (crc >> 1)
    return crc


def _sdl_guid(bustype: int, vendor: int, product: int, version: int, *, crc: int = 0) -> str:
    return (
        bustype.to_bytes(2, "little")
        + crc.to_bytes(2, "little")
        + vendor.to_bytes(2, "little")
        + b"\x00\x00"
        + product.to_bytes(2, "little")
        + b"\x00\x00"
        + version.to_bytes(2, "little")
        + b"\x00\x00"
    ).hex()


class _FakeUInput:
    def __init__(self, events, **kwargs):
        self.events = events
        self.kwargs = kwargs
        self.writes: list[tuple[int, int, int]] = []
        self.syns = 0

    def write(self, etype: int, code: int, value: int) -> None:
        self.writes.append((etype, code, value))

    def syn(self) -> None:
        self.syns += 1


class IdentitySelectionTests(unittest.TestCase):
    def test_defaults_to_nintendo_switch_1_identities(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JC2_PAD_IDENTITY", None)
            self.assertEqual(single_identity("left"), NINTENDO_JOYCON_L)
            self.assertEqual(single_identity("right"), NINTENDO_JOYCON_R)
            self.assertEqual(combined_identity(), NINTENDO_COMBINED)
            self.assertEqual(pro_identity(), NINTENDO_PRO)

    def test_xbox_override_restores_legacy_identities(self) -> None:
        with patch.dict(os.environ, {"JC2_PAD_IDENTITY": "xbox"}):
            self.assertEqual(single_identity("left"), XBOX_SINGLE)
            self.assertEqual(single_identity("right"), XBOX_SINGLE)
            self.assertEqual(combined_identity(), XBOX_COMBINED)
            self.assertEqual(pro_identity(), XBOX_PRO)

    def test_sdl3_guids_match_builtin_mappings(self) -> None:
        self.assertEqual(
            _sdl_guid(
                NINTENDO_JOYCON_L.bustype,
                NINTENDO_JOYCON_L.vendor,
                NINTENDO_JOYCON_L.product,
                NINTENDO_JOYCON_L.version,
                crc=_sdl_crc16(NINTENDO_JOYCON_L.name),
            ),
            "050067007e0500000620000001800000",
        )
        self.assertEqual(
            _sdl_guid(
                NINTENDO_JOYCON_R.bustype,
                NINTENDO_JOYCON_R.vendor,
                NINTENDO_JOYCON_R.product,
                NINTENDO_JOYCON_R.version,
                crc=_sdl_crc16(NINTENDO_JOYCON_R.name),
            ),
            "05006ea07e0500000720000001800000",
        )
        self.assertEqual(
            _sdl_guid(
                NINTENDO_COMBINED.bustype,
                NINTENDO_COMBINED.vendor,
                NINTENDO_COMBINED.product,
                NINTENDO_COMBINED.version,
            ),
            "060000007e0500000820000000000000",
        )
        self.assertEqual(
            _sdl_guid(
                NINTENDO_PRO.bustype,
                NINTENDO_PRO.vendor,
                NINTENDO_PRO.product,
                NINTENDO_PRO.version,
            ),
            "030000007e0500000920000011810000",
        )

    def test_resolve_face_mode_respects_override(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JC2_FACE_BUTTONS", None)
            self.assertEqual(resolve_face_mode("positional"), "positional")
            self.assertEqual(resolve_face_mode("nintendo"), "nintendo")
        with patch.dict(os.environ, {"JC2_FACE_BUTTONS": "nintendo"}):
            self.assertEqual(resolve_face_mode("positional"), "nintendo")


class UInputCapabilityTests(unittest.TestCase):
    def test_combined_uinput_uses_joycon_1_combined_and_btn_z(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JC2_PAD_IDENTITY", None)
            os.environ.pop("JC2_FACE_BUTTONS", None)
            with patch("jc2mouse.driver.UInput", side_effect=_FakeUInput):
                ui = _CombinedUInput("AA:BB:CC:DD:EE:01", "AA:BB:CC:DD:EE:02")

        self.assertEqual(ui.ui_pad.kwargs["name"], "Nintendo Switch Combined Joy-Cons")
        self.assertEqual(ui.ui_pad.kwargs["bustype"], BUS_VIRTUAL)
        self.assertEqual(ui.ui_pad.kwargs["vendor"], 0x057E)
        self.assertEqual(ui.ui_pad.kwargs["product"], 0x2008)
        self.assertEqual(ui.ui_pad.kwargs["version"], 0x0000)

        sorted_keys = sorted(ui.ui_pad.events[e.EV_KEY])
        self.assertEqual(sorted_keys[0], e.BTN_SOUTH)
        self.assertEqual(sorted_keys[1], e.BTN_EAST)
        self.assertEqual(sorted_keys[2], e.BTN_NORTH)
        self.assertEqual(sorted_keys[3], e.BTN_WEST)
        self.assertEqual(sorted_keys[4], e.BTN_Z)
        self.assertEqual(sorted_keys[5], e.BTN_TL)
        self.assertEqual(sorted_keys[11], e.BTN_MODE)
        self.assertEqual(sorted_keys[14], e.BTN_DPAD_UP)

    def test_single_left_joycon_uinput_matches_hid_nintendo(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JC2_PAD_IDENTITY", None)
            with patch("jc2mouse.driver.UInput", side_effect=_FakeUInput):
                drv = JC2OpticalMouse("AA:BB:CC:DD:EE:01", side="left")

        self.assertIsNotNone(drv.ui_pad)
        self.assertEqual(drv.ui_pad.kwargs["name"], "Joy-Con (L)")
        self.assertEqual(drv.ui_pad.kwargs["bustype"], BUS_BLUETOOTH)
        self.assertEqual(drv.ui_pad.kwargs["vendor"], 0x057E)
        self.assertEqual(drv.ui_pad.kwargs["product"], 0x2006)
        self.assertEqual(drv.ui_pad.kwargs["version"], 0x8001)

        sorted_keys = sorted(drv.ui_pad.events[e.EV_KEY])
        self.assertEqual(sorted_keys[0], e.BTN_Z)
        self.assertEqual(sorted_keys[2], e.BTN_TR)
        self.assertEqual(sorted_keys[5], e.BTN_SELECT)
        self.assertEqual(sorted_keys[9], e.BTN_DPAD_LEFT)

        drv._set_mode("gamepad")
        drv.ui_pad.writes.clear()
        pkt = bytearray(20)
        pkt[5] = 0x20  # Capture
        pkt[6] = 0x08  # D-pad Left (sideways South)
        drv.handle_notification(bytes(pkt))
        self.assertIn((e.EV_KEY, e.BTN_Z, 1), drv.ui_pad.writes)
        self.assertIn((e.EV_KEY, e.BTN_DPAD_LEFT, 1), drv.ui_pad.writes)

    def test_single_right_joycon_uinput_matches_hid_nintendo(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JC2_PAD_IDENTITY", None)
            os.environ.pop("JC2_FACE_BUTTONS", None)
            with patch("jc2mouse.driver.UInput", side_effect=_FakeUInput):
                drv = JC2OpticalMouse("AA:BB:CC:DD:EE:02", side="right")

        self.assertIsNotNone(drv.ui_pad)
        self.assertEqual(drv.ui_pad.kwargs["name"], "Joy-Con (R)")
        self.assertEqual(drv.ui_pad.kwargs["bustype"], BUS_BLUETOOTH)
        self.assertEqual(drv.ui_pad.kwargs["vendor"], 0x057E)
        self.assertEqual(drv.ui_pad.kwargs["product"], 0x2007)
        self.assertEqual(drv.ui_pad.kwargs["version"], 0x8001)

        sorted_keys = sorted(drv.ui_pad.events[e.EV_KEY])
        self.assertEqual(sorted_keys[0], e.BTN_SOUTH)
        self.assertEqual(sorted_keys[1], e.BTN_EAST)
        self.assertEqual(sorted_keys[8], e.BTN_START)
        self.assertEqual(sorted_keys[9], e.BTN_MODE)

        drv._set_mode("gamepad")
        drv.ui_pad.writes.clear()
        pkt = bytearray(20)
        pkt[4] = 0x08  # Printed A (physical East -> BTN_EAST)
        pkt[5] = 0x10  # HOME -> BTN_MODE
        drv.handle_notification(bytes(pkt))
        self.assertIn((e.EV_KEY, e.BTN_EAST, 1), drv.ui_pad.writes)
        self.assertIn((e.EV_KEY, e.BTN_MODE, 1), drv.ui_pad.writes)

    def test_ns2pro_uses_switch_pro_identity_and_hat_dpad(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JC2_PAD_IDENTITY", None)
            os.environ.pop("JC2_FACE_BUTTONS", None)
            with patch("jc2mouse.ns2pro.UInput", side_effect=_FakeUInput):
                pro = NS2ProGamepad("AA:BB:CC:DD:EE:03")

        self.assertEqual(pro.ui.kwargs["name"], "Nintendo Switch Pro Controller")
        self.assertEqual(pro.ui.kwargs["bustype"], BUS_USB)
        self.assertEqual(pro.ui.kwargs["vendor"], 0x057E)
        self.assertEqual(pro.ui.kwargs["product"], 0x2009)
        self.assertEqual(pro.ui.kwargs["version"], 0x8111)
        abs_codes = [code for code, _ in pro.ui.events[e.EV_ABS]]
        self.assertIn(e.ABS_HAT0X, abs_codes)
        self.assertIn(e.ABS_HAT0Y, abs_codes)

        pkt = bytearray(20)
        pkt[4] = 0x08  # Printed A -> positional BTN_EAST
        pkt[6] = 0x02  # D-pad Up -> ABS_HAT0Y = -1
        pro.handle_notification(bytes(pkt))
        self.assertIn((e.EV_KEY, e.BTN_EAST, 1), pro.ui.writes)
        self.assertIn((e.EV_ABS, e.ABS_HAT0Y, -1), pro.ui.writes)

    def test_xbox_fallback_across_drivers(self) -> None:
        with patch.dict(os.environ, {"JC2_PAD_IDENTITY": "xbox"}):
            with patch("jc2mouse.driver.UInput", side_effect=_FakeUInput), patch(
                "jc2mouse.ns2pro.UInput", side_effect=_FakeUInput
            ):
                single = JC2OpticalMouse("AA:BB:CC:DD:EE:01", side="right")
                combined = _CombinedUInput("AA:BB:CC:DD:EE:01", "AA:BB:CC:DD:EE:02")
                pro = NS2ProGamepad("AA:BB:CC:DD:EE:03")

        for dev in (single.ui_pad, combined.ui_pad, pro.ui):
            self.assertEqual(dev.kwargs["vendor"], 0x045E)
            self.assertEqual(dev.kwargs["product"], 0x028E)


if __name__ == "__main__":
    unittest.main()
