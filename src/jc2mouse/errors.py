"""Central error types, stable exit codes, and human-readable explanations.

Exit codes are stable enough to script against:

====  ==========================================================
  0   success
  1   unexpected / internal error
  2   invalid command-line usage (argparse)
  3   missing privileges (root, uinput, BlueZ permissions)
  4   Bluetooth stack or adapter unavailable
  5   no matching controller found
  6   controller found, but connection / GATT setup failed
  7   Bluetooth session-mode switch failed
130   interrupted (Ctrl+C)
====  ==========================================================
"""

from __future__ import annotations

from enum import IntEnum
from typing import Iterable, Optional


class ExitCode(IntEnum):
    OK = 0
    GENERAL = 1
    USAGE = 2
    PRIVILEGE = 3
    BLUETOOTH = 4
    NOT_FOUND = 5
    CONNECT = 6
    SESSION = 7
    INTERRUPTED = 130


class JC2Error(Exception):
    """Base class for expected failures with a stable code and hints."""

    code: ExitCode = ExitCode.GENERAL
    title: str = "Unexpected error"
    # When true, the CLI will not run Device1.Disconnect during shutdown for a
    # failure that happened before the link was known to be healthy.
    skip_disconnect_cleanup: bool = False

    def __init__(
        self,
        detail: str = "",
        *,
        hints: Optional[Iterable[str]] = None,
        cause: Optional[BaseException] = None,
    ) -> None:
        self.detail = str(detail).strip()
        self.hints = list(hints or [])
        self.cause = cause
        super().__init__(self.detail or self.title)

    def format(self, *, verbose: bool = False) -> str:
        lines = [f"ERROR [{self.code.name} {int(self.code)}]: {self.title}"]
        if self.detail:
            lines.append(f"  {self.detail}")
        if self.hints:
            lines.append("")
            lines.append("What to try:")
            lines.extend(f"  {i}) {hint}" for i, hint in enumerate(self.hints, 1))
        if verbose and self.cause is not None:
            lines.append("")
            lines.append(f"Caused by: {type(self.cause).__name__}: {self.cause}")
        return "\n".join(lines)


class UsageError(JC2Error):
    code = ExitCode.USAGE
    title = "Invalid usage"


class PrivilegeError(JC2Error):
    code = ExitCode.PRIVILEGE
    title = "Missing privileges"


class BluetoothUnavailableError(JC2Error):
    code = ExitCode.BLUETOOTH
    title = "Bluetooth is not available"
    skip_disconnect_cleanup = True


class DeviceNotFoundError(JC2Error):
    code = ExitCode.NOT_FOUND
    title = "No matching controller found"
    skip_disconnect_cleanup = True


class ConnectionFailedError(JC2Error):
    code = ExitCode.CONNECT
    title = "Controller connection failed"
    skip_disconnect_cleanup = True


class SessionModeError(JC2Error):
    code = ExitCode.SESSION
    title = "Bluetooth session mode failed"


# ---------------------------------------------------------------------------
# Common remedies reused across errors
# ---------------------------------------------------------------------------

_PAIR_HINTS = [
    "Put the controller in pairing mode and hold the small PAIR button until it connects.",
    "Do not press other buttons while it connects; button presses can abort the pending LE link.",
    "If the LEDs stop flashing before it connects, hold PAIR again and retry.",
    "If it was connected before, clear the stale entry: bluetoothctl disconnect <MAC>; bluetoothctl remove <MAC>; then retry.",
    "Check the controller has charge and is not still connected to a Switch 2.",
]

_SESSION_HINT = (
    "If the controller keeps dropping with stock Bluetooth, build and use the "
    "patched session mode: sudo scripts/build_bluez.sh, then sudo jc2-session start."
)


def bluetooth_hints() -> list:
    return [
        "Check the adapter is present: bluetoothctl list",
        "Make sure the service is running: sudo systemctl enable --now bluetooth.service",
        "Check for a soft block: rfkill list bluetooth, then rfkill unblock bluetooth",
    ]


# ---------------------------------------------------------------------------
# Exception -> JC2Error mapping
# ---------------------------------------------------------------------------

