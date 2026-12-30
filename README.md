# mint-blood-suite

[![CI](https://github.com/themythofsisyphusjayant/mint-blood-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/themythofsisyphusjayant/mint-blood-suite/actions/workflows/ci.yml)

A **Linux Mint Xfce (X11 + Xfwm4 + GTK3)** desktop suite engineered **Blood-first (`blood-lang` 0.0.28)** — 5 native compiled Blood binaries (pure `std`, zero external Blood dependencies, zero-warning `blood lint`) driving live theming, persistent IPC, currency/timezone/base math, multi-monitor auto-tiling, D-Bus notifications, Pomodoro focus timer, blocklist updates, session restore, command palette, settings GUI, and optional offline voice dictation.

> **Complete Guide:** See **[SETUP_GUIDE.md](SETUP_GUIDE.md)** for `.deb`, automated, and manual Linux Mint Xfce setup, CLI reference, and troubleshooting.

## Demo

![mint-blood-suite demo](docs/screenshots/demo.gif)

## Screenshots

| Native Blood GTK3 HUD (`blood_ui --windows`) | Dynamic Notch (`blood_notch_ui`) |
|---|---|
| ![Native Blood UI](docs/screenshots/native-blood-ui.png) | ![Blood Notch](docs/screenshots/notch.png) |

| Spotlight Search (`blood_search_ui`) | Control Center (`blood-settings`) |
|---|---|
| ![Blood Search](docs/screenshots/search.png) | ![Blood Settings](docs/screenshots/settings.png) |

> **v2.0.0 highlights:** Added **`blood_ui`** — a **zero-Python native Blood `0.0.28` + GTK3 C FFI shell** (`--windows`, `--notch`, `--settings`, `--search`), live **`blood_search fx-update`** currency fetcher (`std.json.Cursor`), Notch live volume/brightness slider sync, MIT **`LICENSE`**, **`CONTRIBUTING.md`**, and a **`mint-blood-suite_2.0.0_amd64.deb`** package!

---

## Architecture & What's Inside

| Component | Native Blood Binary | UI Bridge | Capabilities |
|---|---|---|---|
| **Shared Core** | `apps/blood_core/` (lib) | — | Live `SuiteConfig` (`config.json`), 5 theme presets, fuzzy scorer, `std.sys.Clock` |
| **Control Plane** | `apps/blood_ctl/` → `blood_ctl` | `ui/blood_settings_ui.py` (`blood-settings`) | Pure-Blood `theme set`, `config get/set`, `start/stop/restart/status`, `signal`, `doctor`, and **zero-restart `SIGUSR2` live theme reload** |
| **Search / Launcher** | `apps/blood_search/` → `blood_search` | `ui/blood_search_ui.py` | Pre-warmed **`--daemon`/`--toggle` (`SIGUSR1`)** + **`serve` IPC**, `.desktop` scanner, frecency, math/units, **currency** (`100 usd in inr`, `fx-set`/`fx-reset`), **data sizes** (`2048 mb to gb`), **timezones** (`3pm pst in ist`), **bases** (`0xff to dec`), `clip:`, `emoji:`, `;` snippets, `w:` windows, custom extensions |
| **Windows / Tiler** | `apps/blood_windows/` → `blood_windows` | `ui/blood_windows_ui.py` | **Multi-monitor `xrandr`**, snap zones (halves/quarters/thirds/center/max), `master-stack` / `grid` / `columns`, live master ratio (`Super+[`/`]`), **`apply-rules`** (floating + workspace rules), hover **snap-zone preview**, opt-in `--watch` auto-tiler |
| **Browser** | `apps/blood_browser/` → `blood_browser` | `ui/blood_browser_ui.py` | WebKit2GTK tabs, session restore, **`Ctrl+K` Command Palette** (`palette`), live **blocked-tracker counter**, EasyList + StevenBlack hosts `update-blocklist`, omnibar autocomplete (`suggest`), bangs (`!gh`, `!yt`, `!wiki`, `!mint`, `!blood`), private tabs, **tab suspension**, **downloads log**, HTML bookmark export, Reader & Force Dark CSS |
| **Dynamic Notch** | `apps/blood_notch/` → `blood_notch` | `ui/blood_notch_ui.py` | Top-center pill with **D-Bus notifications** (`notify-parse`), clock, CPU % & temp, RAM, net RX/TX speed, battery, **workspace dots**, **Pomodoro focus timer**, MPRIS controls + progress + album art, pure-Blood **volume/brightness** (`pactl`/`wpctl`/`brightnessctl`), drag-and-drop **file shelf** |
| **Voice Dictation** | `mint-xfce/voice_dictate.sh` | `blood-voice` | Optional offline Whisper (`whisper-cli`/`whisper`) + PipeWire/ALSA + `xdotool` (`Super+V`) |
| **Password Manager** | *Intentionally omitted* | — | Matches Blood's unaudited-crypto warning. See **[SECURITY_NOTE.md](SECURITY_NOTE.md)** (KeePassXC / Bitwarden). |

`blood-start` and `blood-theme` are thin wrappers that execute the native Blood **`blood_ctl`** binary directly.

---

## Install on Linux Mint 21.x / 22.x Xfce

### Option 1 — Prebuilt `.deb` (Zero Compiling)

Download `mint-blood-suite_1.2.0_amd64.deb` from GitHub Actions artifacts or tagged [Releases](https://github.com/themythofsisyphusjayant/mint-blood-suite/releases), then:

```bash
sudo apt install ./mint-blood-suite_1.2.0_amd64.deb
blood-keybindings
blood_ctl start
```

### Option 2 — Build & Install from Source

```bash
git clone https://github.com/themythofsisyphusjayant/mint-blood-suite.git
cd mint-blood-suite
chmod +x mint-xfce/*.sh ui/*.py packaging/*.sh
./mint-xfce/install.sh
```

Start detached right away (autostart handles future logins automatically):

```bash
blood_ctl start                # starts Notch + clipboard watcher + pre-warmed Search daemon
blood_ctl start --with-tiler   # also enables auto-tiling daemon
blood_ctl theme set nord       # live SIGUSR2 reload: crimson|catppuccin|nord|emerald|gruvbox
blood-settings                 # opens the GTK3 Control Center GUI
```

---

## Keyboard Shortcuts

### Global Xfce Shortcuts

| Shortcut | Action |
|---|---|
| `Alt + Space` | Open **Blood Search** (pre-warmed instant toggle) |
| `Super + B` | Open **Blood Browser** |
| `Super + N` | Toggle **Blood Notch** expand / collapse |
| `Super + W` | Open **Blood Windows** HUD (hover for live red preview!) |
| `Super + V` | Toggle **Blood Voice** local Whisper dictation |
| `Super + Left / Right / Up / Down` | Snap left / right / max / center (75%) |
| `Super + [ / ]` | Shrink / grow master pane ratio (`±5%`) |
| `Super + Shift + T / G / C` | Auto-tile (`master-stack` / `grid` / `columns`) |

### Browser Shortcuts (`blood_browser_ui`)

| Shortcut | Action |
|---|---|
| `Ctrl + K` | **Command Palette** (actions, open tabs, bookmarks, history) |
| `Ctrl + L` | Focus omnibar (autocomplete + bangs) |
| `Ctrl + T` / `Ctrl + W` | New tab / close tab |
| `Ctrl + Shift + N` | New **private / ephemeral** tab |
| `Ctrl + Shift + D` | Toggle **Force Dark Mode** CSS |
| `Ctrl + Alt + R` | Toggle **Reader Mode** |
| `Ctrl + R` / `Ctrl + D` / `Ctrl + Tab` | Reload / bookmark / next tab |

---

## Verify, Package & CI

```bash
./mint-xfce/verify.sh          # blood check, blood test, blood lint, scripts, .desktop, Python & smoke tests
./packaging/build-deb.sh 1.2.0 # builds dist/mint-blood-suite_1.2.0_amd64.deb
```

GitHub Actions:
- `.github/workflows/ci.yml` — checks, tests, lints, builds all 5 native Blood binaries, runs `verify.sh`, builds `.deb` + `.tar.gz` artifacts on every push/PR to `main`.
- `.github/workflows/release.yml` — auto-publishes tagged GitHub Releases (`git tag v1.2.0 && git push --tags`).
