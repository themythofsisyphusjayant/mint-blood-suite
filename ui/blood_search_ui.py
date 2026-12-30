#!/usr/bin/env python3
"""
blood_search_ui — Alt+Space Spotlight/Raycast-style launcher overlay for Linux Mint Xfce.
Powered by the native Blood `blood_search` binary.
"""

import json
import os
import shlex
import shutil
import subprocess
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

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


BLOOD_SEARCH = find_blood_bin("blood_search")

CSS = f"""
window {{
    background-color: transparent;
}}
#launcher-box {{
    background-color: rgba(17, 18, 22, 0.96);
    border: 1px solid rgba(231, 76, 60, 0.65);
    border-radius: 18px;
    padding: 14px;
}}
#search-entry {{
    background-color: rgba(26, 28, 35, 0.98);
    color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 16px;
    font-weight: 500;
}}
#search-entry:focus {{
    border-color: {ACCENT};
}}
list {{
    background-color: transparent;
}}
row {{
    padding: 8px 10px;
    border-radius: 10px;
}}
row:selected {{
    background-color: rgba(231, 76, 60, 0.25);
    border: 1px solid rgba(231, 76, 60, 0.55);
}}
.row-title {{
    color: {TEXT};
    font-size: 14px;
    font-weight: 600;
}}
.row-sub {{
    color: {MUTED};
    font-size: 11px;
}}
.row-badge {{
    color: {ACCENT};
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 6px;
    background-color: rgba(231, 76, 60, 0.14);
}}
"""


class BloodSearchWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.results = []
        self._query_source_id = 0

        self.set_title("blood_search")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(640, -1)
        self.set_skip_taskbar_hint(True)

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

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.set_name("launcher-box")
        self.add(outer)

        self.entry = Gtk.Entry()
        self.entry.set_name("search-entry")
        self.entry.set_placeholder_text("Search apps, files, math (20% off 150), units, or clip:...")
        self.entry.connect("changed", self._on_changed)
        self.entry.connect("activate", self._on_activate)
        outer.pack_start(self.entry, False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_max_content_height(420)
        scroller.set_propagate_natural_height(True)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-activated", self._on_row_activated)
        scroller.add(self.listbox)
        outer.pack_start(scroller, True, True, 0)

        footer = Gtk.Label(
            label="Enter: Run/Copy  ·  ↑/↓: Navigate  ·  clip: Clipboard  ·  Esc: Close",
            xalign=0,
        )
        footer.get_style_context().add_class("row-sub")
        outer.pack_start(footer, False, False, 0)

        self.connect("key-press-event", self._on_key_press)
        self.connect("focus-out-event", lambda _w, _e: Gtk.main_quit())

        self.show_all()
        self.entry.grab_focus()
        self._run_query("")

    def _on_key_press(self, _widget, event) -> bool:
        key = event.keyval
        if key == Gdk.KEY_Escape:
            Gtk.main_quit()
            return True
        if key == Gdk.KEY_Down:
            self._move_selection(1)
            return True
        if key == Gdk.KEY_Up:
            self._move_selection(-1)
            return True
        return False

    def _move_selection(self, delta: int) -> None:
        if not self.results:
            return
        row = self.listbox.get_selected_row()
        idx = row.get_index() if row else 0
        new_idx = max(0, min(len(self.results) - 1, idx + delta))
        target = self.listbox.get_row_at_index(new_idx)
        if target:
            self.listbox.select_row(target)

    def _on_changed(self, entry: Gtk.Entry) -> None:
        if self._query_source_id:
            GLib.source_remove(self._query_source_id)
        text = entry.get_text()
        self._query_source_id = GLib.timeout_add(40, lambda: self._run_query(text))

    def _run_query(self, query: str) -> bool:
        self._query_source_id = 0
        try:
            res = subprocess.run(
                [BLOOD_SEARCH, "query", query],
                capture_output=True,
                text=True,
                timeout=3,
            )
            items = json.loads(res.stdout) if res.stdout.strip() else []
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            items = []

        self.results = items
        for child in self.listbox.get_children():
            self.listbox.remove(child)

        for item in items:
            row = Gtk.ListBoxRow()
            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            title = Gtk.Label(label=item.get("title", ""), xalign=0)
            title.get_style_context().add_class("row-title")
            sub = Gtk.Label(label=item.get("subtitle", ""), xalign=0)
            sub.get_style_context().add_class("row-sub")
            sub.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
            vbox.pack_start(title, False, False, 0)
            vbox.pack_start(sub, False, False, 0)

            badge = Gtk.Label(label=item.get("kind", "app").upper())
            badge.get_style_context().add_class("row-badge")
            hbox.pack_start(vbox, True, True, 0)
            hbox.pack_end(badge, False, False, 0)
            row.add(hbox)
            self.listbox.add(row)

        self.listbox.show_all()
        first = self.listbox.get_row_at_index(0)
        if first:
            self.listbox.select_row(first)
        return False

    def _on_activate(self, _entry: Gtk.Entry) -> None:
        row = self.listbox.get_selected_row()
        if row:
            self._execute_index(row.get_index())

    def _on_row_activated(self, _listbox: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        self._execute_index(row.get_index())

    def _execute_index(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.results):
            return
        action = self.results[idx].get("action", "")
        if action.startswith("copy:"):
            value = action[5:]
            cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            cb.set_text(value, -1)
            cb.store()
        elif action.startswith("exec:"):
            raw_cmd = action[5:].strip()
            if raw_cmd:
                try:
                    argv = shlex.split(raw_cmd)
                    subprocess.Popen(argv, start_new_session=True)
                except (ValueError, OSError):
                    pass
        Gtk.main_quit()


def watch_clipboard_loop() -> None:
    """Optional background daemon recording clipboard changes into Blood clipboard.json."""
    cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    last = {"text": ""}

    def poll() -> bool:
        text = cb.wait_for_text()
        if text and text.strip() and text != last["text"]:
            last["text"] = text
            try:
                subprocess.run(
                    [BLOOD_SEARCH, "clip-add", text, "desktop"],
                    timeout=2,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except (OSError, subprocess.SubprocessError):
                pass
        return True

    GLib.timeout_add(1200, poll)
    Gtk.main()


def main() -> None:
    if "--watch-clip" in sys.argv:
        watch_clipboard_loop()
        return
    win = BloodSearchWindow()
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
