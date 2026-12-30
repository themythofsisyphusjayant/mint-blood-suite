#!/usr/bin/env bash
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/autostart"
APPS_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}/applications"

echo "Removing mint-blood-suite binaries..."
rm -f \
  "${BIN_DIR}/blood_ctl" "${BIN_DIR}/blood_ui" \
  "${BIN_DIR}/blood_search" "${BIN_DIR}/blood_windows" \
  "${BIN_DIR}/blood_browser" "${BIN_DIR}/blood_notch" \
  "${BIN_DIR}/blood_search_ui" "${BIN_DIR}/blood_windows_ui" \
  "${BIN_DIR}/blood_browser_ui" "${BIN_DIR}/blood_notch_ui" \
  "${BIN_DIR}/blood-settings" \
  "${BIN_DIR}/blood-start" "${BIN_DIR}/blood-theme" "${BIN_DIR}/blood-voice"

echo "Removing autostart & application entries..."
rm -f \
  "${AUTOSTART_DIR}/blood-notch.desktop" \
  "${AUTOSTART_DIR}/blood-clip-watcher.desktop" \
  "${APPS_DIR}/blood-browser.desktop" \
  "${APPS_DIR}/blood-search.desktop" \
  "${APPS_DIR}/blood-windows.desktop" \
  "${APPS_DIR}/blood-notch.desktop" \
  "${APPS_DIR}/blood-settings.desktop"

if command -v xfconf-query >/dev/null 2>&1; then
  for key in "<Alt>space" "<Super>b" "<Super>n" "<Super>w" "<Super>Left" "<Super>Right" "<Super>Up" "<Super>Down" "<Super><Shift>t" "<Super><Shift>g" "<Super><Shift>c"; do
    xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/${key}" -r >/dev/null 2>&1 || true
  done
fi

echo "Uninstalled. User data/config kept at ~/.config/mint-blood-suite and ~/.local/share/mint-blood-suite."
