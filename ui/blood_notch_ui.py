#!/usr/bin/env python3
"""
blood_notch_ui — Top-center Dynamic Notch / Island overlay for Linux Mint Xfce.
Powered by the native Blood `blood_notch` binary for telemetry, MPRIS, and notifications.
"""

import json
import os
import shutil
import signal
import subprocess
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

ACCENT = "#e74c3c"
BG = "#111216"
SURFACE = "#1a1c23"
TEXT = "#eceff4"
MUTED = "#8e95a8"


def find_blood_bin(name: str) -> str:
    local = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    repo_bin = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "build", name))
    if os.path.isfile(repo_bin) and os.access(repo_bin, os.X_OK):
        return repo_bin
    found = shutil.which(name)
    return found or local


BLOOD_NOTCH = find_blood_bin("blood_notch")
BLOOD_WINDOWS = find_blood_bin("blood_windows")
PID_FILE = os.path.expanduser("~/.cache/mint-blood-suite/notch.pid")

CSS = f"""
window {{
    background-color: transparent;
}}
#notch-pill {{
    background-color: rgba(17, 18, 22, 0.94);
    border: 1px solid rgba(231, 76, 60, 0.45);
    border-top: none;
    border-radius: 0px 0px 18px 18px;
    padding: 6px 16px 8px 16px;
}}
#notch-pill.expanded {{
    border-radius: 0px 0px 22px 22px;
    padding: 12px 18px 16px 18px;
    border-color: rgba(231, 76, 60, 0.72);
}}
.notch-title {{
    color: {TEXT};
    font-weight: 700;
    font-size: 12px;
}}
.notch-accent {{
    color: {ACCENT};
    font-weight: 800;
    font-size: 11px;
}}
.notch-muted {{
    color: {MUTED};
    font-size: 11px;
}}
.notch-card {{
    background-color: rgba(26, 28, 35, 0.92);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 12px;
    padding: 8px 10px;
}}
button.notch-btn {{
    background: rgba(35, 38, 48, 0.95);
    color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}}
button.notch-btn:hover {{
    background: rgba(231, 76, 60, 0.28);
    border-color: {ACCENT};
}}
progressbar trough {{
    background-color: rgba(255, 255, 255, 0.08);
    border-radius: 6px;
    min-height: 6px;
}}
progressbar progress {{
    background-color: {ACCENT};
    border-radius: 6px;
    min-height: 6px;
}}
"""


