#!/usr/bin/env python3
"""
blood_windows_ui — Quick window switcher & visual Xfwm4 snap-zone HUD for Linux Mint Xfce.
Powered by the native Blood `blood_windows` binary.
"""

import json
import os
import shutil
import subprocess

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

ACCENT = "#e74c3c"
TEXT = "#eceff4"
MUTED = "#8e95a8"


def find_blood_bin(name: str) -> str:
    local = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    repo_bin = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "build", name))
    if os.path.isfile(repo_bin) and os.access(repo_bin, os.X_OK):
        return repo_bin
    return shutil.which(name) or local


BLOOD_WINDOWS = find_blood_bin("blood_windows")

CSS = f"""
window {{
    background-color: transparent;
}}
#hud {{
    background-color: rgba(17, 18, 22, 0.96);
    border: 1px solid rgba(231, 76, 60, 0.6);
    border-radius: 18px;
    padding: 14px;
}}
.hud-title {{
    color: {TEXT};
    font-size: 13px;
    font-weight: 700;
}}
.hud-sub {{
    color: {MUTED};
    font-size: 11px;
}}
button.zone-btn {{
    background: rgba(26, 28, 35, 0.96);
    color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 8px 10px;
    font-size: 11px;
    font-weight: 600;
}}
button.zone-btn:hover {{
    background: rgba(231, 76, 60, 0.3);
    border-color: {ACCENT};
}}
list {{
    background: transparent;
}}
row {{
    padding: 7px 10px;
    border-radius: 8px;
}}
row:selected {{
    background-color: rgba(231, 76, 60, 0.25);
}}
"""


def run_bw(*args: str) -> str:
    try:
        res = subprocess.run(
            [BLOOD_WINDOWS, *args],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class BloodWindowsHUD(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.windows = []

        self.set_title("blood_windows")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(560, -1)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_app_paintable(True)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_name("hud")
        self.add(root)

        hdr = Gtk.Label(label="Blood Windows — Snap, Tile & Switch (Xfwm4)", xalign=0)
        hdr.get_style_context().add_class("hud-title")
        root.pack_start(hdr, False, False, 0)

        # Quick snap zone grid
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
        ]
        for label, zone, col, row in zones:
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("zone-btn")
            btn.connect("clicked", lambda _w, z=zone: self._apply_zone(z))
            grid.attach(btn, col, row, 1, 1)
        root.pack_start(grid, False, False, 0)

        # Open windows list
        w_hdr = Gtk.Label(label="Open Windows (Enter to focus)", xalign=0)
        w_hdr.get_style_context().add_class("hud-sub")
        root.pack_start(w_hdr, False, False, 0)

        self.listbox = Gtk.ListBox()
        self.listbox.connect("row-activated", self._on_focus_row)
        root.pack_start(self.listbox, True, True, 0)

        self.connect("key-press-event", self._on_key)
        self.connect("focus-out-event", lambda _w, _e: Gtk.main_quit())

        self._load_windows()
        self.show_all()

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
        else:
            row = self.listbox.get_selected_row()
            if row and row.get_index() < len(self.windows):
                wid = self.windows[row.get_index()].get("id", ":ACTIVE:")
                run_bw("snap", zone, wid)
            else:
                run_bw("snap", zone)
        Gtk.main_quit()

    def _on_focus_row(self, _lb, row: Gtk.ListBoxRow) -> None:
        idx = row.get_index()
        if 0 <= idx < len(self.windows):
            run_bw("focus", self.windows[idx]["id"])
        Gtk.main_quit()

    def _on_key(self, _w, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            Gtk.main_quit()
            return True
        return False


def main() -> None:
    win = BloodWindowsHUD()
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
