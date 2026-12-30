# mint-blood-suite

[![CI](https://github.com/themythofsisyphusjayant/mint-blood-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/themythofsisyphusjayant/mint-blood-suite/actions/workflows/ci.yml)

A **Linux Mint Xfce (X11 + Xfwm4 + GTK3)** recreation of the **Blood (`blood-lang` 0.0.28)** desktop setup — upgraded into a daily-driver suite with live theming, persistent IPC, auto-tiling, D-Bus notifications, Pomodoro focus timer, blocklist updates, session restore, and optional offline voice dictation.

Four fast, native **Blood `0.0.28`** engines (pure `std`, zero external Blood dependencies, zero-warning `blood lint`) paired with lightweight **GTK3 / WebKit2GTK / X11 / Xfwm4** UI bridges designed specifically for Linux Mint Xfce.

> **New here?** Jump straight to the step-by-step **[SETUP_GUIDE.md](SETUP_GUIDE.md)**.

---

## What's Inside

| Component | Native Blood Engine | Xfce UI Bridge | Highlights |
|---|---|---|---|
| **Shared Core** | `apps/blood_core/` | — | Live `SuiteConfig` (`config.json`), 5 theme presets (`crimson`, `catppuccin`, `nord`, `emerald`, `gruvbox`), fuzzy scorer, `std.sys.Clock` epoch helper |
| **Search / Launcher** | `apps/blood_search/` | `ui/blood_search_ui.py` | Persistent `serve` IPC (no fork-per-keystroke), `.desktop` scanner, frecency ranking, math/units, **timezones** (`3pm pst in ist`), **bases** (`0xff to dec`, `42 to bin`), `clip:` clipboard history (skips password managers), `emoji:`, `;` snippets, `w:` window switcher, custom extensions dir |
| **Windows / Tiler** | `apps/blood_windows/` | `ui/blood_windows_ui.py` | Xfwm4 snap zones (halves, quarters, thirds, center, max) using live `config.json` gaps/struts, `master-stack` / `grid` / `columns`, live master-ratio resize (`ratio-inc`/`dec`/`set`), floating `window_rules.json`, hover **snap-zone preview overlay**, optional `--watch` X11 auto-tiler |
| **Browser** | `apps/blood_browser/` | `ui/blood_browser_ui.py` | WebKit2GTK tabs, session restore, live **blocked-tracker counter**, EasyList + StevenBlack hosts `update-blocklist`, omnibar autocomplete (`suggest`), bangs (`!gh`, `!yt`, `!wiki`, `!mint`, `!blood`), private ephemeral tabs, Reader Mode & Force Dark CSS |
| **Dynamic Notch** | `apps/blood_notch/` | `ui/blood_notch_ui.py` | Top-center dark pill with **D-Bus notification capture**, live clock, CPU % & temp, RAM %, net RX/TX speed, battery, **workspace dots**, **Pomodoro focus timer**, MPRIS controls + album art, volume/brightness sliders, drag-and-drop **file shelf** |
| **Voice Dictation** | `mint-xfce/voice_dictate.sh` | `blood-voice` | Optional offline Whisper (`whisper-cli` / `whisper`) + PipeWire/ALSA + `xdotool` hotkey toggle |
| **Theme Switcher** | `mint-xfce/theme.sh` | `blood-theme` | Switch live between `crimson`, `catppuccin`, `nord`, `emerald`, and `gruvbox` without recompiling |
| **Password Manager** | *Intentionally omitted* | — | Matches Blood's pre-alpha unaudited-crypto warning. See **[SECURITY_NOTE.md](SECURITY_NOTE.md)** (recommends KeePassXC or Bitwarden). |

---

## Quick Start (Linux Mint 21.x / 22.x Xfce)

```bash
git clone https://github.com/themythofsisyphusjayant/mint-blood-suite.git
cd mint-blood-suite
chmod +x mint-xfce/*.sh ui/*.py
./mint-xfce/install.sh
```

Start detached right away (autostart handles future logins automatically):

```bash
blood-start          # start Notch + clipboard watcher (detached via setsid -f)
blood-start status   # check running status
blood-theme nord     # switch theme preset live (crimson|catppuccin|nord|emerald|gruvbox)
```

Optional auto-tiling daemon:

```bash
setsid -f ~/.local/bin/blood_windows_ui --watch </dev/null >/dev/null 2>&1
```

---

## Default Keyboard Shortcuts

### Global Xfce Shortcuts (`xfconf-query`)

| Shortcut | Action |
|---|---|
| `Alt + Space` | Open **Blood Search** launcher |
| `Super + B` | Open **Blood Browser** |
| `Super + N` | Toggle **Blood Notch** (expand / collapse) |
| `Super + W` | Open **Blood Windows** snap & switcher HUD (hover buttons to preview target zone!) |
| `Super + V` | Toggle **Blood Voice** local Whisper dictation |
| `Super + Left` / `Right` | Snap active window left / right |
| `Super + Up` / `Down` | Maximize (respecting notch) / center (75%) |
| `Super + [` / `]` | Shrink / grow master pane ratio (`±5%`) |
| `Super + Shift + T` / `G` / `C` | Auto-tile (`master-stack` / `grid` / `columns`) |

### Browser Shortcuts (`blood_browser_ui`)

| Shortcut | Action |
|---|---|
| `Ctrl + L` | Focus omnibar (autocomplete + bangs) |
| `Ctrl + T` / `Ctrl + W` | New tab / close tab |
| `Ctrl + Shift + N` | New **private / ephemeral** tab |
| `Ctrl + Shift + D` | Toggle **Force Dark Mode** CSS |
| `Ctrl + Alt + R` | Toggle **Reader Mode** |
| `Ctrl + R` | Reload |
| `Ctrl + D` | Bookmark current page |
| `Ctrl + Tab` | Next tab |

---

## Verify & CI

```bash
./mint-xfce/verify.sh
```

GitHub Actions (`.github/workflows/ci.yml`) runs on every push & PR to `main`:
- `blood check`, `blood test` (34 unit tests), and `blood lint`
- Native x86_64 builds of all 4 Blood binaries
- Shell script syntax (`bash -n`), `.desktop`/autostart template validation, `python3 -m py_compile`, and live binary smoke tests
- Packages & uploads `mint-blood-suite-linux-x86_64.tar.gz` as a build artifact
