#!/usr/bin/python3
"""
blood_windows_ui — Quick window switcher, snap-zone preview HUD, and optional auto-tiling daemon.
Powered by the native Blood `blood_windows` binary.

Usage:
  blood_windows_ui            Open visual snap & switcher HUD
  blood_windows_ui --watch    Auto-tile newly opened windows on X11 via xprop -spy
"""

import json
import os
import shutil
import subprocess
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk


def load_theme() -> dict:
    path = os.path.expanduser(
        os.path.join(os.environ.get("XDG_CONFIG_HOME", "~/.config"), "mint-blood-suite", "config.json")
    )
    defaults = {
        "accent_glow": "#e74c3c",
        "bg": "#111216",
        "surface": "#1a1c23",
        "text": "#eceff4",
        "muted": "#8e95a8",
        "radius": 18,
    }
    try:
        with open(path, "r", encoding="utf-8") as f:
            user = json.load(f)
        if isinstance(user.get("theme"), dict):
            defaults.update(user["theme"])
    except (OSError, json.JSONDecodeError):
        pass
    return defaults


def hex_to_rgba(h: str, alpha: float) -> str:
    h = h.lstrip("#")
    if len(h) != 6:
        return f"rgba(17, 18, 22, {alpha})"
    return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alpha})"


def find_bin(name: str) -> str:
    local = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    repo_bin = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "build", name))
    if os.path.isfile(repo_bin) and os.access(repo_bin, os.X_OK):
        return repo_bin
    return shutil.which(name) or local


THEME = load_theme()
BLOOD_WINDOWS = find_bin("blood_windows")

CSS = f"""
window {{
    background-color: transparent;
}}
#hud {{
    background-color: {hex_to_rgba(THEME["bg"], 0.96)};
    border: 1px solid {hex_to_rgba(THEME["accent_glow"], 0.6)};
    border-radius: {THEME["radius"]}px;
    padding: 14px;
}}
#preview-box {{
    background-color: {hex_to_rgba(THEME["accent_glow"], 0.16)};
    border: 2px solid {THEME["accent_glow"]};
    border-radius: 12px;
}}
.hud-title {{
    color: {THEME["text"]};
    font-size: 13px;
    font-weight: 700;
}}
.hud-sub {{
    color: {THEME["muted"]};
    font-size: 11px;
}}
button.zone-btn {{
    background: {hex_to_rgba(THEME["surface"], 0.96)};
    color: {THEME["text"]};
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 8px 10px;
    font-size: 11px;
    font-weight: 600;
}}
button.zone-btn:hover {{
    background: {hex_to_rgba(THEME["accent_glow"], 0.3)};
    border-color: {THEME["accent_glow"]};
}}
list {{
    background: transparent;
}}
row {{
    padding: 7px 10px;
    border-radius: 8px;
}}
row:selected {{
    background-color: {hex_to_rgba(THEME["accent_glow"], 0.25)};
}}
"""


