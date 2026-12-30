#!/usr/bin/env bash
set -euo pipefail

# Configure Xfce global shortcuts for mint-blood-suite via xfconf-query.
BIN_DIR="${HOME}/.local/bin"

if ! command -v xfconf-query >/dev/null 2>&1; then
  echo "xfconf-query not found; skipping Xfce keybinding setup."
  exit 1
fi

set_bind() {
  local key="$1"
  local cmd="$2"
  local prop="/commands/custom/${key}"
  xfconf-query -c xfce4-keyboard-shortcuts -p "$prop" -n -t string -s "$cmd"
  echo "  Bound ${key} -> ${cmd}"
}

echo "Configuring Xfce keyboard shortcuts..."
set_bind "<Alt>space"              "${BIN_DIR}/blood_search_ui"
set_bind "<Super>b"                "${BIN_DIR}/blood_browser_ui"
set_bind "<Super>n"                "${BIN_DIR}/blood_notch_ui --toggle"
set_bind "<Super>w"                "${BIN_DIR}/blood_windows_ui"
set_bind "<Super>Left"             "${BIN_DIR}/blood_windows snap left"
set_bind "<Super>Right"            "${BIN_DIR}/blood_windows snap right"
set_bind "<Super>Up"               "${BIN_DIR}/blood_windows snap max"
set_bind "<Super>Down"             "${BIN_DIR}/blood_windows snap center"
set_bind "<Super><Shift>t"         "${BIN_DIR}/blood_windows tile master-stack"
set_bind "<Super><Shift>g"         "${BIN_DIR}/blood_windows tile grid"
set_bind "<Super><Shift>c"         "${BIN_DIR}/blood_windows tile columns"
set_bind "<Super>bracketleft"      "${BIN_DIR}/blood_windows ratio-dec"
set_bind "<Super>bracketright"     "${BIN_DIR}/blood_windows ratio-inc"
set_bind "<Super>v"                "${BIN_DIR}/blood-voice toggle"

echo "Keyboard shortcuts updated. Tip: set Xfwm4 panel to bottom or enable compositing (Settings -> Window Manager Tweaks -> Compositor) for smooth rounded glass transparency."
