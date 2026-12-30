# mint-blood-suite

A **Linux Mint Xfce (X11 + Xfwm4 + GTK3)** recreation of the **Blood (`blood-lang` 0.0.28)** desktop setup from `@yournishaant`'s video (*"I Rewrote My Entire Setup in BLOOD"*):

1. **`blood_search`** — Spotlight/Raycast-style launcher (`.desktop` scanner, fuzzy ranker, calculator & unit converter, clipboard history, Xfce commands, shallow file search).
2. **`blood_windows`** — Xfwm4 window tiler, snap-zone geometry engine (halves, quarters, thirds, center, max, master-stack, grid, columns), and quick window switcher (`wmctrl` / `xdotool` / `xrandr`).
3. **`blood_browser`** — Minimal WebKit2GTK browser powered by a native Blood engine (omnibar resolver, `!gh`/`!yt`/`!wiki`/`!mint`/`!blood` bangs, EasyList-style ad/tracker blocker, bookmarks, history).
4. **`blood_notch`** — Top-center Dynamic Notch / Island pill powered by a native Blood telemetry engine (`/proc/stat` CPU delta, `/proc/meminfo`, `/sys/class/power_supply` battery, MPRIS media via `playerctl`, notification queue).
5. **Password Manager** — Intentionally **omitted**, matching the video, because Blood is pre-alpha with unaudited cryptography. See [SECURITY_NOTE.md](SECURITY_NOTE.md).

## Architecture

Each tool compiles into a tiny **native Blood 0.0.28 binary** (`399 KB – 667 KB`, zero external Blood package dependencies, pure `std`):

| Component | Blood Engine | Compiled Size | Mint Xfce UI Bridge |
|---|---|---|---|
| Shared library | `apps/blood_core/` | lib | — |
| Search / Launcher | `apps/blood_search/` | `~515 KB` | `ui/blood_search_ui.py` (GTK3 floating overlay) |
| Windows / Tiler | `apps/blood_windows/` | `~599 KB` | `ui/blood_windows_ui.py` (GTK3 snap HUD + switcher) |
| Browser | `apps/blood_browser/` | `~399 KB` | `ui/blood_browser_ui.py` (GTK3 + WebKit2GTK) |
| Dynamic Notch | `apps/blood_notch/` | `~667 KB` | `ui/blood_notch_ui.py` (GTK3 dock/island pill) |

Why GTK3/WebKit2GTK bridges on top of native Blood binaries? Because Linux Mint Xfce uses **X11 + Xfwm4 + GTK3** out of the box, whereas Blood's GPU `pkg/ui` stack currently requires **Clang 19+, Vulkan, and `wgpu-native` v29**. Keeping all logic, parsing, state, adblocking, geometry, and telemetry in Blood while rendering with native Mint GTK3/WebKit2GTK gives you real Blood binaries with effortless Mint Xfce compatibility.

> **Optional native GPU Blood UI:** If you also want to experiment with Blood's own GPU launcher (`anomalyco/switchblade`) or `pkg/ui`, install Clang 19+, Vulkan drivers, `wgpu-native` v29 in `/usr/local`, and the XCB/xkbcommon/FreeType/HarfBuzz/Fontconfig dev packages listed in `anomalyco/blood`'s README.

## Quick Install on Linux Mint Xfce (21.x / 22.x)

```bash
chmod +x mint-xfce/*.sh
./mint-xfce/install.sh
```

To skip `apt-get` (for example if packages are already installed):

```bash
./mint-xfce/install.sh --skip-apt
```

To uninstall cleanly (preserves your config & data):

```bash
./mint-xfce/uninstall.sh
```

## Default Keyboard Shortcuts (Xfce `xfconf-query`)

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

## Browser Shortcuts (`blood_browser_ui`)

- `Ctrl + L` — Focus omnibar (`!gh`, `!yt`, `!wiki`, `!mint`, `!blood` bangs supported)
- `Ctrl + T` / `Ctrl + W` — New / close tab
- `Ctrl + R` — Reload
- `Ctrl + D` — Bookmark current page
- `Ctrl + Tab` — Next tab

Custom ad/tracker blocklist rules can be added to `~/.config/mint-blood-suite/blocklist.txt` (one domain per line or EasyList `||domain.com^` format).

## Verify & Test

```bash
./mint-xfce/verify.sh
```

Runs `blood check`, `blood test` (29 unit tests across all 5 packages), `bash -n`, `python3 -m py_compile`, and live smoke tests against all 4 compiled Blood binaries.

## Video Reference Note

`https://youtu.be/7t72wUrfO7w` was gated by YouTube's bot-verification prompt during lookup, so this suite was built from the video's publicly indexed metadata & transcript summary (Browser, Search, Windows, Notch, and cancelled Password Manager). If `@yournishaant` showcased any extra sub-features or custom widgets you'd like added, let me know and I'll wire them right in!
