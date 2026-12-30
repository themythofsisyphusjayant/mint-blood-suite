#!/usr/bin/env bash
set -euo pipefail

# Live theme switcher for mint-blood-suite (updates config.json + Xfce GTK3 accent CSS).
CONFIG_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/mint-blood-suite"
CONFIG_FILE="${CONFIG_DIR}/config.json"
GTK_CSS="${XDG_CONFIG_HOME:-${HOME}/.config}/gtk-3.0/gtk.css"

preset="${1:-list}"
if [ "$preset" = "list" ] || [ "$preset" = "-h" ] || [ "$preset" = "--help" ]; then
  echo "Usage: blood-theme <crimson|catppuccin|nord|emerald|gruvbox>"
  echo "Available presets:"
  echo "  crimson     #e74c3c  Blood crimson on obsidian"
  echo "  catppuccin  #cba6f7  Catppuccin Mocha lavender/pink"
  echo "  nord        #88c0d0  Nord frost blue/slate"
  echo "  emerald     #2ecc71  Linux Mint emerald green"
  echo "  gruvbox     #fe8019  Gruvbox warm amber"
  exit 0
fi

mkdir -p "$CONFIG_DIR" "$(dirname "$GTK_CSS")"
python3 - "$CONFIG_FILE" "$preset" <<'PY'
import json, os, sys

path, name = sys.argv[1], sys.argv[2].lower()
PRESETS = {
    "crimson":    {"accent": "#c0392b", "accent_glow": "#e74c3c", "bg": "#111216", "surface": "#1a1c23", "surface_alt": "#232630", "text": "#eceff4", "muted": "#8e95a8", "radius": 18},
    "catppuccin": {"accent": "#cba6f7", "accent_glow": "#f38ba8", "bg": "#1e1e2e", "surface": "#252538", "surface_alt": "#313244", "text": "#cdd6f4", "muted": "#9399b2", "radius": 18},
    "nord":       {"accent": "#5e81ac", "accent_glow": "#88c0d0", "bg": "#2e3440", "surface": "#3b4252", "surface_alt": "#434c5e", "text": "#eceff4", "muted": "#9aa5b8", "radius": 16},
    "emerald":    {"accent": "#27ae60", "accent_glow": "#2ecc71", "bg": "#101614", "surface": "#18211d", "surface_alt": "#222e29", "text": "#eaf5f0", "muted": "#88a196", "radius": 18},
    "gruvbox":    {"accent": "#d65d0e", "accent_glow": "#fe8019", "bg": "#1d2021", "surface": "#282828", "surface_alt": "#3c3836", "text": "#ebdbb2", "muted": "#a89984", "radius": 14},
}
if name not in PRESETS:
    print(f"Unknown preset: {name}", file=sys.stderr)
    sys.exit(1)

data = {}
if os.path.isfile(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}

data["preset"] = name
data["theme"] = PRESETS[name]
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")

print(PRESETS[name]["accent_glow"])
PY
GLOW="$(python3 -c "import json; print(json.load(open('${CONFIG_FILE}'))['theme']['accent_glow'])")"

# Update subtle Xfce panel accent CSS line if present.
if [ -f "$GTK_CSS" ] && grep -q "mint-blood-suite" "$GTK_CSS"; then
  sed -i -E "s|(border-bottom: 2px solid )#[0-9a-fA-F]{6};|\1${GLOW};|" "$GTK_CSS"
else
  printf '\n/* mint-blood-suite: subtle accent tweak for Xfce panel */\n#whiskermenu-button:checked,\n.xfce4-panel button:checked {\n    border-bottom: 2px solid %s;\n}\n' "$GLOW" >> "$GTK_CSS"
fi

echo "Switched mint-blood-suite theme to '${preset}' (${GLOW})."
if command -v xfce4-panel >/dev/null 2>&1; then
  echo "Run 'blood-start restart' and 'xfce4-panel -r' to apply live."
fi
