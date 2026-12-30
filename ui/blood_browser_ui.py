#!/usr/bin/python3
"""
blood_browser_ui — Minimal, fast WebKit2GTK browser for Linux Mint Xfce.
Features:
  - Live theme & home_url from ~/.config/mint-blood-suite/config.json
  - Session restore & save on close
  - Live blocked-tracker counter badge + EasyList/hosts filter compilation
  - Omnibar autocomplete (bookmarks + history via `blood_browser suggest`)
  - Private / ephemeral tab (Ctrl+Shift+N)
  - Reader mode CSS (Ctrl+Alt+R) & Force Dark Mode CSS (Ctrl+Shift+D)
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


def load_config() -> dict:
    path = os.path.expanduser(
        os.path.join(os.environ.get("XDG_CONFIG_HOME", "~/.config"), "mint-blood-suite", "config.json")
    )
    defaults = {
        "theme": {"accent_glow": "#e74c3c", "bg": "#111216", "surface": "#1a1c23", "text": "#eceff4"},
        "browser": {"home_url": "https://duckduckgo.com", "adblock_enabled": True},
    }
    try:
        with open(path, "r", encoding="utf-8") as f:
            user = json.load(f)
        for k in ("theme", "browser"):
            if isinstance(user.get(k), dict):
                defaults[k].update(user[k])
    except (OSError, json.JSONDecodeError):
        pass
    return defaults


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
HOME_URL = CFG["browser"].get("home_url", "https://duckduckgo.com")
BLOOD_BROWSER = find_bin("blood_browser")

DARK_CSS = """
html { filter: invert(0.9) hue-rotate(180deg) !important; background: #111216 !important; }
img, video, picture, canvas, iframe { filter: invert(1) hue-rotate(180deg) !important; }
"""

READER_CSS = """
body { max-width: 72ch !important; margin: 2em auto !important; padding: 0 1.2em !important; font-family: Georgia, serif !important; font-size: 19px !important; line-height: 1.65 !important; color: #e6e8ee !important; background: #14161c !important; }
header, nav, aside, footer, [role="banner"], [role="navigation"] { display: none !important; }
"""

CSS = f"""
window {{ background-color: {THEME["bg"]}; color: {THEME["text"]}; }}
#toolbar {{ background-color: {THEME["surface"]}; padding: 6px 8px; border-bottom: 1px solid {THEME["accent_glow"]}; }}
#bookmarks-bar {{ background-color: {THEME["bg"]}; padding: 3px 8px; border-bottom: 1px solid rgba(255,255,255,0.06); }}
#omnibar {{ background-color: {THEME["bg"]}; color: {THEME["text"]}; border: 1px solid rgba(255,255,255,0.14); border-radius: 10px; padding: 4px 10px; font-size: 13px; }}
#omnibar:focus {{ border-color: {THEME["accent_glow"]}; }}
button.nav-btn {{ background: transparent; color: {THEME["text"]}; border: none; border-radius: 8px; padding: 4px 8px; }}
button.nav-btn:hover {{ background: rgba(231,76,60,0.22); }}
button.bm-btn {{ background: transparent; color: #b8bfce; border: none; border-radius: 6px; padding: 2px 8px; font-size: 11px; }}
button.bm-btn:hover {{ background: rgba(255,255,255,0.08); color: {THEME["text"]}; }}
"""


def run_bb(*args: str) -> str:
    try:
        res = subprocess.run([BLOOD_BROWSER, *args], capture_output=True, text=True, timeout=2)
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class BloodBrowserWindow(Gtk.Window):
    def __init__(self, initial_url: str = "") -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("Blood Browser")
        self.set_default_size(1240, 800)
        self.blocked_session = 0
        self.dark_sheet = WebKit2.UserStyleSheet(DARK_CSS, WebKit2.UserContentInjectedFrames.TOP_FRAME, WebKit2.UserStyleLevel.USER, None, None)
        self.reader_sheet = WebKit2.UserStyleSheet(READER_CSS, WebKit2.UserContentInjectedFrames.TOP_FRAME, WebKit2.UserStyleLevel.USER, None, None)
        self.dark_on = False
        self.reader_on = False

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.ucm = WebKit2.UserContentManager()
        if CFG["browser"].get("adblock_enabled", True):
            self._load_adblock_rules()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(root)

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
        self.omnibar.connect("changed", self._update_completions)
        self.completion_store = Gtk.ListStore(str, str)
        completion = Gtk.EntryCompletion()
        completion.set_model(self.completion_store)
        completion.set_text_column(0)
        completion.connect("match-selected", self._on_completion_selected)
        self.omnibar.set_completion(completion)
        toolbar.pack_start(self.omnibar, True, True, 0)

        self.shield_lbl = Gtk.Label(label="🛡 0")
        toolbar.pack_start(self.shield_lbl, False, False, 4)

        for label, tooltip, cb in (
            ("☾", "Toggle Dark Mode CSS (Ctrl+Shift+D)", self._toggle_dark),
            ("📖", "Toggle Reader Mode (Ctrl+Alt+R)", self._toggle_reader),
            ("★", "Bookmark (Ctrl+D)", self._on_bookmark_current),
            ("🕶", "New Private Tab (Ctrl+Shift+N)", lambda _w: self.add_tab(HOME_URL, private=True)),
            ("+", "New Tab (Ctrl+T)", lambda _w: self.add_tab(HOME_URL)),
        ):
            btn = Gtk.Button(label=label)
            btn.set_tooltip_text(tooltip)
            btn.get_style_context().add_class("nav-btn")
            btn.connect("clicked", cb)
            toolbar.pack_start(btn, False, False, 0)
        root.pack_start(toolbar, False, False, 0)

        self.bm_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.bm_bar.set_name("bookmarks-bar")
        root.pack_start(self.bm_bar, False, False, 0)
        self._reload_bookmarks_bar()

        self.notebook = Gtk.Notebook()
        self.notebook.set_scrollable(True)
        self.notebook.connect("switch-page", self._on_switch_page)
        root.pack_start(self.notebook, True, True, 0)

        self.connect("key-press-event", self._on_key_press)
        self.connect("delete-event", self._on_close)

        if initial_url:
            self.add_tab(initial_url)
        else:
            restored = self._load_session()
            if restored:
                for u in restored:
                    self.add_tab(u)
            else:
                self.add_tab(HOME_URL)
        self.show_all()

    def _load_session(self) -> list:
        try:
            return json.loads(run_bb("session-load") or "[]")
        except json.JSONDecodeError:
            return []

    def _save_session(self) -> None:
        urls = []
        for i in range(self.notebook.get_n_pages()):
            v = self.notebook.get_nth_page(i)
            if not getattr(v, "_blood_private", False):
                u = v.get_uri() or ""
                if u.startswith("http"):
                    urls.append(u)
        if urls:
            run_bb("session-save", *urls)

    def _on_close(self, *_args) -> bool:
        self._save_session()
        Gtk.main_quit()
        return False

    def _load_adblock_rules(self) -> None:
        try:
            domains = json.loads(run_bb("rules") or "[]")
        except json.JSONDecodeError:
            domains = []
        if not domains:
            return
        entries = []
        for d in domains[:1500]:
            escaped = d.replace(".", r"\.")
            entries.append({
                "trigger": {"url-filter": f"^https?://([a-z0-9-]+\\.)*{escaped}/"},
                "action": {"type": "block"},
            })
        store_dir = os.path.expanduser("~/.cache/mint-blood-suite/adblock")
        os.makedirs(store_dir, exist_ok=True)
        try:
            store = WebKit2.UserContentFilterStore.new(store_dir)
            def _on_saved(s, res):
                try:
                    self.ucm.add_filter(s.save_finish(res))
                except Exception:
                    pass
            store.save("blood-adblock", bytes(json.dumps(entries), "utf-8"), None, _on_saved)
        except Exception:
            pass

    def _toggle_dark(self, _w=None) -> None:
        self.dark_on = not self.dark_on
        self.ucm.remove_all_style_sheets()
        if self.dark_on:
            self.ucm.add_style_sheet(self.dark_sheet)
        if self.reader_on:
            self.ucm.add_style_sheet(self.reader_sheet)

    def _toggle_reader(self, _w=None) -> None:
        self.reader_on = not self.reader_on
        self.ucm.remove_all_style_sheets()
        if self.dark_on:
            self.ucm.add_style_sheet(self.dark_sheet)
        if self.reader_on:
            self.ucm.add_style_sheet(self.reader_sheet)

    def _update_completions(self, entry: Gtk.Entry) -> None:
        q = entry.get_text().strip()
        if len(q) < 2:
            return
        try:
            items = json.loads(run_bb("suggest", q) or "[]")
        except json.JSONDecodeError:
            return
        self.completion_store.clear()
        for it in items:
            self.completion_store.append([it.get("url", ""), it.get("title", "")])

    def _on_completion_selected(self, _comp, model, itr) -> bool:
        url = model[itr][0]
        self._navigate(self._current_view(), url)
        return True

    def _reload_bookmarks_bar(self) -> None:
        for child in self.bm_bar.get_children():
            self.bm_bar.remove(child)
        try:
            items = json.loads(run_bb("bookmarks") or "[]")
        except json.JSONDecodeError:
            items = []
        for bm in items[:10]:
            btn = Gtk.Button(label=bm.get("title", "Link"))
            btn.get_style_context().add_class("bm-btn")
            url = bm.get("url", HOME_URL)
            btn.connect("clicked", lambda _w, u=url: self._current_view().load_uri(u))
            self.bm_bar.pack_start(btn, False, False, 0)
        self.bm_bar.show_all()

    def add_tab(self, url: str, private: bool = False) -> None:
        if private:
            ctx = WebKit2.WebContext.new_ephemeral()
            view = WebKit2.WebView.new_with_context(ctx)
        else:
            view = WebKit2.WebView.new_with_user_content_manager(self.ucm)
        view._blood_private = private  # type: ignore[attr-defined]
        settings = view.get_settings()
        settings.set_enable_developer_extras(True)
        settings.set_enable_smooth_scrolling(True)

        tab_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        tab_lbl = Gtk.Label(label="Private" if private else "New Tab")
        close_btn = Gtk.Button(label="×")
        close_btn.get_style_context().add_class("nav-btn")
        close_btn.connect("clicked", lambda _w, v=view: self._close_tab(v))
        tab_box.pack_start(tab_lbl, False, False, 0)
        tab_box.pack_start(close_btn, False, False, 0)
        tab_box.show_all()

        prefix = "🕶 " if private else ""
        view.connect("notify::title", lambda v, _p, lbl=tab_lbl, pf=prefix: lbl.set_text(pf + (v.get_title() or "Tab")[:20]))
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
            self._on_close()

    def _current_view(self) -> WebKit2.WebView:
        return self.notebook.get_nth_page(self.notebook.get_current_page())

    def _navigate(self, view: WebKit2.WebView, raw_input: str) -> None:
        url = raw_input
        try:
            url = json.loads(run_bb("resolve", raw_input) or "{}").get("url", raw_input)
        except json.JSONDecodeError:
            pass
        view.load_uri(url)

    def _on_omnibar_activate(self, entry: Gtk.Entry) -> None:
        self._navigate(self._current_view(), entry.get_text())

    def _on_uri_changed(self, view: WebKit2.WebView, _param) -> None:
        if view == self._current_view():
            self.omnibar.set_text(view.get_uri() or "")

    def _on_load_changed(self, view: WebKit2.WebView, event) -> None:
        if event == WebKit2.LoadEvent.FINISHED and not getattr(view, "_blood_private", False):
            uri = view.get_uri() or ""
            title = view.get_title() or uri
            if uri.startswith("http"):
                run_bb("history-add", uri, title)

    def _on_decide_policy(self, _view, decision, decision_type) -> bool:
        if decision_type == WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
            uri = decision.get_navigation_action().get_request().get_uri() or ""
            try:
                verdict = json.loads(run_bb("check-url", uri) or "{}")
                if verdict.get("blocked"):
                    self.blocked_session += 1
                    self.shield_lbl.set_text(f"🛡 {self.blocked_session}")
                    decision.ignore()
                    return True
            except json.JSONDecodeError:
                pass
        return False

    def _on_switch_page(self, _nb, page: WebKit2.WebView, _idx: int) -> None:
        self.omnibar.set_text(page.get_uri() or "")

    def _on_bookmark_current(self, _btn=None) -> None:
        view = self._current_view()
        uri = view.get_uri() or ""
        if uri:
            run_bb("bookmark-add", uri, view.get_title() or uri)
            self._reload_bookmarks_bar()

    def _on_key_press(self, _w, event) -> bool:
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        alt = bool(event.state & Gdk.ModifierType.MOD1_MASK)
        k = event.keyval
        if ctrl and shift and k in (Gdk.KEY_N, Gdk.KEY_n):
            self.add_tab(HOME_URL, private=True)
            return True
        if ctrl and shift and k in (Gdk.KEY_D, Gdk.KEY_d):
            self._toggle_dark()
            return True
        if ctrl and alt and k in (Gdk.KEY_R, Gdk.KEY_r):
            self._toggle_reader()
            return True
        if ctrl and k == Gdk.KEY_l:
            self.omnibar.grab_focus()
            self.omnibar.select_region(0, -1)
            return True
        if ctrl and k == Gdk.KEY_t:
            self.add_tab(HOME_URL)
            self.omnibar.grab_focus()
            return True
        if ctrl and k == Gdk.KEY_w:
            self._close_tab(self._current_view())
            return True
        if ctrl and k == Gdk.KEY_r:
            self._current_view().reload()
            return True
        if ctrl and k == Gdk.KEY_d:
            self._on_bookmark_current()
            return True
        if ctrl and k == Gdk.KEY_k:
            self._open_palette()
            return True
        if ctrl and k == Gdk.KEY_Tab:
            n = self.notebook.get_n_pages()
            if n > 1:
                self.notebook.set_current_page((self.notebook.get_current_page() + 1) % n)
            return True
        return False

    def _suspend_inactive_tabs(self) -> None:
        cur = self.notebook.get_current_page()
        for i in range(self.notebook.get_n_pages()):
            if i != cur:
                v = self.notebook.get_nth_page(i)
                try:
                    v.terminate_web_process()
                except Exception:
                    pass

    def _open_palette(self) -> None:
        dlg = Gtk.Dialog(title="Command Palette", transient_for=self, modal=True)
        dlg.set_default_size(520, 360)
        box = dlg.get_content_area()
        entry = Gtk.Entry()
        entry.set_placeholder_text("Search actions, tabs, bookmarks, history...")
        listbox = Gtk.ListBox()
        items_ref = {"items": []}

        def refresh(_e=None):
            try:
                items = json.loads(run_bb("palette", entry.get_text()) or "[]")
            except json.JSONDecodeError:
                items = []
            items_ref["items"] = items
            for c in listbox.get_children():
                listbox.remove(c)
            for it in items:
                row = Gtk.ListBoxRow()
                lbl = Gtk.Label(label=f"[{it.get('kind', '').upper()}]  {it.get('title', '')}  —  {it.get('subtitle', '')}", xalign=0)
                lbl.set_ellipsize(3)
                row.add(lbl)
                listbox.add(row)
            listbox.show_all()

        def activate_row(row):
            if not row:
                return
            idx = row.get_index()
            if 0 <= idx < len(items_ref["items"]):
                act = items_ref["items"][idx].get("action", "")
                if act.startswith("open:"):
                    self.add_tab(act[5:])
                elif act == "action:dark":
                    self._toggle_dark()
                elif act == "action:reader":
                    self._toggle_reader()
                elif act == "action:private":
                    self.add_tab(HOME_URL, private=True)
                elif act == "action:suspend":
                    self._suspend_inactive_tabs()
                elif act == "action:update-blocklist":
                    subprocess.Popen([BLOOD_BROWSER, "update-blocklist"])
                elif act == "action:export-bookmarks":
                    out_p = os.path.expanduser("~/bookmarks-blood.html")
                    run_bb("export-bookmarks", out_p)
                elif act == "action:clear-history":
                    run_bb("history-clear")
            dlg.destroy()

        entry.connect("changed", refresh)
        entry.connect("activate", lambda _e: activate_row(listbox.get_row_at_index(0)))
        listbox.connect("row-activated", lambda _lb, r: activate_row(r))
        box.pack_start(entry, False, False, 6)
        sc = Gtk.ScrolledWindow()
        sc.add(listbox)
        box.pack_start(sc, True, True, 6)
        refresh()
        dlg.show_all()
        entry.grab_focus()


def main() -> None:
    import signal
    initial = sys.argv[1] if len(sys.argv) > 1 else ""
    win = BloodBrowserWindow(initial)
    pid_p = os.path.expanduser("~/.cache/mint-blood-suite/browser.pid")
    os.makedirs(os.path.dirname(pid_p), exist_ok=True)
    with open(pid_p, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    def reload_theme(*_a):
        t = load_config()["theme"]
        css = f"""
        window {{ background-color: {t["bg"]}; color: {t["text"]}; }}
        #toolbar {{ background-color: {t["surface"]}; border-bottom: 1px solid {t["accent_glow"]}; }}
        #bookmarks-bar {{ background-color: {t["bg"]}; }}
        #omnibar {{ background-color: {t["bg"]}; color: {t["text"]}; }}
        #omnibar:focus {{ border-color: {t["accent_glow"]}; }}
        """
        prov = Gtk.CssProvider()
        prov.load_from_data(css.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(win.get_screen(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    signal.signal(signal.SIGUSR2, lambda *_a: __import__("gi.repository.GLib", fromlist=["GLib"]).idle_add(reload_theme))
    Gtk.main()


if __name__ == "__main__":
    main()
