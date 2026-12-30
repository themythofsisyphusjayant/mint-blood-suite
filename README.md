# mint-blood-suite

A **Linux Mint Xfce (X11 + Xfwm4 + GTK3)** recreation of the **Blood (`blood-lang` 0.0.28)** desktop setup from `@yournishaant`'s video (*"I Rewrote My Entire Setup in BLOOD"*).

Four fast, native **Blood `0.0.28`** CLI/core engines (pure `std`, zero external Blood dependencies, `~2.2 MB` combined) paired with lightweight **GTK3 / WebKit2GTK / X11 / Xfwm4** UI bridges designed specifically for Linux Mint Xfce.

> **New here?** Jump straight to the complete step-by-step **[SETUP_GUIDE.md](SETUP_GUIDE.md)**.

---

## What's Inside

| Component | Native Blood Engine | Size | Xfce UI Bridge | Capabilities |
|---|---|---|---|---|
| **Shared Core** | `apps/blood_core/` | lib | — | Fuzzy scorer, JSON escaping, XDG paths, IEC byte formatter |
| **Search / Launcher** | `apps/blood_search/` | `~515 KB` | `ui/blood_search_ui.py` | `.desktop` app scanner, fuzzy ranking, math/percentage/unit calculator (`20% off 150`, `72 F to C`), `clip:` clipboard history (skips password managers), Xfce commands, shallow file search |
| **Windows / Tiler** | `apps/blood_windows/` | `~599 KB` | `ui/blood_windows_ui.py` | Xfwm4 snap zones (halves, quarters, thirds, center, max) respecting the top notch strut, `master-stack` / `grid` / `columns` auto-tiling, `wmctrl` / `xdotool` / `xrandr` switcher |
| **Browser** | `apps/blood_browser/` | `~399 KB` | `ui/blood_browser_ui.py` | Minimal tabbed WebKit2GTK browser with Blood omnibar resolver, bangs (`!gh`, `!yt`, `!wiki`, `!mint`, `!blood`), EasyList-style ad/tracker blocker (`||domain^` + WebKit2 `UserContentFilterStore`), bookmarks & history |
| **Dynamic Notch** | `apps/blood_notch/` | `~667 KB` | `ui/blood_notch_ui.py` | Top-center dark pill showing live clock, `/proc/stat` CPU delta, `/proc/meminfo` RAM, battery sysfs, MPRIS controls via `playerctl`, expandable quick actions, and notification queue |
| **Password Manager** | *Intentionally omitted* | — | — | Matches the video's warning that Blood is pre-alpha with unaudited cryptography. See **[SECURITY_NOTE.md](SECURITY_NOTE.md)** (recommends KeePassXC or Bitwarden). |

---

## Architecture

```text
                    ┌──────────────────────────────────────────┐
                    │       Linux Mint Xfce (X11 + Xfwm4)      │
                    └──────────────────────────────────────────┘
                                         │
        ┌────────────────┬───────────────┼───────────────┬────────────────┐
        ▼                ▼               ▼               ▼                ▼
  blood_search_ui  blood_windows_ui  blood_browser_ui  blood_notch_ui  KeePassXC /
   (GTK3 overlay)  (GTK3 snap HUD)   (WebKit2GTK)     (GTK3 dock)     Bitwarden
        │                │               │               │            (recommended)
        ▼                ▼               ▼               ▼
   blood_search    blood_windows    blood_browser    blood_notch
   (Blood 0.0.28)  (Blood 0.0.28)   (Blood 0.0.28)   (Blood 0.0.28)
        └────────────────┴───────────────┴───────────────┘
                                         │
                                    blood_core
                                (shared Blood lib)
```

**Why GTK3/WebKit2GTK bridges on top of native Blood binaries?**
Linux Mint Xfce ships **X11 + Xfwm4 + GTK3** out of the box, whereas Blood's native GPU `pkg/ui` library requires **Clang 19+, Vulkan, and `wgpu-native` v29**. Keeping all logic, parsing, state, adblocking, geometry, and telemetry in native Blood binaries while rendering with Mint's built-in GTK3/WebKit2GTK gives you real Blood binaries with zero heavy GPU toolchain setup.

