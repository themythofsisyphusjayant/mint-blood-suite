# Complete Setup Guide — Linux Mint Xfce (v1.2)

Step-by-step setup for **`mint-blood-suite` v1.2** on **Linux Mint 21.x or 22.x (Xfce Edition)**.

---

## 1. System Requirements

| Requirement | Supported | Check |
|---|---|---|
| OS | Linux Mint **21.x** (22.04) or **22.x** (24.04), **Xfce** (X11) | `cat /etc/os-release` |
| Architecture | `x86_64` (AVX2 recommended; use `BLOOD_CPU=generic` for older CPUs) | `uname -m` |
| glibc | `2.27+` | `ldd --version \| head -n 1` |
| Runtime | `python3-gi`, `gir1.2-gtk-3.0`, `gir1.2-webkit2-4.1` (or `4.0` on Mint 21), `wmctrl`, `xdotool`, `x11-xserver-utils`, `playerctl`, `libnotify-bin` | auto-installed |
| Build-only | `clang` 16+, Blood `0.0.28`, `dpkg-dev` (for `.deb`) | `blood --version` |

---

## 2. Option A — Install Prebuilt `.deb` (Easiest, No Compiling)

1. Download `mint-blood-suite_1.2.0_amd64.deb` from GitHub Actions artifacts or a tagged GitHub Release.
2. Install it (automatically pulls Mint apt dependencies):
   ```bash
   sudo apt install ./mint-blood-suite_1.2.0_amd64.deb
   ```
3. Apply Xfce keyboard shortcuts and launch background services:
   ```bash
   blood-keybindings
   blood_ctl start
   ```

---

## 3. Option B — Automated Build & Install from Source

```bash
git clone https://github.com/themythofsisyphusjayant/mint-blood-suite.git
cd mint-blood-suite
chmod +x mint-xfce/*.sh ui/*.py packaging/*.sh
./mint-xfce/install.sh
```

Flags: `--skip-apt`, `--skip-keybinds`.

Add to `~/.bashrc` and `~/.profile`:
```bash
export PATH="$HOME/.local/bin:$HOME/.blood/bin:$PATH"
```

Start detached right away (survives closing the terminal):
```bash
blood_ctl start                # Notch + clipboard watcher + pre-warmed Search daemon
blood_ctl start --with-tiler   # also enables X11 auto-tiling daemon
blood_ctl status               # inspect live status (JSON)
blood_ctl doctor               # check binaries & system tools (JSON)
```

---

## 4. Recommended Linux Mint Xfce Settings

1. **Enable Compositing:** **Settings → Window Manager Tweaks → Compositor → Enable display compositing** (needed for rounded transparent Notch & Search windows).
2. **Move panel to bottom or auto-hide:** **Panel Preferences** → unlock & move to bottom so the top-center **Blood Notch** stays clean.
3. **Clear `Alt + Space` conflict:** **Settings → Window Manager → Keyboard → Window operations menu** → **Clear**.
4. **Match dark theme:** **Settings → Appearance → Mint-Y-Dark-Red** (or run `blood_ctl theme set <preset>`).
5. **Autostart on boot/login:** Check **Settings → Session and Startup → Application Autostart** for **Blood Notch** and **Blood Clipboard Watcher**.

---

## 5. Complete CLI Reference (All 5 Native Blood Binaries)

### `blood_ctl` (Control Plane — live `config.json` & `SIGUSR2` reload)
```bash
blood_ctl theme list
blood_ctl theme set <crimson|catppuccin|nord|emerald|gruvbox>
blood_ctl config show
blood_ctl config get windows.gap
blood_ctl config set windows.gap 14
blood_ctl config set browser.adblock_enabled false
blood_ctl signal <notch|search|browser|windows> <usr1|usr2|term>
blood_ctl start [--with-tiler]
blood_ctl stop
blood_ctl restart [--with-tiler]
blood_ctl status
blood_ctl doctor
```
*(Or open the visual control panel with **`blood-settings`**!)*

### `blood_search` (Launcher, Calculator, Currency, Timezones, IPC)
```bash
blood_search query "firefox"
blood_search serve                       # persistent stdin/stdout IPC server
blood_search calc "100 usd in inr"       # offline/cached FX currency converter
blood_search calc "2048 mb to gb"        # base-1024 data size converter
blood_search calc "3pm pst in ist"       # timezone converter (IST/PST/UTC/EST/...)
blood_search calc "0xff to dec"          # hex/bin/dec base converter
blood_search calc "20% off 150"          # percentage & math
blood_search fx-set inr 85.20            # update cached FX rate
blood_search fx-reset                    # restore default FX rates
blood_search emojis                      # or query "emoji:fire"
blood_search snippets                    # or query ";lgtm"
blood_search clip-list [query]           # or query "clip:text"
blood_search record-use "exec:firefox"   # frecency boost
```
In the UI (`blood_search_ui`), use **`--daemon`** + **`--toggle`** (`SIGUSR1`) for instant popup, and prefix **`w:`** to live-switch open windows.

