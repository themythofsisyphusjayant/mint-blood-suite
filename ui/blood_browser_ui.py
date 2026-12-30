#!/usr/bin/env python3
"""
blood_browser_ui — Minimal, fast WebKit2GTK browser for Linux Mint Xfce.
Powered by the native Blood `blood_browser` binary for:
  - Omnibar resolution & bangs (!gh, !yt, !wiki, !mint, !blood)
  - Ad / tracker domain blocklist (compiled into WebKit2 ContentFilter when available + request check)
  - Bookmarks & history persistence
"""

import json
import os
import shutil
import subprocess
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
try:
    gi.require_version("WebKit2", "4.1")
except ValueError:
    gi.require_version("WebKit2", "4.0")
from gi.repository import Gdk, Gtk, WebKit2

ACCENT = "#e74c3c"
BG = "#111216"
SURFACE = "#1a1c23"
TEXT = "#eceff4"


def find_blood_bin(name: str) -> str:
    local = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    repo_bin = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "build", name))
    if os.path.isfile(repo_bin) and os.access(repo_bin, os.X_OK):
        return repo_bin
    return shutil.which(name) or local


BLOOD_BROWSER = find_blood_bin("blood_browser")

CSS = f"""
window {{
    background-color: {BG};
    color: {TEXT};
}}
#toolbar {{
    background-color: {SURFACE};
    padding: 6px 8px;
    border-bottom: 1px solid rgba(231, 76, 60, 0.35);
}}
#bookmarks-bar {{
    background-color: {BG};
    padding: 3px 8px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}}
#omnibar {{
    background-color: {BG};
    color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 13px;
}}
#omnibar:focus {{
    border-color: {ACCENT};
}}
button.nav-btn {{
    background: transparent;
    color: {TEXT};
    border: none;
    border-radius: 8px;
    padding: 4px 8px;
}}
button.nav-btn:hover {{
    background: rgba(231, 76, 60, 0.22);
}}
button.bm-btn {{
    background: transparent;
    color: #b8bfce;
    border: none;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 11px;
}}
button.bm-btn:hover {{
    background: rgba(255, 255, 255, 0.08);
    color: {TEXT};
}}
"""


