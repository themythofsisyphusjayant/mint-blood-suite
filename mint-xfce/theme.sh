#!/usr/bin/env bash
set -euo pipefail
# Thin wrapper delegating directly to the native Blood `blood_ctl` binary.
BIN_DIR="${HOME}/.local/bin"
REPO_BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/build/blood_ctl"
CTL="${BIN_DIR}/blood_ctl"
[ -x "$CTL" ] || CTL="$REPO_BIN"

arg="${1:-list}"
case "$arg" in
  list|-h|--help) exec "$CTL" theme list ;;
  *) exec "$CTL" theme set "$arg" ;;
esac
