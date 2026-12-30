#!/usr/bin/env bash
set -euo pipefail
# Thin wrapper delegating directly to the native Blood `blood_ctl` binary.
BIN_DIR="${HOME}/.local/bin"
REPO_BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/build/blood_ctl"
CTL="${BIN_DIR}/blood_ctl"
[ -x "$CTL" ] || CTL="$REPO_BIN"

cmd="${1:-start}"
case "$cmd" in
  start|stop|restart|status) exec "$CTL" "$cmd" "${@:2}" ;;
  -h|--help) exec "$CTL" ;;
  *) exec "$CTL" "$@" ;;
esac
