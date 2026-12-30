#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="${HOME}/.blood/bin:${PATH}"

echo "==> Checking Blood workspace"
cd "$REPO_DIR"
blood check
blood test

echo "==> Checking shell scripts"
bash -n mint-xfce/install.sh mint-xfce/keybindings.sh mint-xfce/start.sh mint-xfce/uninstall.sh mint-xfce/verify.sh

echo "==> Checking .desktop and autostart templates"
for f in mint-xfce/autostart/*.desktop mint-xfce/desktop/*.desktop; do
  grep -q '^\[Desktop Entry\]$' "$f"
  grep -q '^Exec=@BIN_DIR@/' "$f"
done
for f in mint-xfce/autostart/*.desktop; do
  grep -q '^OnlyShowIn=XFCE;$' "$f"
  grep -q '^X-GNOME-Autostart-enabled=true$' "$f"
done
echo "  .desktop & autostart entries ok"

echo "==> Checking Python UI bridges"
python3 -m py_compile ui/blood_notch_ui.py ui/blood_search_ui.py ui/blood_windows_ui.py ui/blood_browser_ui.py

echo "==> Smoke testing compiled binaries"
./build/blood_search calc "20% off 150"
./build/blood_search query "tile" | head -c 220; echo
./build/blood_windows rect left 1920x1080
./build/blood_windows zones
./build/blood_browser resolve "!gh anomalyco/blood"
./build/blood_browser check-url "https://pagead2.googlesyndication.com/pagead/js"
./build/blood_notch snapshot
./build/blood_notch pill

echo "==> All checks passed!"
