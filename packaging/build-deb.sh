#!/usr/bin/env bash
set -euo pipefail

# Build a Debian/Linux Mint package for mint-blood-suite.
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-1.2.0}"
ARCH="amd64"
PKG_NAME="mint-blood-suite"
STAGE="${REPO_DIR}/dist/${PKG_NAME}_${VERSION}_${ARCH}"

rm -rf "$STAGE"
mkdir -p \
  "${STAGE}/DEBIAN" \
  "${STAGE}/usr/local/bin" \
  "${STAGE}/usr/share/applications" \
  "${STAGE}/etc/xdg/autostart" \
  "${STAGE}/usr/share/mint-blood-suite/config" \
  "${STAGE}/usr/share/mint-blood-suite/theme" \
  "${STAGE}/usr/share/doc/${PKG_NAME}"

# Copy all 6 native Blood binaries.
for b in blood_ctl blood_search blood_windows blood_browser blood_notch blood_ui; do
  install -m 0755 "${REPO_DIR}/build/${b}" "${STAGE}/usr/local/bin/${b}"
done

# Copy UI bridges & helper launchers.
install -m 0755 "${REPO_DIR}/ui/blood_notch_ui.py"    "${STAGE}/usr/local/bin/blood_notch_ui"
install -m 0755 "${REPO_DIR}/ui/blood_search_ui.py"   "${STAGE}/usr/local/bin/blood_search_ui"
install -m 0755 "${REPO_DIR}/ui/blood_windows_ui.py"  "${STAGE}/usr/local/bin/blood_windows_ui"
install -m 0755 "${REPO_DIR}/ui/blood_browser_ui.py"  "${STAGE}/usr/local/bin/blood_browser_ui"
install -m 0755 "${REPO_DIR}/ui/blood_settings_ui.py" "${STAGE}/usr/local/bin/blood-settings"
install -m 0755 "${REPO_DIR}/mint-xfce/start.sh"         "${STAGE}/usr/local/bin/blood-start"
install -m 0755 "${REPO_DIR}/mint-xfce/theme.sh"         "${STAGE}/usr/local/bin/blood-theme"
install -m 0755 "${REPO_DIR}/mint-xfce/voice_dictate.sh" "${STAGE}/usr/local/bin/blood-voice"
install -m 0755 "${REPO_DIR}/mint-xfce/keybindings.sh"   "${STAGE}/usr/local/bin/blood-keybindings"

# Install system-wide desktop & autostart templates targeting /usr/local/bin.
for f in "${REPO_DIR}/mint-xfce/desktop/"*.desktop; do
  sed "s|@BIN_DIR@|/usr/local/bin|g" "$f" > "${STAGE}/usr/share/applications/$(basename "$f")"
done
for f in "${REPO_DIR}/mint-xfce/autostart/"*.desktop; do
  sed "s|@BIN_DIR@|/usr/local/bin|g" "$f" > "${STAGE}/etc/xdg/autostart/$(basename "$f")"
done

cp "${REPO_DIR}/config/config.json" "${STAGE}/usr/share/mint-blood-suite/config/config.json"
cp "${REPO_DIR}/mint-xfce/theme/gtk-blood.css" "${STAGE}/usr/share/mint-blood-suite/theme/gtk-blood.css"
cp "${REPO_DIR}/README.md" "${REPO_DIR}/SETUP_GUIDE.md" "${REPO_DIR}/SECURITY_NOTE.md" "${REPO_DIR}/LICENSE" "${STAGE}/usr/share/doc/${PKG_NAME}/"

cat > "${STAGE}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Maintainer: themythofsisyphusjayant <themythofsisyphusjayant@users.noreply.github.com>
Depends: libgtk-3-0 | libgtk-3-0t64, python3, python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1 | gir1.2-webkit2-4.0, wmctrl, xdotool, x11-xserver-utils, playerctl, libnotify-bin
Recommends: xfce4-settings, dbus-x11, keepassxc
Description: Blood-powered desktop suite for Linux Mint Xfce
 Native Blood 0.0.28 engines (blood_ctl, blood_search, blood_windows,
 blood_browser, blood_notch, and native GTK3 FFI shell blood_ui) paired with
 lightweight GTK3/WebKit2GTK overlays for Linux Mint Xfce (X11 + Xfwm4).
EOF

chmod 0755 "${STAGE}/DEBIAN"
OUT_DEB="${REPO_DIR}/dist/${PKG_NAME}_${VERSION}_${ARCH}.deb"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT_DEB"
echo "Built package: ${OUT_DEB}"
ls -lh "$OUT_DEB"
