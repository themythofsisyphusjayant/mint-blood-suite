#!/usr/bin/python3
"""
blood_search_ui — Alt+Space Spotlight/Raycast-style launcher overlay for Linux Mint Xfce.
Features:
  - Live theme & config from ~/.config/mint-blood-suite/config.json
  - Persistent warm `blood_search serve` worker (no fork-per-keystroke overhead)
  - Frecency tracking via `blood_search record-use`
  - Live window switching via `w:` prefix calling `blood_windows list/focus`
  - Snippets (`;`), emojis (`emoji:`), clipboard (`clip:`), math, timezones (IST!), bases (hex/bin/dec)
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


def load_config() -> dict:
    path = os.path.expanduser(
        os.path.join(os.environ.get("XDG_CONFIG_HOME", "~/.config"), "mint-blood-suite", "config.json")
    )
    defaults = {
        "theme": {
            "accent_glow": "#e74c3c",
            "bg": "#111216",
            "surface": "#1a1c23",
            "text": "#eceff4",
            "muted": "#8e95a8",
            "radius": 18,
        },
        "search": {"max_results": 12},
    }
    try:
        with open(path, "r", encoding="utf-8") as f:
            user = json.load(f)
        for k in ("theme", "search"):
            if isinstance(user.get(k), dict):
                defaults[k].update(user[k])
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


CFG = load_config()
THEME = CFG["theme"]
BLOOD_SEARCH = find_bin("blood_search")
BLOOD_WINDOWS = find_bin("blood_windows")

CSS = f"""
window {{
    background-color: transparent;
}}
#launcher-box {{
    background-color: {hex_to_rgba(THEME["bg"], 0.96)};
    border: 1px solid {hex_to_rgba(THEME["accent_glow"], 0.65)};
    border-radius: {THEME["radius"]}px;
    padding: 14px;
}}
#search-entry {{
    background-color: {hex_to_rgba(THEME["surface"], 0.98)};
    color: {THEME["text"]};
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 16px;
    font-weight: 500;
}}
#search-entry:focus {{
    border-color: {THEME["accent_glow"]};
}}
list {{
    background-color: transparent;
}}
row {{
    padding: 8px 10px;
    border-radius: 10px;
}}
row:selected {{
    background-color: {hex_to_rgba(THEME["accent_glow"], 0.25)};
    border: 1px solid {hex_to_rgba(THEME["accent_glow"], 0.55)};
}}
.row-title {{
    color: {THEME["text"]};
    font-size: 14px;
    font-weight: 600;
}}
.row-sub {{
    color: {THEME["muted"]};
    font-size: 11px;
}}
.row-badge {{
    color: {THEME["accent_glow"]};
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 6px;
    background-color: {hex_to_rgba(THEME["accent_glow"], 0.14)};
}}
"""


class BloodSearchWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.results = []
        self._query_source_id = 0
        self._server = self._spawn_server()

        self.set_title("blood_search")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(660, -1)
        self.set_skip_taskbar_hint(True)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_app_paintable(True)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.set_name("launcher-box")
        self.add(outer)

        self.entry = Gtk.Entry()
        self.entry.set_name("search-entry")
        self.entry.set_placeholder_text("Apps, files, 3pm pst in ist, 0xff to dec, clip:, emoji:, w:, ;snip")
        self.entry.connect("changed", self._on_changed)
        self.entry.connect("activate", self._on_activate)
        outer.pack_start(self.entry, False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_max_content_height(430)
        scroller.set_min_content_height(340)
        scroller.set_propagate_natural_height(True)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-activated", self._on_row_activated)
        scroller.add(self.listbox)
        outer.pack_start(scroller, True, True, 0)

        footer = Gtk.Label(
            label="Enter: Run/Copy  ·  clip: Clipboard  ·  emoji: Emoji  ·  w: Windows  ·  ; Snippets  ·  Esc: Close",
            xalign=0,
        )
        footer.get_style_context().add_class("row-sub")
        outer.pack_start(footer, False, False, 0)

        self.connect("key-press-event", self._on_key_press)
        self.connect("focus-out-event", lambda _w, _e: self._quit())

        self.show_all()
        self.entry.grab_focus()
        self._run_query("")

    def _spawn_server(self):
        try:
            return subprocess.Popen(
                [BLOOD_SEARCH, "serve"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
        except OSError:
            return None

    def _quit(self) -> None:
        if self._server and self._server.poll() is None:
            try:
                assert self._server.stdin is not None
                self._server.stdin.write("__quit__\n")
                self._server.stdin.flush()
            except OSError:
                self._server.terminate()
        Gtk.main_quit()

    def _query_windows(self, subq: str) -> list:
        try:
            res = subprocess.run([BLOOD_WINDOWS, "list"], capture_output=True, text=True, timeout=2)
            wins = json.loads(res.stdout) if res.stdout.strip() else []
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            return []
        q = subq.strip().lower()
        out = []
        for w in wins:
            title = w.get("title", "")
            cls = w.get("wm_class", "")
            if not q or q in title.lower() or q in cls.lower():
                out.append({
                    "kind": "win",
                    "title": title or cls,
                    "subtitle": f"{cls} · workspace {w.get('desktop', 0)}",
                    "action": f"focus:{w.get('id', '')}",
                    "icon": "preferences-system-windows",
                    "score": 1000,
                })
        return out[:12]

    def _query_blood(self, query: str) -> list:
        if self._server and self._server.poll() is None:
            try:
                assert self._server.stdin is not None and self._server.stdout is not None
                self._server.stdin.write(query.replace("\n", " ") + "\n")
                self._server.stdin.flush()
                line = self._server.stdout.readline()
                if line.strip():
                    return json.loads(line)
            except (OSError, json.JSONDecodeError):
                pass
        try:
            res = subprocess.run([BLOOD_SEARCH, "query", query], capture_output=True, text=True, timeout=3)
            return json.loads(res.stdout) if res.stdout.strip() else []
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            return []

    def _on_key_press(self, _widget, event) -> bool:
        key = event.keyval
        if key == Gdk.KEY_Escape:
            self._quit()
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
        target = self.listbox.get_row_at_index(max(0, min(len(self.results) - 1, idx + delta)))
        if target:
            self.listbox.select_row(target)

    def _on_changed(self, entry: Gtk.Entry) -> None:
        if self._query_source_id:
            GLib.source_remove(self._query_source_id)
        text = entry.get_text()
        self._query_source_id = GLib.timeout_add(20, lambda: self._run_query(text))

    def _run_query(self, query: str) -> bool:
        self._query_source_id = 0
        if query.startswith("w:"):
            items = self._query_windows(query[2:])
        else:
            items = self._query_blood(query)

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
            sub.set_ellipsize(3)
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
        # Record frecency for launched items.
        if action.startswith("exec:"):
            try:
                subprocess.Popen([BLOOD_SEARCH, "record-use", action], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass
            raw_cmd = action[5:].strip()
            if raw_cmd:
                try:
                    subprocess.Popen(shlex.split(raw_cmd), start_new_session=True)
                except (ValueError, OSError):
                    pass
        elif action.startswith("focus:"):
            wid = action[6:].strip()
            if wid:
                subprocess.Popen([BLOOD_WINDOWS, "focus", wid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif action.startswith("copy:"):
            cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            cb.set_text(action[5:], -1)
            cb.store()
        self._quit()


import signal

PID_FILE = os.path.expanduser("~/.cache/mint-blood-suite/search.pid")


def build_css(theme: dict) -> str:
    return f"""
