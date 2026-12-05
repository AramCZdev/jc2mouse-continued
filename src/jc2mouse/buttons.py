"""Face-button mapping for the virtual Xbox-style gamepad.

The virtual device keeps an Xbox layout (A south, B east, X west, Y north) so
Steam and games recognise it without special handling. What changes is which
physical Switch 2 button drives each virtual button.

``nintendo`` (default) keeps the printed label: pressing the button marked A
on the controller produces A on the virtual pad, even though that puts it in
the east position instead of the Xbox south position.

``positional`` keeps the physical position instead: the bottom button is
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
