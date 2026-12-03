"""Player-LED command for Switch 2 controllers.

The physical four-LED player indicator is driven by command ``0x09`` /
subcommand ``0x07`` over the same write characteristic used for the init
commands.  The first payload byte is a bitmask:

===== ===== ===== =====
bit   LED   bit   LED
===== ===== ===== =====
0x01  P1    0x04  P3
0x02  P2    0x08  P4
===== ===== ===== =====

The console lights LEDs cumulatively (P1 = 1, P2 = 3, P3 = 7, P4 = 15).
This module defaults to player 1, which is what a single controller or a
combined pair should report on a PC.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

# Frame: cmd 0x09, 0x91 protocol, transport 0x01, subcommand 0x07,
# payload length 8, payload = mask + 7 reserved bytes.
PLAYER_LED_PAYLOAD = bytes(
    [
        0x09, 0x91, 0x01, 0x07,
        0x00, 0x08, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00,
    ]
)


async def set_player_led(
    write: Callable[[bytes], Awaitable[None]],
    *,
    attempts: int = 3,
    delay: float = 0.3,
    on_error: Callable[[Exception], None] | None = None,
) -> bool:
    """Write :data:`PLAYER_LED_PAYLOAD`, retrying because BLE writes can drop.

    ``write`` receives the raw command bytes.  Returns ``True`` if every write
    was accepted by the transport.  Errors are reported through ``on_error``
    and stop the retries.
    """
    for attempt in range(attempts):
        try:
            await write(PLAYER_LED_PAYLOAD)
        except Exception as ex:  # noqa: BLE001 - best effort, never fatal
            if on_error is not None:
                on_error(ex)
            return False
        if attempt + 1 < attempts:
            await asyncio.sleep(delay)
    return True