def run_bb(*args: str) -> str:
    try:
        res = subprocess.run(
            [BLOOD_BROWSER, *args],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class BloodBrowserWindow(Gtk.Window):
    def __init__(self, initial_url: str = "https://duckduckgo.com") -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("Blood Browser")
        self.set_default_size(1200, 780)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            self.get_screen(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.ucm = WebKit2.UserContentManager()
        self._load_adblock_rules()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(root)

        # Navigation toolbar
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar.set_name("toolbar")
        for label, cb in (
            ("←", lambda _w: self._current_view().go_back()),
            ("→", lambda _w: self._current_view().go_forward()),
            ("↻", lambda _w: self._current_view().reload()),
        ):
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("nav-btn")
            btn.connect("clicked", cb)
            toolbar.pack_start(btn, False, False, 0)

        self.omnibar = Gtk.Entry()
        self.omnibar.set_name("omnibar")
        self.omnibar.set_placeholder_text("URL, search, or !gh / !yt / !wiki / !mint / !blood")
        self.omnibar.connect("activate", self._on_omnibar_activate)
        toolbar.pack_start(self.omnibar, True, True, 0)

        self.shield_lbl = Gtk.Label(label="🛡")
        toolbar.pack_start(self.shield_lbl, False, False, 4)

        star_btn = Gtk.Button(label="★")
        star_btn.get_style_context().add_class("nav-btn")
        star_btn.connect("clicked", self._on_bookmark_current)
        toolbar.pack_start(star_btn, False, False, 0)

        new_tab_btn = Gtk.Button(label="+")
        new_tab_btn.get_style_context().add_class("nav-btn")
        new_tab_btn.connect("clicked", lambda _w: self.add_tab("https://duckduckgo.com"))
        toolbar.pack_start(new_tab_btn, False, False, 0)
        root.pack_start(toolbar, False, False, 0)

        # Bookmarks bar
        self.bm_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.bm_bar.set_name("bookmarks-bar")
        root.pack_start(self.bm_bar, False, False, 0)
        self._reload_bookmarks_bar()

        # Tab notebook
        self.notebook = Gtk.Notebook()
        self.notebook.set_scrollable(True)
        self.notebook.connect("switch-page", self._on_switch_page)
        root.pack_start(self.notebook, True, True, 0)

        self.connect("key-press-event", self._on_key_press)
        self.add_tab(initial_url)
        self.show_all()

    def _load_adblock_rules(self) -> None:
        raw = run_bb("rules")
        try:
            domains = json.loads(raw) if raw else []
        except json.JSONDecodeError:
            domains = []
        self._blocked_domains = tuple(domains)
        if not domains:
            return
        # Compile native WebKit2 content blocker rules JSON.
        entries = []
        for d in domains:
            escaped = d.replace(".", r"\.")
            entries.append({
                "trigger": {"url-filter": f"^https?://([a-z0-9-]+\\.)*{escaped}/"},
                "action": {"type": "block"},
            })
        rules_json = json.dumps(entries)
        store_dir = os.path.expanduser("~/.cache/mint-blood-suite/adblock")
        os.makedirs(store_dir, exist_ok=True)
        try:
            store = WebKit2.UserContentFilterStore.new(store_dir)
            def _on_saved(s, res):
                try:
                    flt = s.save_finish(res)
                    self.ucm.add_filter(flt)
                except Exception:
                    pass
            store.save(
                "blood-adblock",
                bytes(rules_json, "utf-8"),
                None,
                _on_saved,
            )
        except Exception:
            pass

    def _reload_bookmarks_bar(self) -> None:
        for child in self.bm_bar.get_children():
            self.bm_bar.remove(child)
        raw = run_bb("bookmarks")
        try:
            items = json.loads(raw) if raw else []
        except json.JSONDecodeError:
            items = []
        for bm in items[:10]:
            btn = Gtk.Button(label=bm.get("title", "Link"))
            btn.get_style_context().add_class("bm-btn")
            url = bm.get("url", "https://duckduckgo.com")
            btn.connect("clicked", lambda _w, u=url: self._current_view().load_uri(u))
            self.bm_bar.pack_start(btn, False, False, 0)
        self.bm_bar.show_all()

    def add_tab(self, url: str) -> None:
        view = WebKit2.WebView.new_with_user_content_manager(self.ucm)
        settings = view.get_settings()
        settings.set_enable_developer_extras(True)
        settings.set_enable_smooth_scrolling(True)

        tab_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        tab_lbl = Gtk.Label(label="New Tab")
        close_btn = Gtk.Button(label="×")
        close_btn.get_style_context().add_class("nav-btn")
        close_btn.connect("clicked", lambda _w, v=view: self._close_tab(v))
        tab_box.pack_start(tab_lbl, False, False, 0)
        tab_box.pack_start(close_btn, False, False, 0)
        tab_box.show_all()

        view.connect("notify::title", lambda v, _p, lbl=tab_lbl: lbl.set_text((v.get_title() or "Tab")[:22]))
        view.connect("notify::uri", self._on_uri_changed)
        view.connect("load-changed", self._on_load_changed)
        view.connect("decide-policy", self._on_decide_policy)

        idx = self.notebook.append_page(view, tab_box)
        view.show()
        self.notebook.set_current_page(idx)
        self._navigate(view, url)

    def _close_tab(self, view: WebKit2.WebView) -> None:
        idx = self.notebook.page_num(view)
        if idx >= 0:
            self.notebook.remove_page(idx)
        if self.notebook.get_n_pages() == 0:
            Gtk.main_quit()

    def _current_view(self) -> WebKit2.WebView:
        idx = self.notebook.get_current_page()
        return self.notebook.get_nth_page(idx)

    def _navigate(self, view: WebKit2.WebView, raw_input: str) -> None:
        out = run_bb("resolve", raw_input)
        url = raw_input
        try:
            data = json.loads(out) if out else {}
            url = data.get("url", raw_input)
        except json.JSONDecodeError:
            pass
        view.load_uri(url)

    def _on_omnibar_activate(self, entry: Gtk.Entry) -> None:
        self._navigate(self._current_view(), entry.get_text())

    def _on_uri_changed(self, view: WebKit2.WebView, _param) -> None:
        if view == self._current_view():
            self.omnibar.set_text(view.get_uri() or "")

    def _on_load_changed(self, view: WebKit2.WebView, event) -> None:
        if event == WebKit2.LoadEvent.FINISHED:
            uri = view.get_uri() or ""
            title = view.get_title() or uri
            if uri.startswith("http"):
                run_bb("history-add", uri, title)

    def _on_decide_policy(self, _view, decision, decision_type) -> bool:
        if decision_type == WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
            action = decision.get_navigation_action()
            uri = action.get_request().get_uri() or ""
            raw = run_bb("check-url", uri)
            try:
                verdict = json.loads(raw) if raw else {}
                if verdict.get("blocked"):
                    decision.ignore()
                    return True
            except json.JSONDecodeError:
                pass
        return False

    def _on_switch_page(self, _nb, page: WebKit2.WebView, _idx: int) -> None:
        self.omnibar.set_text(page.get_uri() or "")

    def _on_bookmark_current(self, _btn) -> None:
        view = self._current_view()
        uri = view.get_uri() or ""
        title = view.get_title() or uri
        if uri:
            run_bb("bookmark-add", uri, title)
            self._reload_bookmarks_bar()

    def _on_key_press(self, _w, event) -> bool:
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        k = event.keyval
        if ctrl and k == Gdk.KEY_l:
            self.omnibar.grab_focus()
            self.omnibar.select_region(0, -1)
            return True
        if ctrl and k == Gdk.KEY_t:
            self.add_tab("https://duckduckgo.com")
            self.omnibar.grab_focus()
            return True
        if ctrl and k == Gdk.KEY_w:
            self._close_tab(self._current_view())
            return True
        if ctrl and k == Gdk.KEY_r:
            self._current_view().reload()
            return True
        if ctrl and k == Gdk.KEY_d:
            self._on_bookmark_current(None)
            return True
        if ctrl and k == Gdk.KEY_Tab:
            n = self.notebook.get_n_pages()
            if n > 1:
                self.notebook.set_current_page((self.notebook.get_current_page() + 1) % n)
            return True
        return False


def main() -> None:
    initial = sys.argv[1] if len(sys.argv) > 1 else "https://duckduckgo.com"
    win = BloodBrowserWindow(initial)
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
