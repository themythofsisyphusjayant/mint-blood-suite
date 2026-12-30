#!/usr/bin/python3
"""
blood_notch_ui — Top-center Dynamic Notch / Island overlay for Linux Mint Xfce.
Features:
  - Live theme & dimensions from ~/.config/mint-blood-suite/config.json
  - Live clock, CPU %, CPU temp, RAM %, net RX/TX speed, battery, workspace dots
  - Pomodoro focus timer (start 25m / 5m / stop)
  - MPRIS media controls + local album art
  - Volume & brightness sliders (pactl/wpctl + brightnessctl)
  - Real D-Bus notification capture via dbus-monitor
  - Drag-and-drop temporary file shelf
"""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import urllib.parse

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk


def load_config() -> dict:
    path = os.path.expanduser(
        os.path.join(os.environ.get("XDG_CONFIG_HOME", "~/.config"), "mint-blood-suite", "config.json")
    )
    defaults = {
        "theme": {
            "accent": "#c0392b",
            "accent_glow": "#e74c3c",
            "bg": "#111216",
            "surface": "#1a1c23",
            "surface_alt": "#232630",
            "text": "#eceff4",
            "muted": "#8e95a8",
            "radius": 18,
        },
        "notch": {
            "width_collapsed": 220,
            "width_expanded": 440,
            "poll_ms": 1000,
        },
    }
    try:
        with open(path, "r", encoding="utf-8") as f:
            user = json.load(f)
        for k in ("theme", "notch"):
            if isinstance(user.get(k), dict):
                defaults[k].update(user[k])
    except (OSError, json.JSONDecodeError):
        pass
    return defaults


def hex_to_rgba(h: str, alpha: float) -> str:
    h = h.lstrip("#")
    if len(h) != 6:
        return f"rgba(17, 18, 22, {alpha})"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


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
NOTCH_CFG = CFG["notch"]
BLOOD_NOTCH = find_bin("blood_notch")
BLOOD_WINDOWS = find_bin("blood_windows")
PID_FILE = os.path.expanduser("~/.cache/mint-blood-suite/notch.pid")

CSS = f"""
window {{
    background-color: transparent;
}}
#notch-pill {{
    background-color: {hex_to_rgba(THEME["bg"], 0.94)};
    border: 1px solid {hex_to_rgba(THEME["accent_glow"], 0.45)};
    border-top: none;
    border-radius: 0px 0px {THEME["radius"]}px {THEME["radius"]}px;
    padding: 6px 16px 8px 16px;
}}
#notch-pill.expanded {{
    border-radius: 0px 0px {int(THEME["radius"]) + 4}px {int(THEME["radius"]) + 4}px;
    padding: 12px 18px 16px 18px;
    border-color: {hex_to_rgba(THEME["accent_glow"], 0.78)};
}}
.notch-title {{
    color: {THEME["text"]};
    font-weight: 700;
    font-size: 12px;
}}
.notch-accent {{
    color: {THEME["accent_glow"]};
    font-weight: 800;
    font-size: 11px;
}}
.notch-muted {{
    color: {THEME["muted"]};
    font-size: 10px;
}}
.notch-card {{
    background-color: {hex_to_rgba(THEME["surface"], 0.94)};
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 12px;
    padding: 8px 10px;
}}
button.notch-btn {{
    background: {hex_to_rgba(THEME["surface_alt"], 0.95)};
    color: {THEME["text"]};
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 10px;
    font-weight: 600;
}}
button.notch-btn:hover {{
    background: {hex_to_rgba(THEME["accent_glow"], 0.28)};
    border-color: {THEME["accent_glow"]};
}}
progressbar trough {{
    background-color: rgba(255, 255, 255, 0.08);
    border-radius: 6px;
    min-height: 6px;
}}
progressbar progress {{
    background-color: {THEME["accent_glow"]};
    border-radius: 6px;
    min-height: 6px;
}}
scale highlight {{
    background-color: {THEME["accent_glow"]};
}}
"""


def run_blood_notch(*args: str) -> str:
    try:
        res = subprocess.run([BLOOD_NOTCH, *args], capture_output=True, text=True, timeout=2)
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def set_system_volume(pct: int) -> None:
    run_blood_notch("volume-set", str(max(0, min(150, int(pct)))))


def set_brightness(pct: int) -> None:
    run_blood_notch("brightness-set", str(max(5, min(100, int(pct)))))


def get_system_volume() -> int:
    raw = run_blood_notch("volume-get")
    try:
        return max(0, min(100, int(raw)))
    except ValueError:
        return 70


def get_system_brightness() -> int:
    raw = run_blood_notch("brightness-get")
    try:
        return max(5, min(100, int(raw)))
    except ValueError:
        return 80


