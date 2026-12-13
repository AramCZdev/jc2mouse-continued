#!/usr/bin/env bash
set -euo pipefail

PATCHED_BLUETOOTHD="${PATCHED_BLUETOOTHD:-/opt/jc2mouse/bluez/libexec/bluetooth/bluetoothd}"

need_root() {
  if [[ "$(id -u)" -ne 0 ]]; then
    echo "ERROR: must run as root (use sudo)" >&2
    exit 1
  fi
}

status() {
  systemctl is-active --quiet bluetooth.service && echo "bluetooth.service: active" || echo "bluetooth.service: inactive"
  systemctl is-active --quiet jc2-bluetooth.service && echo "jc2-bluetooth.service: active" || echo "jc2-bluetooth.service: inactive"
  if [[ -x "${PATCHED_BLUETOOTHD}" ]]; then
    echo "patched bluetoothd: ${PATCHED_BLUETOOTHD}"
  else
    echo "patched bluetoothd: MISSING (${PATCHED_BLUETOOTHD})"
  fi
}

show_failure_diagnostics() {
  echo
  echo "[jc2] --- jc2-bluetooth.service status ---" >&2
  systemctl status jc2-bluetooth.service --no-pager -l >&2 || true
  echo
  echo "[jc2] --- last 40 journal lines ---" >&2
  journalctl -u jc2-bluetooth.service -n 40 --no-pager >&2 || true
  echo
  echo "[jc2] --- running bluetoothd processes ---" >&2
  pgrep -a bluetoothd >&2 || echo "  (none)" >&2
  echo
}

start_session() {
  if [[ ! -x "${PATCHED_BLUETOOTHD}" ]]; then
    echo "[jc2] ERROR: patched bluetoothd is not installed at:" >&2
    echo "  ${PATCHED_BLUETOOTHD}" >&2
    echo "[jc2] Build/install it first:" >&2
    echo "  sudo scripts/build_bluez.sh" >&2
    echo "[jc2] Or stay on stock Bluetooth with: --session off" >&2
    return 1
  fi

  echo "[jc2] Stopping stock bluetooth.service..."
  systemctl stop bluetooth.service || true

  echo "[jc2] Starting jc2-bluetooth.service..."
  if systemctl start jc2-bluetooth.service; then
    sleep 0.3
    if systemctl is-active --quiet jc2-bluetooth.service; then
      echo "[jc2] Session mode active."
      return 0
    fi
  fi

  echo "[jc2] Failed to start jc2-bluetooth.service; rolling back..." >&2
  show_failure_diagnostics
  systemctl stop jc2-bluetooth.service || true
  systemctl start bluetooth.service || true
  return 1
}

stop_session() {
  echo "[jc2] Stopping jc2-bluetooth.service..."
  systemctl stop jc2-bluetooth.service || true

  echo "[jc2] Restoring stock bluetooth.service..."
  systemctl start bluetooth.service || true

  echo "[jc2] Session mode ended."
}

cmd="${1:-}"
need_root

case "$cmd" in
  status) status ;;
  start)  start_session ;;
  stop)   stop_session ;;
  *)
    echo "Usage: $0 {status|start|stop}" >&2
    exit 2
    ;;
esac
