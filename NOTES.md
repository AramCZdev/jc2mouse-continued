# jc2mouse v1.0-beta2

Beta build for the `1.0` line. This release switches the virtual gamepad from
an Xbox 360 identity to native **Nintendo Switch 1** identities, fixes
stick-range scaling, adds player-1 LED support, cuts input latency, and makes
failures explain themselves instead of printing raw BlueZ errors.

> **Status:** pre-release. The Joy-Con identity change still needs validation on
> real hardware (Steam / evdev recognition and A/B/X/Y layout).

## Highlights

- **Native Nintendo controller identity (default)**
  - single Left / Right Joy-Con 2 → `Joy-Con (L)` / `Joy-Con (R)`
  - combined Joy-Con 2 → `Nintendo Switch Combined Joy-Cons`
  - Switch 2 Pro Controller → `Nintendo Switch Pro Controller`
  - SDL and Steam ship built-in mappings for these devices, so the native
    Nintendo A/B/X/Y layout and Switch button prompts work without extra setup
  - Restore the old Xbox 360 identity with `JC2_PAD_IDENTITY=xbox`

- **Face-button mapping**
  - Nintendo identity sends physical positions (A east, B south, X north, Y west)
  - Xbox identity keeps `JC2_FACE_BUTTONS=nintendo|positional`

- **Stick range fix**
  - Per-direction span calibration plus radial clamp instead of assuming ±2048
  - Fixes sticks that could not reach the diagonal corners
  - New shared `StickScaler` used by Joy-Con and Pro Controller paths

- **Player 1 LED**
  - Connected controllers light the P1 LED (`0x01` mask)
  - Sent three times at 300 ms intervals; failure is non-fatal

- **Lower input latency**
  - Mouse motion pump runs at 240 Hz and drains the full backlog each tick
  - Combined-mode loop raised to 240 Hz
  - Scroll period fix
  - Removed `-d` (per-packet debug logging) from the session-mode systemd unit

- **Error handling and exit codes**
  - Stable exit codes: `0` ok, `1` error, `2` usage, `3` privileges,
    `4` Bluetooth unavailable, `5` device not found, ...
  - Actionable explanations and hints for common BlueZ / pairing failures
  - Session helper now reports a missing patched `bluetoothd` and dumps
    `systemctl status`, journal tail, and running daemons on startup failure
  - Pairing hints now warn not to press buttons during LE bring-up and how to
    clear a stale bond

- **Compatibility and maintenance**
  - Python 3.13+ shim for `dbus-next` (`typing.no_type_check_decorator`)
  - `build_bluez.sh` links `libicalvcal` and gives better diagnostics
  - MIT license added
  - Unit tests for stick scaling, face buttons, LEDs, identity, and uinput setup

## Upgrading

```bash
git pull
.venv/bin/pip install -e .
```

If you previously used the Xbox identity and want it back:

```bash
sudo -E env JC2_PAD_IDENTITY=xbox .venv/bin/jc2mouse run --auto --combined
```

## Known issues

- Joy-Con 2 controllers may abort a pending LE link
  (`le-connection-abort-by-local`) if buttons are pressed during connect.
  Hold only the PAIR button until the connection completes.
- Some systems still need the optional patched BlueZ session daemon
  (`scripts/build_bluez.sh`, then `sudo jc2-session start`).
- Switch 2 Pro Controller support is untested by the maintainer (no hardware).
