"""Stick calibration and scaling for Nintendo Switch 2 controllers.

The raw Joy-Con 2 sticks are 12-bit, but they do not use the full 0..4095
range and they do not rest at the midpoint. Measured travel is roughly
900..3400 (a half-span of about 1250 counts), and the rest position is
around 2010..2160 depending on the unit and axis.

The original driver divided the raw delta by 2048, so a full physical push
only reached ~60% of the virtual axis. ``StickScaler`` instead normalises
each direction by a span that starts just under the smallest measured
travel and widens to whatever the controller actually reports.

Output is a signed value in ``[-2048, 2048]`` per axis, so the rest of the
driver can keep mapping that range onto the uinput absolute axis.
"""

from __future__ import annotations

import math

# Seed just under the smallest full travel measured on Joy-Con 2 sticks
# (~1180 counts from centre) so a full push reaches the edge from the very
# first packet, before the span has been learned.
STICK_SPAN_SEED = 1100

# Hard sanity bounds for a learned span.
STICK_SPAN_MAX = 2047

# A wider reading must persist for this many packets before it is trusted,
# so a single stray report cannot permanently shrink the usable range.
STICK_SPAN_HOLD = 3

# Ignore tiny changes when widening; allow a little jitter between samples.
STICK_SPAN_MARGIN = 4
STICK_SPAN_BACKOFF = 24


class StickScaler:
    """Per-direction stick span tracking and normalisation."""

    def __init__(self, seed: int = STICK_SPAN_SEED) -> None:
        self.span_x_pos = seed
        self.span_x_neg = seed
        self.span_y_pos = seed
        self.span_y_neg = seed
        # key -> (consecutive_count, widest_value_seen)
        self._pending: dict[str, tuple[int, int]] = {}

    def _widen(self, key: str, value: int) -> None:
        current = getattr(self, key)
        if value <= current + STICK_SPAN_MARGIN:
            self._pending.pop(key, None)
            return

        count, widest = self._pending.get(key, (0, 0))
        if count == 0 or value + STICK_SPAN_BACKOFF < widest:
            # A new, noticeably smaller reading starts a fresh streak.
            count, widest = 1, value
        else:
            count += 1
            widest = max(widest, value)
        self._pending[key] = (count, widest)

        if count >= STICK_SPAN_HOLD:
            setattr(self, key, min(widest, STICK_SPAN_MAX))
            self._pending.pop(key, None)

    def normalize(self, dx: int, dy: int) -> tuple[int, int]:
        """Scale raw signed deltas (y down positive) to [-2048, 2048]."""
        if dx >= 0:
            self._widen("span_x_pos", dx)
            span_x = self.span_x_pos
        else:
            self._widen("span_x_neg", -dx)
            span_x = self.span_x_neg

        if dy >= 0:
            self._widen("span_y_pos", dy)
            span_y = self.span_y_pos
        else:
            self._widen("span_y_neg", -dy)
            span_y = self.span_y_neg

        nx = dx / span_x
        ny = dy / span_y

        # Keep diagonals inside the unit circle so a corner push does not
        # read as more than full tilt on both axes at once.
        mag = math.hypot(nx, ny)
        if mag > 1.0:
            nx /= mag
            ny /= mag

        return int(round(nx * 2048.0)), int(round(ny * 2048.0))

    def spans(self) -> tuple[int, int, int, int]:
        """Return (x_pos, x_neg, y_pos, y_neg) for diagnostics."""
        return self.span_x_pos, self.span_x_neg, self.span_y_pos, self.span_y_neg