def explain(ex: BaseException, *, context: str = "") -> JC2Error:
    """Translate an arbitrary exception into a JC2Error with hints."""
    if isinstance(ex, JC2Error):
        return ex

    detail = str(ex).strip() or type(ex).__name__
    low = detail.lower()
    prefix = f"{context}: " if context else ""

    # --- privilege ---------------------------------------------------------
    if isinstance(ex, PermissionError) or any(
        marker in low
        for marker in (
            "must run as root",
            "not permitted",
            "not authorized",
            "access denied",
            "permission denied",
            "org.bluez.error.notpermitted",
            "org.bluez.error.notauthorized",
        )
    ):
        return PrivilegeError(
            prefix + detail,
            hints=[
                "Run with root: sudo -E .venv/bin/jc2mouse ...",
                "The -E flag keeps PATH so the virtualenv entry point resolves.",
                "uinput and Bluetooth control require root on this system.",
            ],
            cause=ex,
        )

    # --- session helper ----------------------------------------------------
    if isinstance(ex, FileNotFoundError) and "jc2-session" in detail:
        return SessionModeError(
            "The jc2-session helper is not installed.",
            hints=[
                "Install the helper and unit: sudo scripts/setup.sh",
                "Or avoid session mode by passing --session off.",
            ],
            cause=ex,
        )

    if any(marker in low for marker in ("failed to enter session mode", "jc2-bluetooth", "session mode")):
        return SessionModeError(
            prefix + detail,
            hints=[
                "Check the helper units: systemctl status jc2-bluetooth.service --no-pager -l",
                "If the patched daemon is missing: sudo scripts/build_bluez.sh",
                "To use stock Bluetooth instead, pass --session off.",
            ],
            cause=ex,
        )

    # --- discovery / adapter ----------------------------------------------
    if any(
        marker in low
        for marker in (
            "no bluetooth adapter found",
            "startdiscovery failed",
            "resource not ready",
            "org.bluez.error.notready",
            "no such adapter",
            "failed to connect to system bus",
            "could not connect to the system d-bus",
        )
    ):
        return BluetoothUnavailableError(
            prefix + detail,
            hints=bluetooth_hints(),
            cause=ex,
        )

    # --- not found ---------------------------------------------------------
    if any(
        marker in low
        for marker in (
            "no live joy-con 2 advertisers found",
            "could not find a",
            "no matching controller",
        )
    ):
        return DeviceNotFoundError(
            prefix + detail,
            hints=_PAIR_HINTS,
            cause=ex,
        )

    # --- connect / GATT ----------------------------------------------------
    if "org.bluez.error.failed" in low:
        return ConnectionFailedError(
            prefix + detail,
            hints=_PAIR_HINTS + [_SESSION_HINT],
            cause=ex,
        )

    if "le-connection-abort-by-local" in low or "aborted locally" in low:
        return ConnectionFailedError(
            prefix + "The Bluetooth LE link was aborted before setup completed.",
            hints=_PAIR_HINTS + [_SESSION_HINT],
            cause=ex,
        )

    if any(
        marker in low
        for marker in (
            "le-connection-timeout",
            "connection timeout",
            "connection timed out",
            "br-connection",
            "page timeout",
        )
    ):
        return ConnectionFailedError(
            prefix + detail,
            hints=[
                "Move the controller closer to the PC and retry.",
                "Hold PAIR until the connection is established, not just briefly.",
                "Check the controller battery.",
                _SESSION_HINT,
            ],
            cause=ex,
        )

    if any(
        marker in low
        for marker in (
            "gatt readiness",
            "gatt not usable",
            "waiting for usable gatt state",
            "notify/control characteristics never appeared",
            "servicesresolved",
        )
    ):
        return ConnectionFailedError(
            prefix + detail,
            hints=[
                "Hold PAIR again on the controller that dropped, then retry.",
                "Remove the stale BlueZ entry and retry: bluetoothctl remove <MAC>",
                "Restart the Bluetooth service: sudo systemctl restart bluetooth",
                _SESSION_HINT,
            ],
            cause=ex,
        )

    # --- usage -------------------------------------------------------------
    if any(
        marker in low
        for marker in (
            "provide --mac or use --auto",
            "requires --auto",
        )
    ):
        return UsageError(prefix + detail, cause=ex)

    # --- fallback ----------------------------------------------------------
    return JC2Error(
        prefix + detail,
        hints=[
            "Re-run with --verbose to include more detail.",
            "If this is reproducible, include the full log when reporting it.",
        ],
        cause=ex,
    )