*(Want to try Blood's GPU UI or `anomalyco/switchblade` too? See the optional section in [SETUP_GUIDE.md](SETUP_GUIDE.md#optional-native-blood-gpu-ui-switchblade--pkgui).)*

---

## Quick Start (Linux Mint 21.x / 22.x Xfce)

```bash
git clone https://github.com/themythofsisyphusjayant/mint-blood-suite.git
cd mint-blood-suite
chmod +x mint-xfce/*.sh ui/*.py
./mint-xfce/install.sh
```

To skip `apt-get` or keyboard shortcut changes:

```bash
./mint-xfce/install.sh --skip-apt
./mint-xfce/install.sh --skip-keybinds
```

Start immediately (autostart handles future logins automatically):

```bash
~/.local/bin/blood_notch_ui &
~/.local/bin/blood_search_ui --watch-clip &
```

For full manual setup, Xfwm4 compositor tweaks, troubleshooting, and customization, see **[SETUP_GUIDE.md](SETUP_GUIDE.md)**.

---

## Default Keyboard Shortcuts

### Global Xfce Shortcuts (`xfconf-query`)

| Shortcut | Action |
|---|---|
| `Alt + Space` | Open **Blood Search** launcher |
| `Super + B` | Open **Blood Browser** |
| `Super + N` | Toggle **Blood Notch** (expand / collapse) |
| `Super + W` | Open **Blood Windows** snap & switcher HUD |
| `Super + Left` / `Right` | Snap active window to left / right half |
| `Super + Up` / `Down` | Maximize (respecting notch) / center (75%) |
| `Super + Shift + T` | Auto-tile open windows (`master-stack`) |
| `Super + Shift + G` | Auto-tile open windows (`grid`) |
| `Super + Shift + C` | Auto-tile open windows (`columns`) |

### Browser Shortcuts (`blood_browser_ui`)

| Shortcut | Action |
|---|---|
| `Ctrl + L` | Focus omnibar (`!gh`, `!yt`, `!wiki`, `!mint`, `!blood` bangs) |
| `Ctrl + T` / `Ctrl + W` | New tab / close tab |
| `Ctrl + R` | Reload page |
| `Ctrl + D` | Bookmark current page |
| `Ctrl + Tab` | Switch to next tab |

---

## Repository Structure

```text
mint-blood-suite/
├── workspace.blood            # Blood 0.0.28 workspace (pins toolchain: "0.0.28")
├── README.md                  # Project overview & quick start
├── SETUP_GUIDE.md             # Complete step-by-step Linux Mint Xfce setup guide
├── SECURITY_NOTE.md           # Why no custom Blood password manager is included
├── config/
│   └── config.json            # Default suite theme & setting template
├── apps/
│   ├── blood_core/            # Shared Blood library + unit tests
│   ├── blood_search/          # Launcher, calculator, clipboard store + tests
│   ├── blood_windows/         # Xfwm4 geometry, tiler, switcher + tests
│   ├── blood_browser/         # Omnibar resolver, bangs, adblock, bookmarks/history + tests
│   └── blood_notch/           # /proc & sysfs telemetry, MPRIS, notifications + tests
├── ui/
│   ├── blood_search_ui.py     # GTK3 Spotlight overlay
│   ├── blood_windows_ui.py    # GTK3 window switcher & snap HUD
│   ├── blood_browser_ui.py    # GTK3 + WebKit2GTK browser
│   └── blood_notch_ui.py      # GTK3 top-center Dynamic Notch pill
└── mint-xfce/
    ├── install.sh             # End-to-end installer
    ├── keybindings.sh         # Xfce xfconf-query shortcut setup
    ├── uninstall.sh           # Clean uninstaller (keeps user config/data)
    ├── verify.sh              # Checks, tests, syntax checks & binary smoke tests
    ├── autostart/             # .desktop autostart templates
    ├── desktop/               # Application menu .desktop templates
    └── theme/gtk-blood.css    # Subtle crimson accent tweak for Xfce panel
```

---

## Verify & Test

```bash
./mint-xfce/verify.sh
```

Runs `blood check`, `blood test` (29 unit tests across all 5 packages), `bash -n`, `python3 -m py_compile`, and live smoke tests against all 4 compiled Blood binaries.

---

## Uninstall

```bash
./mint-xfce/uninstall.sh
```

Removes installed binaries, desktop/autostart entries, and custom shortcuts while keeping your saved config and data under `~/.config/mint-blood-suite` and `~/.local/share/mint-blood-suite`.

---

## Video Reference Note

The source YouTube video (`https://youtu.be/7t72wUrfO7w`) was gated by YouTube's bot-verification prompt during lookup, so this suite was built from its publicly indexed metadata and transcript summary (**Browser, Search, Windows, Notch**, and **cancelled Password Manager**).