window {{
    background-color: transparent;
}}
#launcher-box {{
    background-color: {hex_to_rgba(theme["bg"], 0.96)};
    border: 1px solid {hex_to_rgba(theme["accent_glow"], 0.65)};
    border-radius: {theme["radius"]}px;
    padding: 14px;
}}
#search-entry {{
    background-color: {hex_to_rgba(theme["surface"], 0.98)};
    color: {theme["text"]};
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 16px;
    font-weight: 500;
}}
#search-entry:focus {{
    border-color: {theme["accent_glow"]};
}}
list {{ background-color: transparent; }}
row {{ padding: 8px 10px; border-radius: 10px; }}
row:selected {{
    background-color: {hex_to_rgba(theme["accent_glow"], 0.25)};
    border: 1px solid {hex_to_rgba(theme["accent_glow"], 0.55)};
}}
.row-title {{ color: {theme["text"]}; font-size: 14px; font-weight: 600; }}
.row-sub {{ color: {theme["muted"]}; font-size: 11px; }}
.row-badge {{
    color: {theme["accent_glow"]};
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 6px;
    background-color: {hex_to_rgba(theme["accent_glow"], 0.14)};
}}
"""


def watch_clipboard_loop() -> None:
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


def send_toggle() -> bool:
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            os.kill(int(f.read().strip()), signal.SIGUSR1)
        return True
    except (OSError, ValueError):
        return False


def main() -> None:
    if "--watch-clip" in sys.argv:
        watch_clipboard_loop()
        return
    if "--toggle" in sys.argv:
        if send_toggle():
            return
    daemon_mode = "--daemon" in sys.argv
    win = BloodSearchWindow()
    win._daemon_mode = daemon_mode  # type: ignore[attr-defined]
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    css_provider = Gtk.CssProvider()
    def reload_theme(*_args) -> None:
        fresh = load_config()["theme"]
        css_provider.load_from_data(build_css(fresh).encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(win.get_screen(), css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def toggle_win(*_args) -> None:
        if win.is_visible():
            win.hide()
        else:
            win.entry.set_text("")
            win._run_query("")
            win.show_all()
            win.present()
            win.entry.grab_focus()

    signal.signal(signal.SIGUSR1, lambda *_a: GLib.idle_add(toggle_win))
    signal.signal(signal.SIGUSR2, lambda *_a: GLib.idle_add(reload_theme))

    if daemon_mode:
        win.hide()
        def hide_instead() -> None:
            win.hide()
        win._quit = hide_instead  # type: ignore[method-assign]
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