def start_dbus_notification_listener() -> None:
    """Best-effort listener capturing org.freedesktop.Notifications.Notify via dbus-monitor."""
    if not shutil.which("dbus-monitor"):
        return

    def worker() -> None:
        try:
            proc = subprocess.Popen(
                ["dbus-monitor", "interface='org.freedesktop.Notifications',member='Notify'"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            strings = []
            in_notify = False
            assert proc.stdout is not None
            for line in proc.stdout:
                if "member=Notify" in line:
                    in_notify = True
                    strings = []
                elif in_notify and line.strip().startswith("string "):
                    m = re.search(r'string "(.*)"', line)
                    if m:
                        strings.append(m.group(1))
                    if len(strings) >= 4:
                        app = strings[0] or "Desktop"
                        summary = strings[2] or strings[3]
                        if summary:
                            run_blood_notch("notify-add", app[:24], summary[:90])
                        in_notify = False
                        strings = []
        except (OSError, subprocess.SubprocessError):
            pass

    threading.Thread(target=worker, daemon=True).start()


class BloodNotchWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.expanded = False
        self.last_art_url = ""
        self._suppress_sliders = False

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
        Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.event_box = Gtk.EventBox()
        self.event_box.set_visible_window(False)
        self.event_box.connect("button-press-event", self._on_pill_click)
        self.add(self.event_box)

        # Drag-and-drop file shelf target
        self.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY)
        self.drag_dest_add_uri_targets()
        self.connect("drag-data-received", self._on_drag_received)

        self.pill = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.pill.set_name("notch-pill")
        self.event_box.add(self.pill)

        # Collapsed header
        self.header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.dot = Gtk.Label(label="●")
        self.dot.get_style_context().add_class("notch-accent")
        self.pill_label = Gtk.Label(label="--:--")
        self.pill_label.get_style_context().add_class("notch-title")
        self.ws_label = Gtk.Label(label="")
        self.ws_label.get_style_context().add_class("notch-muted")
        self.header.pack_start(self.dot, False, False, 0)
        self.header.pack_start(self.pill_label, True, True, 0)
        self.header.pack_end(self.ws_label, False, False, 0)
        self.pill.pack_start(self.header, False, False, 0)

        # Expanded body
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.pill.pack_start(self.body, False, False, 0)

        # Stats card (CPU, RAM, BAT) + sub row (temp + net speed)
        stats_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        stats_card.get_style_context().add_class("notch-card")
        meters = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.cpu_bar, self.cpu_lbl = self._make_meter(meters, "CPU")
        self.ram_bar, self.ram_lbl = self._make_meter(meters, "RAM")
        self.bat_bar, self.bat_lbl = self._make_meter(meters, "PWR")
        stats_card.pack_start(meters, False, False, 0)
        self.sub_stats = Gtk.Label(label="↓ 0 KiB/s  ↑ 0 KiB/s", xalign=0)
        self.sub_stats.get_style_context().add_class("notch-muted")
        stats_card.pack_start(self.sub_stats, False, False, 0)
        self.body.pack_start(stats_card, False, False, 0)

        # Media card with optional album art
        media_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        media_card.get_style_context().add_class("notch-card")
        self.art_img = Gtk.Image()
        self.art_img.set_pixel_size(38)
        media_card.pack_start(self.art_img, False, False, 0)
        media_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.media_title = Gtk.Label(label="Nothing playing", xalign=0)
        self.media_title.get_style_context().add_class("notch-title")
        self.media_title.set_ellipsize(3)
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

        # Sliders card (Volume + Brightness)
        sliders_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        sliders_card.get_style_context().add_class("notch-card")
        vol_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        vol_lbl = Gtk.Label(label="🔊")
        self.vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        self.vol_scale.set_draw_value(False)
        self.vol_scale.set_value(70)
        self.vol_scale.connect("value-changed", lambda s: None if self._suppress_sliders else set_system_volume(s.get_value()))
        vol_box.pack_start(vol_lbl, False, False, 0)
        vol_box.pack_start(self.vol_scale, True, True, 0)

        br_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        br_lbl = Gtk.Label(label="☀")
        self.br_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 5)
        self.br_scale.set_draw_value(False)
        self.br_scale.set_value(80)
        self.br_scale.connect("value-changed", lambda s: None if self._suppress_sliders else set_brightness(s.get_value()))
        br_box.pack_start(br_lbl, False, False, 0)
        br_box.pack_start(self.br_scale, True, True, 0)

        sliders_card.pack_start(vol_box, True, True, 0)
        sliders_card.pack_start(br_box, True, True, 0)
        self.body.pack_start(sliders_card, False, False, 0)

        # Focus timer + quick actions row
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        for label, cb in (
            ("⏱ 25m", lambda _w: self._timer_cmd("timer-start", "25")),
            ("⏱ 5m", lambda _w: self._timer_cmd("timer-start", "5")),
            ("Stop", lambda _w: self._timer_cmd("timer-stop")),
            ("Search", lambda _w: self._launch([find_bin("blood_search_ui")])),
            ("Tile", lambda _w: self._launch([BLOOD_WINDOWS, "tile"])),
            ("Clear", lambda _w: self._clear_all()),
        ):
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("notch-btn")
            btn.connect("clicked", cb)
            actions.pack_start(btn, True, True, 0)
        self.body.pack_start(actions, False, False, 0)

        # Notifications + File Shelf summary
        self.notif_label = Gtk.Label(label="", xalign=0)
        self.notif_label.get_style_context().add_class("notch-muted")
        self.notif_label.set_line_wrap(True)
        self.body.pack_start(self.notif_label, False, False, 0)

        self.shelf_label = Gtk.Label(label="Drop files here to stash on Notch shelf", xalign=0)
        self.shelf_label.get_style_context().add_class("notch-muted")
        self.shelf_label.set_line_wrap(True)
        self.body.pack_start(self.shelf_label, False, False, 0)

        self.show_all()
        self.body.hide()
        self.pill.set_size_request(int(NOTCH_CFG.get("width_collapsed", 220)), -1)
        self._recenter()
        self._refresh()
        start_dbus_notification_listener()
        GLib.timeout_add(int(NOTCH_CFG.get("poll_ms", 1000)), self._refresh)

    def _make_meter(self, parent: Gtk.Box, name: str):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        lbl = Gtk.Label(label=f"{name} 0%", xalign=0)
        lbl.get_style_context().add_class("notch-muted")
        bar = Gtk.ProgressBar()
        col.pack_start(lbl, False, False, 0)
        col.pack_start(bar, False, False, 0)
        parent.pack_start(col, True, True, 0)
        return bar, lbl

    def _on_drag_received(self, _w, _ctx, _x, _y, data, _info, _time) -> None:
        uris = data.get_uris()
        for uri in uris:
            if uri.startswith("file://"):
                path = urllib.parse.unquote(uri[7:])
                run_blood_notch("shelf-add", path)
        GLib.idle_add(self._refresh_once)

    def _on_pill_click(self, _widget, event) -> bool:
        if event.button == 1 and (event.y <= 36 or not self.expanded):
            self.toggle_expand()
        return False

    def toggle_expand(self) -> None:
        self.expanded = not self.expanded
        ctx = self.pill.get_style_context()
        if self.expanded:
            ctx.add_class("expanded")
            self.body.show()
            self.pill.set_size_request(int(NOTCH_CFG.get("width_expanded", 440)), -1)
        else:
            ctx.remove_class("expanded")
            self.body.hide()
            self.pill.set_size_request(int(NOTCH_CFG.get("width_collapsed", 220)), -1)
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
        fallback_w = int(NOTCH_CFG.get("width_expanded", 440) if self.expanded else NOTCH_CFG.get("width_collapsed", 220))
        w = max(alloc.width, fallback_w)
        self.move(geom.x + (geom.width - w) // 2, geom.y)
        return False

    def _media_action(self, action: str) -> None:
        run_blood_notch("media", action)
        GLib.timeout_add(150, self._refresh_once)

    def _timer_cmd(self, *args: str) -> None:
        run_blood_notch(*args)
        GLib.timeout_add(120, self._refresh_once)

    def _clear_all(self) -> None:
        run_blood_notch("notify-clear")
        run_blood_notch("shelf-clear")
        GLib.timeout_add(120, self._refresh_once)

    def _launch(self, cmd: list) -> None:
        try:
            subprocess.Popen(cmd, start_new_session=True)
        except OSError:
            pass

    def _refresh_once(self) -> bool:
        self._refresh()
        return False

    def _update_art(self, art_url: str) -> None:
        if art_url == self.last_art_url:
            return
        self.last_art_url = art_url
        if art_url.startswith("file://"):
            p = urllib.parse.unquote(art_url[7:])
            if os.path.isfile(p):
                try:
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(p, 38, 38, True)
                    self.art_img.set_from_pixbuf(pb)
                    self.art_img.show()
                    return
                except Exception:
                    pass
        self.art_img.hide()

    def _refresh(self) -> bool:
        raw = run_blood_notch("snapshot")
        if not raw:
            return True
        try:
            snap = json.loads(raw)
        except json.JSONDecodeError:
            return True

        clock = snap.get("clock", "--:--")
        cpu = int(snap.get("cpu_percent", 0))
        temp_c = int(snap.get("cpu_temp_c", 0))
        mem_pct = int(snap.get("mem", {}).get("percent", 0))
        net = snap.get("net", {})
        rx = int(net.get("rx_kbps", 0))
        tx = int(net.get("tx_kbps", 0))
        bat = snap.get("battery", {})
        bat_pct = int(bat.get("percent", 100))
        bat_present = bool(bat.get("present", False))
        media = snap.get("media", {})
        timer = snap.get("timer", {})
        ws = snap.get("workspaces", {})
        notifs = snap.get("notifications", [])
        shelf = snap.get("shelf", [])

        if timer.get("active") and int(timer.get("remaining_s", 0)) > 0:
            rem = int(timer["remaining_s"])
            self.pill_label.set_text(f"⏱ {rem // 60:02d}:{rem % 60:02d} · {clock}")
        elif media.get("playing") and media.get("title"):
            t = media["title"]
            self.pill_label.set_text(f"♫ {t[:17] + '…' if len(t) > 18 else t} · {clock}")
        elif bat_present:
            self.pill_label.set_text(f"{clock} · {cpu}% · {bat_pct}%")
        else:
            self.pill_label.set_text(f"{clock} · CPU {cpu}% · RAM {mem_pct}%")

        ws_total = max(1, int(ws.get("total", 1)))
        ws_cur = int(ws.get("current", 0))
        self.ws_label.set_text(" ".join("●" if i == ws_cur else "○" for i in range(min(ws_total, 6))))

        self.cpu_bar.set_fraction(min(1.0, max(0.0, cpu / 100.0)))
        self.cpu_lbl.set_text(f"CPU {cpu}% ({temp_c}°C)" if temp_c > 0 else f"CPU {cpu}%")
        self.ram_bar.set_fraction(min(1.0, max(0.0, mem_pct / 100.0)))
        self.ram_lbl.set_text(f"RAM {mem_pct}%")
        self.bat_bar.set_fraction(min(1.0, max(0.0, bat_pct / 100.0)))
        self.bat_lbl.set_text(f"BAT {bat_pct}%" if bat_present else "AC")
        self.sub_stats.set_text(f"↓ {rx} KiB/s  ↑ {tx} KiB/s   ·   {snap.get('date', '')}")

        self._suppress_sliders = True
        try:
            self.vol_scale.set_value(get_system_volume())
            self.br_scale.set_value(get_system_brightness())
        finally:
            self._suppress_sliders = False

        if media.get("title"):
            self.media_title.set_text(media["title"])
            self.media_artist.set_text(f"{media.get('artist', '')} · {media.get('status', '')}".strip(" ·"))
            self._update_art(media.get("art_url", ""))
        else:
            self.media_title.set_text("Nothing playing")
            self.media_artist.set_text("MPRIS idle")
            self._update_art("")

        if notifs:
            self.notif_label.set_text("\n".join(f"• [{n.get('app', 'App')}] {n.get('summary', '')}" for n in notifs[:4]))
            self.notif_label.show()
        else:
            self.notif_label.hide()

        if shelf:
            names = [os.path.basename(p) for p in shelf[:4]]
            self.shelf_label.set_text("Shelf: " + "  ·  ".join(names))
        else:
            self.shelf_label.set_text("Drop files here to stash on Notch shelf")

        self._recenter()
        return True


def main() -> None:
    if "--toggle" in sys.argv:
        try:
            with open(PID_FILE, "r", encoding="utf-8") as f:
                os.kill(int(f.read().strip()), signal.SIGUSR1)
            return
        except (OSError, ValueError):
            pass
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    win = BloodNotchWindow()

    def reload_theme(*_args) -> None:
        fresh = load_config()
        t = fresh["theme"]
        css = f"""
        window {{ background-color: transparent; }}
        #notch-pill {{ background-color: {hex_to_rgba(t["bg"], 0.94)}; border: 1px solid {hex_to_rgba(t["accent_glow"], 0.45)}; border-top: none; border-radius: 0px 0px {t["radius"]}px {t["radius"]}px; }}
        #notch-pill.expanded {{ border-color: {hex_to_rgba(t["accent_glow"], 0.78)}; }}
        .notch-title {{ color: {t["text"]}; }}
        .notch-accent {{ color: {t["accent_glow"]}; }}
        .notch-muted {{ color: {t["muted"]}; }}
        progressbar progress {{ background-color: {t["accent_glow"]}; }}
        scale highlight {{ background-color: {t["accent_glow"]}; }}
        """
        prov = Gtk.CssProvider()
        prov.load_from_data(css.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(win.get_screen(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    signal.signal(signal.SIGUSR1, lambda *_a: GLib.idle_add(win.toggle_expand))
    signal.signal(signal.SIGUSR2, lambda *_a: GLib.idle_add(reload_theme))
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
