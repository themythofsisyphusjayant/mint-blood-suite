#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="${HOME}/.blood/bin:${PATH}"

echo "==> Checking Blood workspace"
cd "$REPO_DIR"
blood check
blood test
blood lint

echo "==> Checking shell scripts"
bash -n mint-xfce/install.sh mint-xfce/keybindings.sh mint-xfce/start.sh mint-xfce/theme.sh mint-xfce/voice_dictate.sh mint-xfce/uninstall.sh mint-xfce/verify.sh packaging/build-deb.sh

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
python3 -m py_compile ui/blood_notch_ui.py ui/blood_search_ui.py ui/blood_windows_ui.py ui/blood_browser_ui.py ui/blood_settings_ui.py

echo "==> Smoke testing all 5 compiled Blood binaries"
./build/blood_ctl theme list
./build/blood_ctl doctor | head -c 220; echo
./build/blood_search calc "100 usd in inr"
./build/blood_search calc "2048 mb to gb"
./build/blood_search calc "3pm pst in ist"
./build/blood_search query "emoji:fire"
./build/blood_windows monitors
./build/blood_windows rules | head -c 200; echo
./build/blood_browser palette "dark" | head -c 200; echo
./build/blood_browser suggest "blood"
./build/blood_browser export-bookmarks | head -n 3
./build/blood_notch snapshot
./build/blood_notch pill

echo "==> All checks passed!"
