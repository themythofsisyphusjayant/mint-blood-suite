#!/usr/bin/python3
"""
blood_settings_ui — Control Center GUI for mint-blood-suite (Linux Mint Xfce).
All configuration reads/writes and live SIGUSR2 reloads are executed by native Blood `blood_ctl`.
"""

import json
import os
import shutil
import subprocess

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk


def find_bin(name: str) -> str:
    local = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    repo_bin = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "build", name))
    if os.path.isfile(repo_bin) and os.access(repo_bin, os.X_OK):
        return repo_bin
    return shutil.which(name) or local


BLOOD_CTL = find_bin("blood_ctl")
BLOOD_BROWSER = find_bin("blood_browser")


def run_ctl(*args: str) -> str:
    try:
        res = subprocess.run([BLOOD_CTL, *args], capture_output=True, text=True, timeout=5)
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def load_cfg() -> dict:
    try:
        return json.loads(run_ctl("config", "show") or "{}")
    except json.JSONDecodeError:
        return {}


class BloodSettingsWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(title="Blood Suite Settings")
        self.set_default_size(520, 520)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.cfg = load_cfg()
        self._apply_css()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(16)
        root.set_margin_bottom(16)
        root.set_margin_start(18)
        root.set_margin_end(18)
        self.add(root)

        title = Gtk.Label(label="mint-blood-suite Settings (Blood Control Plane)", xalign=0)
        title.get_style_context().add_class("hdr")
        root.pack_start(title, False, False, 0)

        grid = Gtk.Grid(column_spacing=12, row_spacing=10)
        root.pack_start(grid, False, False, 0)

        # Theme preset selector
        grid.attach(Gtk.Label(label="Theme Preset", xalign=0), 0, 0, 1, 1)
        self.preset_combo = Gtk.ComboBoxText()
        presets = ["crimson", "catppuccin", "nord", "emerald", "gruvbox"]
        cur_preset = self.cfg.get("preset", "crimson")
        for idx, p in enumerate(presets):
            self.preset_combo.append_text(p)
            if p == cur_preset:
                self.preset_combo.set_active(idx)
        self.preset_combo.connect("changed", self._on_preset_changed)
        grid.attach(self.preset_combo, 1, 0, 1, 1)

        # Corner radius
        theme = self.cfg.get("theme", {})
        self.radius_spin = self._add_spin(grid, 1, "Corner Radius (px)", int(theme.get("radius", 18)), 0, 32, "theme.radius")

        # Window settings
        win_cfg = self.cfg.get("windows", {})
        self.gap_spin = self._add_spin(grid, 2, "Window Gap (px)", int(win_cfg.get("gap", 10)), 0, 48, "windows.gap")
        self.strut_spin = self._add_spin(grid, 3, "Top Notch Strut (px)", int(win_cfg.get("top_strut", 42)), 0, 120, "windows.top_strut")
        self.ratio_spin = self._add_spin(grid, 4, "Master Ratio (%)", int(win_cfg.get("master_ratio", 55)), 25, 80, "windows.master_ratio")

        # Notch poll interval
        notch_cfg = self.cfg.get("notch", {})
        self.poll_spin = self._add_spin(grid, 5, "Notch Poll (ms)", int(notch_cfg.get("poll_ms", 1000)), 250, 5000, "notch.poll_ms")

        # Browser home URL & adblock
        br_cfg = self.cfg.get("browser", {})
        grid.attach(Gtk.Label(label="Browser Home URL", xalign=0), 0, 6, 1, 1)
        self.home_entry = Gtk.Entry()
        self.home_entry.set_text(br_cfg.get("home_url", "https://duckduckgo.com"))
        self.home_entry.connect("activate", lambda e: self._set_key("browser.home_url", e.get_text()))
        grid.attach(self.home_entry, 1, 6, 1, 1)

        grid.attach(Gtk.Label(label="Ad & Tracker Blocker", xalign=0), 0, 7, 1, 1)
        self.adblock_switch = Gtk.Switch()
        self.adblock_switch.set_active(bool(br_cfg.get("adblock_enabled", True)))
        self.adblock_switch.set_halign(Gtk.Align.START)
        self.adblock_switch.connect("state-set", lambda _w, s: self._set_key("browser.adblock_enabled", "true" if s else "false"))
        grid.attach(self.adblock_switch, 1, 7, 1, 1)

        # Action row
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        save_btn = Gtk.Button(label="Save & Live Reload")
        save_btn.connect("clicked", self._on_save_all)
        bl_btn = Gtk.Button(label="Update Blocklist")
        bl_btn.connect("clicked", self._on_update_blocklist)
        doc_btn = Gtk.Button(label="Run Doctor")
        doc_btn.connect("clicked", self._on_doctor)
        btn_row.pack_start(save_btn, True, True, 0)
        btn_row.pack_start(bl_btn, True, True, 0)
        btn_row.pack_start(doc_btn, True, True, 0)
        root.pack_start(btn_row, False, False, 0)

        self.status_lbl = Gtk.Label(label="Changes trigger live SIGUSR2 reload across running overlays.", xalign=0)
        self.status_lbl.set_line_wrap(True)
        root.pack_start(self.status_lbl, False, False, 0)

        self.show_all()

    def _apply_css(self) -> None:
        t = self.cfg.get("theme", {})
        bg = t.get("bg", "#111216")
        surface = t.get("surface", "#1a1c23")
        surface_alt = t.get("surface_alt", "#232630")
        fg = t.get("text", "#eceff4")
        acc = t.get("accent_glow", "#e74c3c")
        css = f"""
        window {{ background-color: {bg}; color: {fg}; }}
        .hdr {{ font-size: 16px; font-weight: 700; color: {acc}; }}
        entry, spinbutton, spinbutton text, combobox button {{
            background: {surface}; color: {fg};
            border: 1px solid rgba(255,255,255,0.14); border-radius: 8px;
        }}
        button {{
            background: {surface_alt}; color: {fg};
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 8px; padding: 6px 12px;
        }}
        button:hover {{ border-color: {acc}; }}
        switch:checked {{ background-color: {acc}; }}
        """
        prov = Gtk.CssProvider()
        prov.load_from_data(css.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def _add_spin(self, grid: Gtk.Grid, row: int, label: str, val: int, lo: int, hi: int, key: str) -> Gtk.SpinButton:
        grid.attach(Gtk.Label(label=label, xalign=0), 0, row, 1, 1)
        spin = Gtk.SpinButton.new_with_range(lo, hi, 1)
        spin.set_value(val)
        spin.connect("value-changed", lambda s, k=key: self._set_key(k, str(int(s.get_value()))))
        grid.attach(spin, 1, row, 1, 1)
        return spin

    def _set_key(self, key: str, value: str) -> None:
        run_ctl("config", "set", key, value)
        self.status_lbl.set_text(f"Updated {key} = {value} (SIGUSR2 sent)")

    def _on_preset_changed(self, combo: Gtk.ComboBoxText) -> None:
        p = combo.get_active_text()
        if p:
            run_ctl("theme", "set", p)
            self.cfg = load_cfg()
            self._apply_css()
            self.status_lbl.set_text(f"Switched theme to '{p}' (live reload sent).")

    def _on_save_all(self, _btn) -> None:
        self._set_key("browser.home_url", self.home_entry.get_text().strip() or "https://duckduckgo.com")
        self.status_lbl.set_text("All settings saved & live SIGUSR2 reload triggered.")

    def _on_update_blocklist(self, _btn) -> None:
        try:
            res = subprocess.run([BLOOD_BROWSER, "update-blocklist"], capture_output=True, text=True, timeout=20)
            self.status_lbl.set_text(res.stdout.strip() or res.stderr.strip() or "Blocklist update finished.")
        except (OSError, subprocess.SubprocessError) as exc:
            self.status_lbl.set_text(f"Update failed: {exc}")

    def _on_doctor(self, _btn) -> None:
        try:
            checks = json.loads(run_ctl("doctor") or "[]")
            ok_count = sum(1 for c in checks if c.get("ok"))
            missing = [c["name"] for c in checks if not c.get("ok")]
            msg = f"Doctor: {ok_count}/{len(checks)} checks OK."
            if missing:
                msg += " Missing: " + ", ".join(missing)
            self.status_lbl.set_text(msg)
        except json.JSONDecodeError:
            self.status_lbl.set_text("Doctor output unavailable.")


def main() -> None:
    win = BloodSettingsWindow()
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