def run_blood_notch(*args: str) -> str:
    try:
        res = subprocess.run(
            [BLOOD_NOTCH, *args],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class BloodNotchWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.expanded = False
        self.last_snap = {}

        self.set_title("blood_notch")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_resizable(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.stick()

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

        self.event_box = Gtk.EventBox()
        self.event_box.set_visible_window(False)
        self.event_box.connect("button-press-event", self._on_pill_click)
        self.add(self.event_box)

        self.pill = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.pill.set_name("notch-pill")
        self.event_box.add(self.pill)

        # Collapsed header row
        self.header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.dot = Gtk.Label(label="●")
        self.dot.get_style_context().add_class("notch-accent")
        self.pill_label = Gtk.Label(label="--:--")
        self.pill_label.get_style_context().add_class("notch-title")
        self.header.pack_start(self.dot, False, False, 0)
        self.header.pack_start(self.pill_label, True, True, 0)
        self.pill.pack_start(self.header, False, False, 0)

        # Expandable panel
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.pill.pack_start(self.body, False, False, 0)

        # Stats card
        stats_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        stats_card.get_style_context().add_class("notch-card")
        self.cpu_bar, self.cpu_lbl = self._make_meter(stats_card, "CPU")
        self.ram_bar, self.ram_lbl = self._make_meter(stats_card, "RAM")
        self.bat_bar, self.bat_lbl = self._make_meter(stats_card, "PWR")
        self.body.pack_start(stats_card, False, False, 0)

        # Media card
        media_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        media_card.get_style_context().add_class("notch-card")
        media_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.media_title = Gtk.Label(label="Nothing playing", xalign=0)
        self.media_title.get_style_context().add_class("notch-title")
        self.media_artist = Gtk.Label(label="MPRIS idle", xalign=0)
        self.media_artist.get_style_context().add_class("notch-muted")
        media_text.pack_start(self.media_title, False, False, 0)
        media_text.pack_start(self.media_artist, False, False, 0)
        media_card.pack_start(media_text, True, True, 0)

        for sym, act in (("⏮", "prev"), ("⏯", "play-pause"), ("⏭", "next")):
            btn = Gtk.Button(label=sym)
            btn.get_style_context().add_class("notch-btn")
            btn.connect("clicked", lambda _w, a=act: self._media_action(a))
            media_card.pack_start(btn, False, False, 0)
        self.body.pack_start(media_card, False, False, 0)

        # Quick action buttons
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for label, cmd in (
            ("Search", [find_blood_bin("blood_search_ui")]),
            ("Tile", [BLOOD_WINDOWS, "tile", "master-stack"]),
            ("Browser", [find_blood_bin("blood_browser_ui")]),
            ("Clear", [BLOOD_NOTCH, "notify-clear"]),
        ):
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("notch-btn")
            btn.connect("clicked", lambda _w, c=cmd: self._launch_cmd(c))
            actions.pack_start(btn, True, True, 0)
        self.body.pack_start(actions, False, False, 0)

        # Notifications box
        self.notif_label = Gtk.Label(label="", xalign=0)
        self.notif_label.get_style_context().add_class("notch-muted")
        self.notif_label.set_line_wrap(True)
        self.body.pack_start(self.notif_label, False, False, 0)

        self.show_all()
        self.body.hide()
        self._recenter()
        self._refresh()
        GLib.timeout_add(1000, self._refresh)

    def _make_meter(self, parent: Gtk.Box, name: str):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        lbl = Gtk.Label(label=f"{name} 0%", xalign=0)
        lbl.get_style_context().add_class("notch-muted")
        bar = Gtk.ProgressBar()
        bar.set_fraction(0.0)
        col.pack_start(lbl, False, False, 0)
        col.pack_start(bar, False, False, 0)
        parent.pack_start(col, True, True, 0)
        return bar, lbl

    def _on_pill_click(self, _widget, event) -> bool:
        if event.button == 1:
            # Only toggle when clicking header area (not inner buttons).
            if event.y <= 36 or not self.expanded:
                self.toggle_expand()
        return False

    def toggle_expand(self) -> None:
        self.expanded = not self.expanded
        ctx = self.pill.get_style_context()
        if self.expanded:
            ctx.add_class("expanded")
            self.body.show()
            self.pill.set_size_request(420, -1)
        else:
            ctx.remove_class("expanded")
            self.body.hide()
            self.pill.set_size_request(220, -1)
        GLib.idle_add(self._recenter)

    def _recenter(self) -> bool:
        display = Gdk.Display.get_default()
        if display is None:
            return False
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        if monitor is None:
            return False
        geom = monitor.get_geometry()
        alloc = self.get_allocation()
        w = max(alloc.width, 420 if self.expanded else 220)
        x = geom.x + (geom.width - w) // 2
        self.move(x, geom.y)
        return False

    def _media_action(self, action: str) -> None:
        run_blood_notch("media", action)
        GLib.timeout_add(150, self._refresh_once)

    def _launch_cmd(self, cmd: list) -> None:
        try:
            subprocess.Popen(cmd, start_new_session=True)
        except OSError:
            pass
        if cmd and cmd[-1] == "notify-clear":
            GLib.timeout_add(150, self._refresh_once)

    def _refresh_once(self) -> bool:
        self._refresh()
        return False

    def _refresh(self) -> bool:
        raw = run_blood_notch("snapshot")
        if not raw:
            return True
        try:
            snap = json.loads(raw)
        except json.JSONDecodeError:
            return True
        self.last_snap = snap

        clock = snap.get("clock", "--:--")
        cpu = int(snap.get("cpu_percent", 0))
        mem = snap.get("mem", {})
        mem_pct = int(mem.get("percent", 0))
        bat = snap.get("battery", {})
        bat_pct = int(bat.get("percent", 100))
        bat_present = bool(bat.get("present", False))
        media = snap.get("media", {})
        notifs = snap.get("notifications", [])

        if media.get("playing") and media.get("title"):
            t = media["title"]
            if len(t) > 18:
                t = t[:17] + "…"
            self.pill_label.set_text(f"♫ {t} · {clock}")
        elif bat_present:
            self.pill_label.set_text(f"{clock}  ·  CPU {cpu}%  ·  {bat_pct}%")
        else:
            self.pill_label.set_text(f"{clock}  ·  CPU {cpu}%  ·  RAM {mem_pct}%")

        self.cpu_bar.set_fraction(min(1.0, max(0.0, cpu / 100.0)))
        self.cpu_lbl.set_text(f"CPU {cpu}%")
        self.ram_bar.set_fraction(min(1.0, max(0.0, mem_pct / 100.0)))
        self.ram_lbl.set_text(f"RAM {mem_pct}%")
        self.bat_bar.set_fraction(min(1.0, max(0.0, bat_pct / 100.0)))
        self.bat_lbl.set_text(f"BAT {bat_pct}%" if bat_present else "AC")

        if media.get("title"):
            self.media_title.set_text(media["title"])
            self.media_artist.set_text(f"{media.get('artist', '')} · {media.get('status', '')}".strip(" ·"))
        else:
            self.media_title.set_text("Nothing playing")
            self.media_artist.set_text("MPRIS idle")

        if notifs:
            lines = [f"• [{n.get('app', 'App')}] {n.get('summary', '')}" for n in notifs[:4]]
            self.notif_label.set_text("\n".join(lines))
            self.notif_label.show()
        else:
            self.notif_label.hide()

        self._recenter()
        return True


def write_pid() -> None:
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))


def send_toggle_to_running() -> bool:
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        os.kill(pid, signal.SIGUSR1)
        return True
    except (OSError, ValueError):
        return False


def main() -> None:
    if "--toggle" in sys.argv:
        if send_toggle_to_running():
            return
    write_pid()
    win = BloodNotchWindow()

    def handle_toggle(*_args):
        GLib.idle_add(win.toggle_expand)

    signal.signal(signal.SIGUSR1, handle_toggle)
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
