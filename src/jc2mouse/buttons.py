"""Face-button mapping for the virtual gamepad.

The virtual gamepad exposes the standard Linux positions
(south/east/west/north). Which physical Switch 2 button drives each virtual
position depends on the identity in use.

With the default Nintendo/Joy-Con identity, SDL and Steam apply the native
Nintendo layout themselves, so jc2mouse must send the **physical positions**:
the bottom button is south, the right button east, and so on.

With ``JC2_PAD_IDENTITY=xbox`` the virtual pad is an Xbox 360 controller
instead. ``JC2_FACE_BUTTONS`` then selects the mapping:

- ``nintendo`` keeps the printed label: pressing the button marked A on the
  controller produces A on the virtual pad, even though that puts it in the
  east position instead of the Xbox south position.
- ``positional`` keeps the physical position instead: the bottom button is
  always A, the right button B, and so on.
"""

from __future__ import annotations

import os

_VALID_MODES = {"nintendo", "positional"}

FACE_BUTTON_MODE = os.environ.get("JC2_FACE_BUTTONS", "nintendo").strip().lower()
if FACE_BUTTON_MODE not in _VALID_MODES:
    FACE_BUTTON_MODE = "nintendo"


def resolve_face_mode(default: str = FACE_BUTTON_MODE) -> str:
    """Return the active face-button mode, honouring ``JC2_FACE_BUTTONS`` if set."""
    override = os.environ.get("JC2_FACE_BUTTONS", "").strip().lower()
    if override in _VALID_MODES:
        return override
    return default if default in _VALID_MODES else "nintendo"


def switch_face_to_xbox(
    a: bool,
    b: bool,
    x: bool,
    y: bool,
    *,
    mode: str | None = None,
) -> tuple[bool, bool, bool, bool]:
    """Map physical Switch face buttons to Xbox ``(south, east, west, north)``.

    ``a``/``b``/``x``/``y`` are the printed labels read from the controller.
    """
    chosen = (mode or FACE_BUTTON_MODE).strip().lower()
    if chosen == "positional":
        # Physical positions: B is south, A is east, Y is west, X is north.
        return b, a, y, x
    # Label match: Switch A/B/X/Y -> Xbox A/B/X/Y.
    return a, b, x, y
