#!/usr/bin/env bash
set -euo pipefail

# Installer for mint-blood-suite on Linux Mint Xfce (21.x / 22.x, X11 + Xfwm4 + GTK3)
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="${HOME}/.local/bin"
CONFIG_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/mint-blood-suite"
DATA_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}/mint-blood-suite"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/autostart"
APPS_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}/applications"

SKIP_APT=0
SKIP_KEYBINDS=0
for arg in "$@"; do
  case "$arg" in
    --skip-apt) SKIP_APT=1 ;;
    --skip-keybinds) SKIP_KEYBINDS=1 ;;
    -h|--help)
      echo "Usage: ./mint-xfce/install.sh [--skip-apt] [--skip-keybinds]"
      exit 0
      ;;
  esac
done

echo "==> [1/6] Installing Linux Mint Xfce runtime dependencies"
if [ "$SKIP_APT" -eq 0 ]; then
  if command -v apt-get >/dev/null 2>&1; then
    WEBKIT_PKG="gir1.2-webkit2-4.1"
    if ! apt-cache show "$WEBKIT_PKG" >/dev/null 2>&1; then
      WEBKIT_PKG="gir1.2-webkit2-4.0"
    fi
    sudo apt-get update
    sudo apt-get install -y \
      clang \
      pkg-config \
      libgtk-3-dev \
      curl \
      python3 \
      python3-gi \
      gir1.2-gtk-3.0 \
      "$WEBKIT_PKG" \
      wmctrl \
      xdotool \
      x11-xserver-utils \
      playerctl \
      libnotify-bin \
      xfce4-settings
  else
    echo "Warning: apt-get not found; ensure GTK3, libgtk-3-dev, pkg-config, WebKit2GTK, wmctrl, xdotool, playerctl, clang are installed."
  fi
fi

echo "==> [2/6] Checking Blood 0.0.28 toolchain"
export PATH="${HOME}/.blood/bin:${PATH}"
if ! command -v blood >/dev/null 2>&1; then
  curl -fsSL https://blood-lang.org/install.sh | sh
  export PATH="${HOME}/.blood/bin:${PATH}"
fi
blood --version

echo "==> [3/6] Building native Blood binaries"
cd "$REPO_DIR"
mkdir -p build "$BIN_DIR" "$CONFIG_DIR" "$DATA_DIR" "$AUTOSTART_DIR" "$APPS_DIR"
blood check
blood test
blood build blood_ctl.main     -o build/blood_ctl
blood build blood_search.main  -o build/blood_search
blood build blood_windows.main -o build/blood_windows
blood build blood_browser.main -o build/blood_browser
blood build blood_notch.main   -o build/blood_notch
blood build blood_ui.main      -o build/blood_ui

echo "==> [4/6] Installing binaries & GTK3/WebKit2GTK UI bridges into ${BIN_DIR}"
install -m 0755 build/blood_ctl     "${BIN_DIR}/blood_ctl"
install -m 0755 build/blood_search  "${BIN_DIR}/blood_search"
install -m 0755 build/blood_windows "${BIN_DIR}/blood_windows"
install -m 0755 build/blood_browser "${BIN_DIR}/blood_browser"
install -m 0755 build/blood_notch   "${BIN_DIR}/blood_notch"
install -m 0755 build/blood_ui      "${BIN_DIR}/blood_ui"

install -m 0755 ui/blood_notch_ui.py    "${BIN_DIR}/blood_notch_ui"
install -m 0755 ui/blood_search_ui.py   "${BIN_DIR}/blood_search_ui"
install -m 0755 ui/blood_windows_ui.py  "${BIN_DIR}/blood_windows_ui"
install -m 0755 ui/blood_browser_ui.py  "${BIN_DIR}/blood_browser_ui"
install -m 0755 ui/blood_settings_ui.py "${BIN_DIR}/blood-settings"
install -m 0755 mint-xfce/start.sh        "${BIN_DIR}/blood-start"
install -m 0755 mint-xfce/theme.sh        "${BIN_DIR}/blood-theme"
install -m 0755 mint-xfce/voice_dictate.sh "${BIN_DIR}/blood-voice"
mkdir -p "${CONFIG_DIR}/extensions"

if [ ! -f "${CONFIG_DIR}/config.json" ]; then
  cp "${REPO_DIR}/config/config.json" "${CONFIG_DIR}/config.json"
fi
if [ ! -f "${CONFIG_DIR}/blocklist.txt" ]; then
  cat > "${CONFIG_DIR}/blocklist.txt" <<'EOF'
# Custom ad/tracker domains for blood_browser (one domain per line, or EasyList ||domain^)
# Example:
# ||metrics.example.com^
EOF
fi

echo "==> [5/6] Installing desktop entries & autostart entries"
for f in "${REPO_DIR}/mint-xfce/desktop/"*.desktop; do
  sed "s|@BIN_DIR@|${BIN_DIR}|g" "$f" > "${APPS_DIR}/$(basename "$f")"
done
for f in "${REPO_DIR}/mint-xfce/autostart/"*.desktop; do
  sed "s|@BIN_DIR@|${BIN_DIR}|g" "$f" > "${AUTOSTART_DIR}/$(basename "$f")"
done

# Append GTK3 Blood theme hint without overwriting existing gtk.css
GTK_CSS="${XDG_CONFIG_HOME:-${HOME}/.config}/gtk-3.0/gtk.css"
mkdir -p "$(dirname "$GTK_CSS")"
if [ ! -f "$GTK_CSS" ] || ! grep -q "mint-blood-suite" "$GTK_CSS"; then
  echo "" >> "$GTK_CSS"
  cat "${REPO_DIR}/mint-xfce/theme/gtk-blood.css" >> "$GTK_CSS"
fi

echo "==> [6/6] Configuring Xfce keyboard shortcuts"
if [ "$SKIP_KEYBINDS" -eq 0 ]; then
  "${REPO_DIR}/mint-xfce/keybindings.sh" || echo "Note: xfconf-query skipped (run ./mint-xfce/keybindings.sh inside an active Xfce session)."
fi

echo ""
echo "Done! Make sure ${BIN_DIR} is on your PATH, then log out/in (or run):"
echo "  ${BIN_DIR}/blood-start"
echo ""
echo "Autostart entries are enabled in ${AUTOSTART_DIR}."
echo "Security note: No custom password manager is included (matching the video — Blood is pre-alpha with unaudited crypto)."
echo "Use KeePassXC (sudo apt install keepassxc) or Bitwarden instead."
