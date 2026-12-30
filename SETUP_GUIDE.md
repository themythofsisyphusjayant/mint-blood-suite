# Complete Setup Guide — Linux Mint Xfce

This guide walks you from a fresh **Linux Mint 21.x or 22.x (Xfce Edition)** install to a fully configured **`mint-blood-suite`** desktop running native **Blood `0.0.28`** binaries.

---

## Table of Contents

1. [System Requirements](#1-system-requirements)
2. [Option A — Automated Install (Recommended)](#2-option-a--automated-install-recommended)
3. [Option B — Manual Step-by-Step Install](#3-option-b--manual-step-by-step-install)
4. [Recommended Linux Mint Xfce Desktop Setup](#4-recommended-linux-mint-xfce-desktop-setup)
5. [Using Each Component & CLI Reference](#5-using-each-component--cli-reference)
6. [Configuration & Data Files](#6-configuration--data-files)
7. [Password Manager Setup (Recommended)](#7-password-manager-setup-recommended)
8. [Verification & Updating](#8-verification--updating)
9. [Troubleshooting](#9-troubleshooting)
10. [Optional: Native Blood GPU UI (Switchblade / `pkg/ui`)](#10-optional-native-blood-gpu-ui-switchblade--pkgui)
11. [Uninstalling](#11-uninstalling)

---

## 1. System Requirements

| Requirement | Supported | Check Command |
|---|---|---|
| OS | Linux Mint **21.x** (Ubuntu 22.04) or **22.x** (Ubuntu 24.04), **Xfce** desktop (X11) | `cat /etc/os-release` |
| Architecture | `x86_64` (or `aarch64` / arm64) | `uname -m` |
| glibc | `2.27+` (Mint 21 has `2.35`, Mint 22 has `2.39`) | `ldd --version \| head -n 1` |
| CPU | Intel Haswell / AMD Zen or newer (`AVX2`) — see [older CPUs](#older-cpu-without-avx2) | `grep -m1 -o avx2 /proc/cpuinfo` |
| C compiler | `clang` 16+ (installed automatically by `install.sh`) | `clang --version` |
| Python + GI | Python 3.10+ (`python3-gi`, `gir1.2-gtk-3.0`, `gir1.2-webkit2-4.1` or `4.0`) | `python3 --version` |
| Disk space | ~250 MB (Blood toolchain + build cache + ~2.2 MB binaries) | `df -h ~` |

---

## 2. Option A — Automated Install (Recommended)

```bash
git clone https://github.com/themythofsisyphusjayant/mint-blood-suite.git
cd mint-blood-suite
chmod +x mint-xfce/*.sh ui/*.py
./mint-xfce/install.sh
```

What `install.sh` does:
1. Installs apt dependencies (`clang`, `curl`, `python3`, `python3-gi`, `gir1.2-gtk-3.0`, `gir1.2-webkit2-4.1` falling back to `4.0` on Mint 21, `wmctrl`, `xdotool`, `x11-xserver-utils`, `playerctl`, `libnotify-bin`, `xfce4-settings`).
2. Installs **Blood `0.0.28`** into `~/.blood/bin` (if not already present).
3. Runs `blood check`, `blood test` (29 unit tests), and builds all 4 native binaries into `build/`.
4. Installs the 4 Blood binaries and 4 UI launchers into `~/.local/bin/`:
   - `blood_search`, `blood_windows`, `blood_browser`, `blood_notch`
   - `blood_search_ui`, `blood_windows_ui`, `blood_browser_ui`, `blood_notch_ui`
5. Installs default config/blocklist templates, application menu entries (`~/.local/share/applications/`), autostart entries (`~/.config/autostart/`), and appends the subtle crimson accent rule to `~/.config/gtk-3.0/gtk.css` (without overwriting your existing styles).
6. Configures global Xfce keyboard shortcuts via `xfconf-query` (`mint-xfce/keybindings.sh`).

Installer flags:
- `--skip-apt` — skip `sudo apt-get` package installation
- `--skip-keybinds` — skip modifying Xfce keyboard shortcuts

### Ensure `~/.local/bin` and `~/.blood/bin` are on your `PATH`

Add these lines to `~/.bashrc` (and/or `~/.profile` so GUI launchers see them after login), then run `source ~/.bashrc`:

```bash
export PATH="$HOME/.local/bin:$HOME/.blood/bin:$PATH"
```

### Start detached now & auto-start on boot/login

Only **two** services stay running in the background: `blood_notch_ui` and `blood_search_ui --watch-clip` (`blood_search_ui`, `blood_windows_ui`, and `blood_browser_ui` open on demand via hotkeys).

Use the installed `blood-start` helper so they detach cleanly and survive closing the terminal:

```bash
blood-start          # start detached (skips if already running)
blood-start status   # check running status
blood-start restart  # restart both services
blood-start stop     # stop both services
```

Or launch manually with `setsid -f`:

```bash
setsid -f ~/.local/bin/blood_notch_ui </dev/null >/dev/null 2>&1
setsid -f ~/.local/bin/blood_search_ui --watch-clip </dev/null >/dev/null 2>&1
```

On future boots/logins, Xfce automatically starts both via `~/.config/autostart/blood-notch.desktop` and `~/.config/autostart/blood-clip-watcher.desktop`:
- **GUI check:** **Settings → Session and Startup → Application Autostart** (confirm **Blood Notch** and **Blood Clipboard Watcher** are checked).
- **Terminal check:** `grep Exec ~/.config/autostart/blood-*.desktop` (ensure `@BIN_DIR@` was replaced with your real `~/.local/bin` path).
- **Optional 2s compositor delay on slow boots:**
  ```bash
  sed -i "s|^Exec=\(.*\)|Exec=sh -c 'sleep 2 \&\& exec \1'|" ~/.config/autostart/blood-notch.desktop
  ```
- *(Note: GTK3/X11 overlays require an active Xfce session, so `~/.config/autostart/` is preferred over a system-level `systemd` unit or `graphical-session.target` user unit. With Mint auto-login enabled, they appear right after boot.)*

---

## 3. Option B — Manual Step-by-Step Install

Use this if you prefer to run each step yourself.

### Step 1: Install Linux Mint Xfce dependencies

On **Linux Mint 22.x (Xfce)**:
```bash
sudo apt-get update
sudo apt-get install -y \
  clang curl python3 python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 \
  wmctrl xdotool x11-xserver-utils playerctl libnotify-bin xfce4-settings
```

On **Linux Mint 21.x (Xfce)**, replace `gir1.2-webkit2-4.1` with `gir1.2-webkit2-4.0`.

### Step 2: Install Blood `0.0.28`

```bash
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

You should see `blood 0.0.28`.

### Step 3: Clone, verify, and compile all 4 native binaries

```bash
git clone https://github.com/themythofsisyphusjayant/mint-blood-suite.git
cd mint-blood-suite
blood check
blood test
mkdir -p build ~/.local/bin
blood build blood_search.main  -o build/blood_search
blood build blood_windows.main -o build/blood_windows
blood build blood_browser.main -o build/blood_browser
blood build blood_notch.main   -o build/blood_notch
```

### Step 4: Install executables to `~/.local/bin`

```bash
install -m 0755 build/blood_search build/blood_windows build/blood_browser build/blood_notch ~/.local/bin/
install -m 0755 ui/blood_notch_ui.py   ~/.local/bin/blood_notch_ui
install -m 0755 ui/blood_search_ui.py  ~/.local/bin/blood_search_ui
install -m 0755 ui/blood_windows_ui.py ~/.local/bin/blood_windows_ui
install -m 0755 ui/blood_browser_ui.py ~/.local/bin/blood_browser_ui
```

### Step 5: Install config templates, `.desktop` files, and autostart

```bash
mkdir -p ~/.config/mint-blood-suite ~/.local/share/mint-blood-suite \
         ~/.config/autostart ~/.local/share/applications

cp -n config/config.json ~/.config/mint-blood-suite/config.json
touch ~/.config/mint-blood-suite/blocklist.txt

for f in mint-xfce/desktop/*.desktop; do
  sed "s|@BIN_DIR@|${HOME}/.local/bin|g" "$f" > ~/.local/share/applications/"$(basename "$f")"
done

for f in mint-xfce/autostart/*.desktop; do
  sed "s|@BIN_DIR@|${HOME}/.local/bin|g" "$f" > ~/.config/autostart/"$(basename "$f")"
done
```

### Step 6: Configure Xfce keyboard shortcuts

Run this inside your active Xfce desktop session:

```bash
chmod +x mint-xfce/keybindings.sh
./mint-xfce/keybindings.sh
```

---

## 4. Recommended Linux Mint Xfce Desktop Setup

For the cleanest visual match with the Dynamic Notch & floating glass launcher:

1. **Enable Compositing** (required for rounded transparent windows):
   - Open **Settings → Window Manager Tweaks → Compositor**
   - Check **Enable display compositing**
   - Optionally disable **Show shadows under dock windows** so the top-center Notch sits flush against the screen edge.
2. **Move the Xfce Panel to the bottom (or auto-hide it)**:
   - Right-click the Xfce panel → **Panel → Panel Preferences**
   - Unlock the panel and move it to the bottom edge (or set **Automatically hide the panel: Intelligently**).
   - That keeps the top-center **Blood Notch** unobstructed and matches `top_strut = 42` used by `blood_windows`.
3. **Free up `Alt + Space` in Xfwm4** (if Xfce still opens the window menu on `Alt+Space`):
   - Open **Settings → Window Manager → Keyboard**
   - Find **Window operations menu** (`Alt+Space`) and click **Clear**.
   - Now `Alt + Space` opens **Blood Search** cleanly every time.
4. **Pick a dark Mint theme**:
   - **Settings → Appearance → Mint-Y-Dark-Red** (matches the `#e74c3c` Blood crimson accent).
   - **Settings → Window Manager → Mint-Y-Dark**.
5. **Ensure `~/.config/gtk-3.0/gtk.css` applies**:
   - Log out and back in once (or run `xfce4-panel -r`).

---

## 5. Using Each Component & CLI Reference

### A. Blood Search (`blood_search` / `Alt + Space`)

- **Apps:** type any app name (`fire`, `term`, `thunar`) — scans `~/.local/share/applications`, `/usr/local/share/applications`, and `/usr/share/applications`.
- **Calculator & quick answers:** `20% off 150`, `25% of 200`, `(12 + 8) * 3 / 2`, `=2^10`. Press `Enter` to copy the result.
- **Unit conversions:** `72 F to C`, `22 C to F`, `10 km to mi`, `5 mi to km`, `70 kg to lb`, `154 lb to kg`.
- **Clipboard history:** prefix with `clip:` or `cb:` (e.g. `clip: blood`). Password manager apps (`keepass`, `bitwarden`, `1password`, `gnome-keyring`) are skipped automatically.
- **Commands:** type `tile`, `notch`, `browser`, `lock`, `reload`, `suspend`, or `settings`.
- **Files:** any query of 2+ characters also searches top-level files in `~/Desktop`, `~/Documents`, and `~/Downloads`.

Direct CLI examples:
```bash
blood_search query "firefox"
blood_search calc "20% off 150"
blood_search apps
blood_search commands
blood_search files "notes"
blood_search clip-add "hello world" "terminal"
blood_search clip-list "hello"
blood_search clip-clear
```

### B. Blood Windows (`blood_windows` / `Super + W`)

- Open the visual HUD with `Super + W` (snap grid + open window list).
- Snap active window with `Super + Left / Right / Up / Down`.
- Auto-tile all open user windows on the current workspace:
  - `Super + Shift + T` → `master-stack` (55% master left, stacked right)
  - `Super + Shift + G` → `grid`
  - `Super + Shift + C` → `columns`

Direct CLI examples:
```bash
blood_windows list
blood_windows zones
blood_windows rect left 1920x1080
blood_windows snap top-right
blood_windows snap left-third 0x02a00007
blood_windows tile master-stack
blood_windows focus 0x02a00007
blood_windows next
blood_windows prev
```

Supported zones: `left`, `right`, `top`, `bottom`, `top-left` (`tl`), `top-right` (`tr`), `bottom-left` (`bl`), `bottom-right` (`br`), `left-third` (`t1`), `center-third` (`t2`), `right-third` (`t3`), `two-thirds-left` (`23l`), `two-thirds-right` (`23r`), `max` (`full`), `center`.

### C. Blood Browser (`blood_browser` / `Super + B`)

- Omnibar bangs:
  - `!gh <query>` → GitHub search
  - `!yt <query>` → YouTube search
  - `!wiki <query>` → Wikipedia search
  - `!mint <query>` → Linux Mint forums search
  - `!blood <query>` → GitHub Blood-language search
- Ad & tracker blocker includes 26 built-in domains and loads custom rules from `~/.config/mint-blood-suite/blocklist.txt` (plain domain or EasyList `||domain.com^` format). Rules are enforced via WebKit2 `UserContentFilterStore` and navigation policy checks.

Direct CLI examples:
```bash
blood_browser resolve "!gh anomalyco/blood"
blood_browser check-url "https://pagead2.googlesyndication.com/pagead/js"
blood_browser rules
blood_browser bookmarks
blood_browser bookmark-add "https://blood-lang.org" "Blood Lang"
blood_browser bookmark-rm "https://blood-lang.org"
blood_browser history "blood"
blood_browser history-add "https://blood-lang.org" "Blood Lang"
blood_browser history-clear
blood_browser stats
```

### D. Blood Notch (`blood_notch` / `Super + N`)

- Click the top-center pill or press `Super + N` to expand/collapse.
- Displays live clock, CPU %, RAM %, battery (or `AC` on desktops), MPRIS media controls (`prev` / `play-pause` / `next` via `playerctl`), quick-launch buttons (`Search`, `Tile`, `Browser`, `Clear`), and up to 4 recent notifications.

Direct CLI examples:
```bash
blood_notch snapshot
blood_notch pill
blood_notch media play-pause
blood_notch media next
blood_notch media prev
blood_notch notify-add "Build" "Finished compiling release binary"
blood_notch notify-clear
```

---

## 6. Configuration & Data Files

| Path | Purpose |
|---|---|
| `~/.config/mint-blood-suite/config.json` | Installed default theme/settings template (currently visual colors and struts are compiled/defined directly in `ui/*.py` and `apps/blood_windows/src/tiler.blood`) |
| `~/.config/mint-blood-suite/blocklist.txt` | Custom ad/tracker domains for `blood_browser` (one domain per line, or `\|\|domain.com^`) |
| `~/.config/gtk-3.0/gtk.css` | Xfce panel crimson accent snippet (`mint-xfce/theme/gtk-blood.css`) |
| `~/.config/autostart/blood-notch.desktop` | Launches `blood_notch_ui` on Xfce login |
| `~/.config/autostart/blood-clip-watcher.desktop` | Launches `blood_search_ui --watch-clip` on Xfce login |
| `~/.local/share/mint-blood-suite/clipboard.json` | Saved clipboard history |
| `~/.local/share/mint-blood-suite/bookmarks.json` | Saved browser bookmarks |
| `~/.local/share/mint-blood-suite/history.json` | Saved browser history (up to 200 entries) |
| `~/.local/share/mint-blood-suite/notifications.json` | Notch notification queue (up to 8 entries) |
| `~/.local/share/mint-blood-suite/cpu_prev.json` | Previous `/proc/stat` sample for CPU delta |
| `~/.cache/mint-blood-suite/adblock/` | Compiled WebKit2 content filter cache |
| `~/.cache/mint-blood-suite/notch.pid` | PID file used by `blood_notch_ui --toggle` (`SIGUSR1`) |

---

## 7. Password Manager Setup (Recommended)

A custom Blood password manager is **intentionally omitted** because Blood is early pre-alpha with unaudited cryptography (see [SECURITY_NOTE.md](SECURITY_NOTE.md)).

Install an audited password manager on Linux Mint Xfce:
```bash
sudo apt-get install -y keepassxc
```
Or install **Bitwarden** from https://bitwarden.com/download/.

---

## 8. Verification & Updating

### Run the full test & smoke-test suite

```bash
cd mint-blood-suite
./mint-xfce/verify.sh
```

This runs:
- `blood check` across all 5 packages
- `blood test` (29 unit tests)
- `bash -n` on all shell scripts
- `python3 -m py_compile` on all UI bridges
- Live smoke tests of all 4 compiled Blood binaries

### Update to the latest version

```bash
cd mint-blood-suite
git pull origin main
./mint-xfce/install.sh --skip-apt
```

---

## 9. Troubleshooting

### `blood: command not found`
Add `~/.blood/bin` to your `PATH` and reload your shell:
```bash
export PATH="$HOME/.blood/bin:$PATH"
```

### Older CPU without `AVX2`
If a compiled binary crashes immediately with `Illegal instruction`, rebuild with the generic CPU target:
```bash
BLOOD_CPU=generic ./mint-xfce/install.sh --skip-apt
```

### Black corners / opaque background around the Notch or Search popup
Enable Xfwm4 compositing: **Settings → Window Manager Tweaks → Compositor → Enable display compositing**.

### `Alt + Space` opens the window menu instead of Blood Search
Clear Xfwm4's default binding in **Settings → Window Manager → Keyboard → Window operations menu**, then re-run `./mint-xfce/keybindings.sh`.

### Notch says `MPRIS idle` while music is playing
Verify `playerctl` sees your player:
```bash
playerctl -l
playerctl metadata --format '{{status}} - {{artist}} - {{title}}'
```
Browser tabs (YouTube/Spotify Web) and desktop players (Rhythmbox, VLC, Spotify) must expose MPRIS/D-Bus.

### `blood_windows` doesn't resize or snap a window
- Confirm `wmctrl`, `xdotool`, and `xrandr` are installed and you're on an **X11** Xfce session (not Wayland).
- Some apps enforce a minimum window width (e.g., certain settings dialogs) or ignore geometry hints while fullscreen.

### `Super + N` spawns a second Notch instead of toggling
Check that `~/.cache/mint-blood-suite/notch.pid` matches the running process:
```bash
pkill -f blood_notch_ui
nohup ~/.local/bin/blood_notch_ui >/dev/null 2>&1 &
```

### `WebKit2` version error when starting `blood_browser_ui`
Install the matching introspection package:
- Mint 22.x: `sudo apt-get install -y gir1.2-webkit2-4.1`
- Mint 21.x: `sudo apt-get install -y gir1.2-webkit2-4.0`

---

## 10. Optional: Native Blood GPU UI (Switchblade / `pkg/ui`)

If you also want to experiment with Blood's GPU-rendered desktop UI (for example [`anomalyco/switchblade`](https://github.com/anomalyco/switchblade)), `anomalyco/blood` documents these extra Linux requirements:
- **Clang 19+**
- A working **Vulkan** driver
- **`wgpu-native` v29** installed in `/usr/local`
- Development packages for **Wayland**, **XCB**, **xkbcommon**, **FreeType**, **HarfBuzz**, and **Fontconfig**

Those are **not** required for `mint-blood-suite` itself.

---

## 11. Uninstalling

```bash
cd mint-blood-suite
./mint-xfce/uninstall.sh
```

This removes:
- Binaries & UI launchers from `~/.local/bin/`
- Autostart entries from `~/.config/autostart/`
- App menu entries from `~/.local/share/applications/`
- Custom `xfconf-query` shortcuts added by `keybindings.sh`

Your config and data under `~/.config/mint-blood-suite/` and `~/.local/share/mint-blood-suite/` are preserved. Delete those directories manually if you want a complete wipe.