def run_bw(*args: str) -> str:
    try:
        res = subprocess.run([BLOOD_WINDOWS, *args], capture_output=True, text=True, timeout=3)
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class SnapPreviewOverlay(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_accept_focus(False)
        self.set_skip_taskbar_hint(True)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_app_paintable(True)
        box = Gtk.Box()
        box.set_name("preview-box")
        self.add(box)

    def show_zone(self, zone: str) -> None:
        raw = run_bw("rect", zone)
        try:
            r = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            r = None
        if not r:
            self.hide()
            return
        self.move(int(r["x"]), int(r["y"]))
        self.resize(max(40, int(r["w"])), max(40, int(r["h"])))
        self.show_all()


class BloodWindowsHUD(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.windows = []
        self.preview = SnapPreviewOverlay()

        self.set_title("blood_windows")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(580, -1)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_app_paintable(True)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_name("hud")
        self.add(root)

        hdr = Gtk.Label(label="Blood Windows — Snap, Tile, Ratio & Switch (Xfwm4)", xalign=0)
        hdr.get_style_context().add_class("hud-title")
        root.pack_start(hdr, False, False, 0)

        grid = Gtk.Grid(column_spacing=6, row_spacing=6, column_homogeneous=True)
        zones = [
            ("◧ Left", "left", 0, 0),
            ("⬒ Center", "center", 1, 0),
            ("◨ Right", "right", 2, 0),
            ("⬜ Max", "max", 3, 0),
            ("◰ TL", "top-left", 0, 1),
            ("◳ TR", "top-right", 1, 1),
            ("◱ BL", "bottom-left", 2, 1),
            ("◲ BR", "bottom-right", 3, 1),
            ("1/3 L", "left-third", 0, 2),
            ("1/3 C", "center-third", 1, 2),
            ("1/3 R", "right-third", 2, 2),
            ("⊞ Tile", "__tile_ms__", 3, 2),
            ("− Ratio", "__ratio_dec__", 0, 3),
            ("+ Ratio", "__ratio_inc__", 1, 3),
            ("▦ Grid", "__tile_grid__", 2, 3),
            ("⫼ Cols", "__tile_cols__", 3, 3),
            ("⇄ Rules", "__apply_rules__", 0, 4),
        ]
        for label, zone, col, row in zones:
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("zone-btn")
            btn.connect("clicked", lambda _w, z=zone: self._apply_zone(z))
            if not zone.startswith("__"):
                btn.connect("enter-notify-event", lambda _w, _e, z=zone: self.preview.show_zone(z))
                btn.connect("leave-notify-event", lambda _w, _e: self.preview.hide())
            if zone == "__apply_rules__":
                grid.attach(btn, 0, 4, 4, 1)
            else:
                grid.attach(btn, col, row, 1, 1)
        root.pack_start(grid, False, False, 0)

        w_hdr = Gtk.Label(label="Open Windows (Enter to focus)", xalign=0)
        w_hdr.get_style_context().add_class("hud-sub")
        root.pack_start(w_hdr, False, False, 0)

        self.listbox = Gtk.ListBox()
        self.listbox.connect("row-activated", self._on_focus_row)
        root.pack_start(self.listbox, True, True, 0)

        self.connect("key-press-event", self._on_key)
        self.connect("focus-out-event", lambda _w, _e: self._close())

        self._load_windows()
        self.show_all()

    def _close(self) -> None:
        self.preview.hide()
        Gtk.main_quit()

    def _load_windows(self) -> None:
        raw = run_bw("list")
        try:
            self.windows = json.loads(raw) if raw else []
        except json.JSONDecodeError:
            self.windows = []
        for w in self.windows:
            row = Gtk.ListBoxRow()
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            t = Gtk.Label(label=w.get("title", "Window"), xalign=0)
            t.get_style_context().add_class("hud-title")
            s = Gtk.Label(label=f"{w.get('wm_class', '')} · ws {w.get('desktop', 0)}", xalign=0)
            s.get_style_context().add_class("hud-sub")
            vbox.pack_start(t, False, False, 0)
            vbox.pack_start(s, False, False, 0)
            row.add(vbox)
            self.listbox.add(row)
        first = self.listbox.get_row_at_index(0)
        if first:
            self.listbox.select_row(first)

    def _apply_zone(self, zone: str) -> None:
        if zone == "__tile_ms__":
            run_bw("tile", "master-stack")
        elif zone == "__tile_grid__":
            run_bw("tile", "grid")
        elif zone == "__tile_cols__":
            run_bw("tile", "columns")
        elif zone == "__ratio_inc__":
            run_bw("ratio-inc")
        elif zone == "__ratio_dec__":
            run_bw("ratio-dec")
        elif zone == "__apply_rules__":
            run_bw("apply-rules")
        else:
            row = self.listbox.get_selected_row()
            if row and row.get_index() < len(self.windows):
                run_bw("snap", zone, self.windows[row.get_index()].get("id", ":ACTIVE:"))
            else:
                run_bw("snap", zone)
        self._close()

    def _on_focus_row(self, _lb, row: Gtk.ListBoxRow) -> None:
        idx = row.get_index()
        if 0 <= idx < len(self.windows):
            run_bw("focus", self.windows[idx]["id"])
        self._close()

    def _on_key(self, _w, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self._close()
            return True
        return False


def watch_auto_tile() -> None:
    """Subscribe to X11 _NET_CLIENT_LIST events via xprop -spy and auto-tile."""
    if not shutil.which("xprop"):
        print("blood_windows_ui --watch: xprop not found", file=sys.stderr)
        sys.exit(1)
    prev_line = ""
    proc = subprocess.Popen(
        ["xprop", "-spy", "-root", "_NET_CLIENT_LIST"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            s = line.strip()
            if s and s != prev_line:
                prev_line = s
                run_bw("tile")
    except KeyboardInterrupt:
        proc.terminate()


def main() -> None:
    if "--watch" in sys.argv:
        watch_auto_tile()
        return
    win = BloodWindowsHUD()
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
