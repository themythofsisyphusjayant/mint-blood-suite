#!/usr/bin/env bash
set -euo pipefail

# Detach and manage mint-blood-suite background services for Linux Mint Xfce.
BIN_DIR="${HOME}/.local/bin"

usage() {
  echo "Usage: $(basename "$0") [start|stop|restart|status]"
}

is_running() {
  pgrep -f "$1" >/dev/null 2>&1
}

start_detached() {
  local label="$1"
  local pattern="$2"
  shift 2
  if is_running "$pattern"; then
    echo "  ${label}: already running"
    return 0
  fi
  if [ ! -x "$1" ]; then
    echo "  ${label}: executable not found ($1)" >&2
    return 1
  fi
  setsid -f "$@" </dev/null >/dev/null 2>&1
  echo "  ${label}: started (detached)"
}

cmd="${1:-start}"
case "$cmd" in
  start)
    echo "Starting mint-blood-suite background services..."
    start_detached "Blood Notch" "${BIN_DIR}/blood_notch_ui" "${BIN_DIR}/blood_notch_ui"
    start_detached "Blood Clipboard Watcher" "${BIN_DIR}/blood_search_ui --watch-clip" "${BIN_DIR}/blood_search_ui" --watch-clip
    ;;
  stop)
    echo "Stopping mint-blood-suite background services..."
    pkill -f "${BIN_DIR}/blood_notch_ui" 2>/dev/null && echo "  Blood Notch: stopped" || echo "  Blood Notch: not running"
    pkill -f "${BIN_DIR}/blood_search_ui --watch-clip" 2>/dev/null && echo "  Blood Clipboard Watcher: stopped" || echo "  Blood Clipboard Watcher: not running"
    ;;
  restart)
    "$0" stop
    sleep 1
    "$0" start
    ;;
  status)
    is_running "${BIN_DIR}/blood_notch_ui" && echo "Blood Notch: running" || echo "Blood Notch: stopped"
    is_running "${BIN_DIR}/blood_search_ui --watch-clip" && echo "Blood Clipboard Watcher: running" || echo "Blood Clipboard Watcher: stopped"
    ;;
  -h|--help)
    usage
    ;;
  *)
    usage >&2
    exit 1
    ;;
esac
