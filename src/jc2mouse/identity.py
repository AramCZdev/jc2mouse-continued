"""Virtual uinput identities for the gamepad devices.

By default jc2mouse exposes Nintendo Switch 1 controller identities instead of
Xbox 360 controllers:

- Single Left / Right Joy-Con 2 -> ``Joy-Con (L)`` / ``Joy-Con (R)``
- Combined Joy-Con 2 -> ``Nintendo Switch Combined Joy-Cons``
- Switch 2 Pro Controller -> ``Nintendo Switch Pro Controller``

SDL and Steam already ship built-in mappings for those exact virtual/HID
devices, so Nintendo button layouts and Switch prompts work natively.

Set ``JC2_PAD_IDENTITY=xbox`` to restore the old Xbox 360 controller identity.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

# Linux input bus types (see input-event-codes.h).
BUS_USB = 0x03
BUS_BLUETOOTH = 0x05
BUS_VIRTUAL = 0x06


@dataclass(frozen=True)
class PadIdentity:
    """Identity fields passed to uinput plus the matching face-button mode."""

    name: str
    bustype: int
    vendor: int
    product: int
    version: int
    face_mode: str

    @property
    def is_nintendo(self) -> bool:
        return self.vendor == 0x057E


# Xbox 360 wired controller identities (the legacy fallback).
XBOX_SINGLE = PadIdentity(
    name="jc2mouse (gamepad)",
    bustype=BUS_VIRTUAL,
    vendor=0x045E,
    product=0x028E,
    version=0x0001,
    face_mode="nintendo",
)

XBOX_COMBINED = PadIdentity(
    name="jc2mouse (combined gamepad)",
    bustype=BUS_VIRTUAL,
    vendor=0x045E,
    product=0x028E,
    version=0x0001,
    face_mode="nintendo",
)

XBOX_PRO = PadIdentity(
    name="jc2mouse (ns2 pro)",
    bustype=BUS_VIRTUAL,
    vendor=0x045E,
    product=0x028E,
    version=0x0001,
    face_mode="nintendo",
)

# Linux hid-nintendo single Joy-Con 1 identities:
#   Joy-Con (L): 050067007e0500000620000001800000 (crc:0067)
#   Joy-Con (R): 05006ea07e0500000720000001800000 (crc:a06e)
NINTENDO_JOYCON_L = PadIdentity(
    name="Joy-Con (L)",
    bustype=BUS_BLUETOOTH,
    vendor=0x057E,
    product=0x2006,
    version=0x8001,
    face_mode="positional",
)

NINTENDO_JOYCON_R = PadIdentity(
    name="Joy-Con (R)",
    bustype=BUS_BLUETOOTH,
    vendor=0x057E,
    product=0x2007,
    version=0x8001,
    face_mode="positional",
)

# Linux joycond combined Joy-Con 1 identity:
#   060000007e0500000820000000000000
# (bus 0x06, vendor 0x057e, product 0x2008, version 0; includes guide:b11 in SDL3/Steam)
NINTENDO_COMBINED = PadIdentity(
    name="Nintendo Switch Combined Joy-Cons",
    bustype=BUS_VIRTUAL,
    vendor=0x057E,
    product=0x2008,
    version=0x0000,
    # SDL applies the Nintendo A/B and X/Y swap itself, so the virtual
    # device must expose the physical positions.
    face_mode="positional",
)

# Linux hid-nintendo Switch 1 Pro Controller identity:
#   030000007e0500000920000011810000
NINTENDO_PRO = PadIdentity(
    name="Nintendo Switch Pro Controller",
    bustype=BUS_USB,
    vendor=0x057E,
    product=0x2009,
    version=0x8111,
    face_mode="positional",
)

_VALID_MODES = {"switch", "xbox"}


def pad_identity_mode(mode: str | None = None) -> str:
    """Return ``'switch'`` (default) or ``'xbox'`` from ``mode`` or ``JC2_PAD_IDENTITY``."""
    raw = os.environ.get("JC2_PAD_IDENTITY", "switch") if mode is None else mode
    chosen = raw.strip().lower()
    return chosen if chosen in _VALID_MODES else "switch"


PAD_IDENTITY = pad_identity_mode()


def single_identity(side: str = "right", mode: str | None = None) -> PadIdentity:
    """Return the uinput identity for a single Joy-Con 2 controller."""
    if pad_identity_mode(mode) == "xbox":
        return XBOX_SINGLE
    return NINTENDO_JOYCON_L if side == "left" else NINTENDO_JOYCON_R


def combined_identity(mode: str | None = None) -> PadIdentity:
    """Return the uinput identity for the combined Joy-Con 2 controller."""
    if pad_identity_mode(mode) == "xbox":
        return XBOX_COMBINED
    return NINTENDO_COMBINED


def pro_identity(mode: str | None = None) -> PadIdentity:
    """Return the uinput identity for the Switch 2 Pro Controller."""
    if pad_identity_mode(mode) == "xbox":
        return XBOX_PRO
    return NINTENDO_PRO