### `blood_windows` (Multi-Monitor Xfwm4 Tiler & Rules)
```bash
blood_windows monitors                   # list all xrandr monitors (JSON)
blood_windows list                       # list open user windows (JSON)
blood_windows rules                      # list window rules (JSON)
blood_windows apply-rules                # move windows to assigned workspaces & snap zones
blood_windows snap <zone> [window-id]    # left/right/top/bottom/tl/tr/bl/br/t1/t2/t3/23l/23r/max/center
blood_windows tile [master-stack|grid|cols]
blood_windows ratio-inc | ratio-dec | ratio-set <25..80>
blood_windows focus <window-id> | next | prev
```

### `blood_browser` (Omnibar, Palette, Adblock, Sessions, Downloads)
```bash
blood_browser resolve "!blood notch"
blood_browser suggest "blood"
blood_browser palette "dark"             # Ctrl+K command palette backend
blood_browser check-url "https://pagead2.googlesyndication.com/pagead/js"
blood_browser update-blocklist [url]     # fetches StevenBlack/EasyList hosts into blocklist.txt
blood_browser bookmarks | bookmark-add <url> [title] | bookmark-rm <url>
blood_browser export-bookmarks [path]    # Netscape HTML bookmark export
blood_browser history [query] | history-add <url> [title] | history-clear
blood_browser session-save <url...> | session-load
blood_browser downloads-add <file> <url> [status] | downloads-list | downloads-clear
blood_browser stats
```

### `blood_notch` (Telemetry, Timer, Shelf, Controls, MPRIS)
```bash
blood_notch snapshot
blood_notch pill
blood_notch media <play-pause|next|prev>
blood_notch media-progress
blood_notch volume-get | volume-set <0..150>
blood_notch brightness-get | brightness-set <5..100>
blood_notch timer-start [minutes] | timer-stop | timer-status
blood_notch notify-add <app> <text> | notify-clear
blood_notch notify-parse <app> <summary> <body>
blood_notch shelf-add <path> | shelf-list | shelf-clear
```

---

## 6. Config & Data Paths

- `~/.config/mint-blood-suite/config.json` — live theme, gaps, struts, ratio, poll interval, home URL, adblock toggle
- `~/.config/mint-blood-suite/blocklist.txt` — custom domains (`||domain^` or `0.0.0.0 domain`)
- `~/.config/mint-blood-suite/window_rules.json` — custom floating/workspace/snap rules
- `~/.config/mint-blood-suite/snippets.json` — custom `;trigger` snippets
- `~/.config/mint-blood-suite/extensions/` — drop executable scripts here to appear in `blood_search`
- `~/.local/share/mint-blood-suite/` — `clipboard.json`, `frecency.json`, `fx_rates.json`, `bookmarks.json`, `history.json`, `session.json`, `downloads.json`, `windows_state.json`, `notifications.json`, `shelf.json`, `timer.json`, `blocked_count.txt`
- `~/.cache/mint-blood-suite/` — PID files (`notch.pid`, `search.pid`, `browser.pid`) and WebKit2 content filter cache

---

## 7. Building the `.deb` Locally & Troubleshooting

```bash
./mint-xfce/verify.sh
./packaging/build-deb.sh 1.2.0
```

- **Black box around Notch/Search:** enable Xfwm4 compositor (**Window Manager Tweaks → Compositor**).
- **Theme didn't update live:** check `blood_ctl status` and re-run `blood_ctl theme set <name>` (sends `SIGUSR2` to active PIDs).
- **Voice dictation (`Super+V`) says Whisper missing:** install `whisper-cli` (with `WHISPER_MODEL=~/.local/share/whisper/ggml-base.en.bin`) or `openai-whisper`, plus `pw-record` or `arecord`.
- **Non-AVX2 CPU:** rebuild with `BLOOD_CPU=generic ./mint-xfce/install.sh --skip-apt`.
- **Password manager:** install KeePassXC (`sudo apt install keepassxc`) or Bitwarden — see [SECURITY_NOTE.md](SECURITY_NOTE.md).

---

## 8. Uninstall

```bash
./mint-xfce/uninstall.sh
# Or if installed via .deb:
sudo apt remove mint-blood-suite
```
