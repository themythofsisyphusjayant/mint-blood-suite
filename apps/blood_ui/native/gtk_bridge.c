#include <gtk/gtk.h>
#include <gdk/gdk.h>
#include <signal.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static char *dup_slice(const uint8_t *ptr, size_t len) {
    if (!ptr || len == 0) {
        char *empty = (char *)malloc(1);
        if (empty) empty[0] = '\0';
        return empty;
    }
    char *s = (char *)malloc(len + 1);
    if (!s) return NULL;
    memcpy(s, ptr, len);
    s[len] = '\0';
    return s;
}

static void on_exec_clicked(GtkWidget *w, gpointer data) {
    (void)w;
    const char *cmd = (const char *)data;
    if (!cmd || !cmd[0]) return;
    gchar **argv = NULL;
    GError *err = NULL;
    if (g_shell_parse_argv(cmd, NULL, &argv, &err)) {
        g_spawn_async(NULL, argv, NULL, G_SPAWN_SEARCH_PATH, NULL, NULL, NULL, NULL);
        g_strfreev(argv);
    }
    if (err) g_error_free(err);
}

static void on_quit_clicked(GtkWidget *w, gpointer data) {
    (void)w;
    (void)data;
    gtk_main_quit();
}

static gboolean on_key_esc(GtkWidget *w, GdkEventKey *ev, gpointer data) {
    (void)w;
    (void)data;
    if (ev && ev->keyval == GDK_KEY_Escape) {
        gtk_main_quit();
        return TRUE;
    }
    return FALSE;
}

typedef struct {
    GtkWidget *win;
    GtkWidget *body;
    GtkWidget *pill;
    gboolean expanded;
} NotchToggleCtx;

static NotchToggleCtx *g_notch_ctx = NULL;

static void toggle_notch_ctx(NotchToggleCtx *ctx) {
    if (!ctx || !ctx->win || !ctx->body || !ctx->pill) return;
    ctx->expanded = !ctx->expanded;
    GtkStyleContext *sc = gtk_widget_get_style_context(ctx->pill);
    if (ctx->expanded) {
        gtk_style_context_add_class(sc, "expanded");
        gtk_widget_show_all(ctx->body);
        gtk_widget_set_size_request(ctx->pill, 430, -1);
    } else {
        gtk_style_context_remove_class(sc, "expanded");
        gtk_widget_hide(ctx->body);
        gtk_widget_set_size_request(ctx->pill, 220, -1);
    }
    GdkDisplay *disp = gdk_display_get_default();
    if (disp) {
        GdkMonitor *mon = gdk_display_get_primary_monitor(disp);
        if (!mon) mon = gdk_display_get_monitor(disp, 0);
        if (mon) {
            GdkRectangle geom;
            gdk_monitor_get_geometry(mon, &geom);
            int w = ctx->expanded ? 430 : 220;
            gtk_window_move(GTK_WINDOW(ctx->win), geom.x + (geom.width - w) / 2, geom.y);
        }
    }
}

static gboolean on_toggle_click(GtkWidget *w, gpointer data) {
    (void)w;
    toggle_notch_ctx((NotchToggleCtx *)data);
    return TRUE;
}

static gboolean sigusr1_idle(gpointer data) {
    toggle_notch_ctx((NotchToggleCtx *)data);
    return FALSE;
}

static void handle_sigusr1(int sig) {
    (void)sig;
    if (g_notch_ctx) {
        g_idle_add(sigusr1_idle, g_notch_ctx);
    }
}

int32_t bgtk_init(void) {
    int argc = 0;
    char **argv = NULL;
    return gtk_init_check(&argc, &argv) ? 1 : 0;
}

void bgtk_main(void) {
    gtk_main();
}

void bgtk_quit(void) {
    gtk_main_quit();
}

void bgtk_apply_css(const uint8_t *css_ptr, size_t css_len) {
    char *css = dup_slice(css_ptr, css_len);
    if (!css) return;
    GtkCssProvider *prov = gtk_css_provider_new();
    gtk_css_provider_load_from_data(prov, css, -1, NULL);
    GdkScreen *screen = gdk_screen_get_default();
    if (screen) {
        gtk_style_context_add_provider_for_screen(
            screen,
            GTK_STYLE_PROVIDER(prov),
            GTK_STYLE_PROVIDER_PRIORITY_APPLICATION
        );
    }
    g_object_unref(prov);
    free(css);
}

uint64_t bgtk_create_window(
    const uint8_t *title_ptr,
    size_t title_len,
    int32_t width,
    int32_t height,
    int32_t decorated,
    int32_t dock,
    int32_t keep_above
) {
    GtkWidget *win = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    char *title = dup_slice(title_ptr, title_len);
    if (title) {
        gtk_window_set_title(GTK_WINDOW(win), title);
        free(title);
    }
    if (width > 0 || height > 0) {
        gtk_window_set_default_size(GTK_WINDOW(win), width > 0 ? width : -1, height > 0 ? height : -1);
    }
    gtk_window_set_decorated(GTK_WINDOW(win), decorated ? TRUE : FALSE);
    gtk_window_set_keep_above(GTK_WINDOW(win), keep_above ? TRUE : FALSE);
    if (dock) {
        gtk_window_set_type_hint(GTK_WINDOW(win), GDK_WINDOW_TYPE_HINT_DOCK);
        gtk_window_set_skip_taskbar_hint(GTK_WINDOW(win), TRUE);
        gtk_window_set_skip_pager_hint(GTK_WINDOW(win), TRUE);
        gtk_window_stick(GTK_WINDOW(win));
    } else {
        gtk_window_set_position(GTK_WINDOW(win), GTK_WIN_POS_CENTER);
    }
    GdkScreen *screen = gtk_widget_get_screen(win);
    if (screen) {
        GdkVisual *vis = gdk_screen_get_rgba_visual(screen);
        if (vis) gtk_widget_set_visual(win, vis);
    }
    gtk_widget_set_app_paintable(win, TRUE);
    g_signal_connect(win, "destroy", G_CALLBACK(gtk_main_quit), NULL);
    return (uint64_t)(uintptr_t)win;
}

void bgtk_bind_esc_quit(uint64_t win_h) {
    GtkWidget *win = (GtkWidget *)(uintptr_t)win_h;
    if (win) g_signal_connect(win, "key-press-event", G_CALLBACK(on_key_esc), NULL);
}

void bgtk_show_all(uint64_t widget_h) {
    GtkWidget *w = (GtkWidget *)(uintptr_t)widget_h;
    if (w) gtk_widget_show_all(w);
}

void bgtk_hide(uint64_t widget_h) {
    GtkWidget *w = (GtkWidget *)(uintptr_t)widget_h;
    if (w) gtk_widget_hide(w);
}

void bgtk_move_top_center(uint64_t win_h, int32_t width) {
    GtkWidget *win = (GtkWidget *)(uintptr_t)win_h;
    if (!win) return;
    GdkDisplay *disp = gdk_display_get_default();
    if (!disp) return;
    GdkMonitor *mon = gdk_display_get_primary_monitor(disp);
    if (!mon) mon = gdk_display_get_monitor(disp, 0);
    if (!mon) return;
    GdkRectangle geom;
    gdk_monitor_get_geometry(mon, &geom);
    gtk_window_move(GTK_WINDOW(win), geom.x + (geom.width - width) / 2, geom.y);
}

static void apply_name_and_class(GtkWidget *w, const uint8_t *name_ptr, size_t name_len, const uint8_t *cls_ptr, size_t cls_len) {
    if (name_ptr && name_len > 0) {
        char *nm = dup_slice(name_ptr, name_len);
        if (nm) { gtk_widget_set_name(w, nm); free(nm); }
    }
    if (cls_ptr && cls_len > 0) {
        char *cls = dup_slice(cls_ptr, cls_len);
        if (cls) {
            gtk_style_context_add_class(gtk_widget_get_style_context(w), cls);
            free(cls);
        }
    }
}

uint64_t bgtk_add_box(
    uint64_t parent_h,
    int32_t vertical,
    int32_t spacing,
    const uint8_t *name_ptr,
    size_t name_len,
    const uint8_t *cls_ptr,
    size_t cls_len
) {
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    GtkWidget *box = gtk_box_new(vertical ? GTK_ORIENTATION_VERTICAL : GTK_ORIENTATION_HORIZONTAL, spacing);
    apply_name_and_class(box, name_ptr, name_len, cls_ptr, cls_len);
    if (parent) {
        if (GTK_IS_BIN(parent)) {
            gtk_container_add(GTK_CONTAINER(parent), box);
        } else if (GTK_IS_BOX(parent)) {
            gtk_box_pack_start(GTK_BOX(parent), box, FALSE, FALSE, 0);
        }
    }
    return (uint64_t)(uintptr_t)box;
}

void bgtk_set_size(uint64_t widget_h, int32_t w, int32_t h) {
    GtkWidget *widget = (GtkWidget *)(uintptr_t)widget_h;
    if (widget) gtk_widget_set_size_request(widget, w, h);
}

void bgtk_set_margins(uint64_t widget_h, int32_t top, int32_t bottom, int32_t left, int32_t right) {
    GtkWidget *w = (GtkWidget *)(uintptr_t)widget_h;
    if (!w) return;
    gtk_widget_set_margin_top(w, top);
    gtk_widget_set_margin_bottom(w, bottom);
    gtk_widget_set_margin_start(w, left);
    gtk_widget_set_margin_end(w, right);
}

uint64_t bgtk_add_label(
    uint64_t parent_h,
    const uint8_t *text_ptr,
    size_t text_len,
    const uint8_t *cls_ptr,
    size_t cls_len,
    float xalign
) {
    char *text = dup_slice(text_ptr, text_len);
    GtkWidget *lbl = gtk_label_new(text ? text : "");
    if (text) free(text);
    gtk_label_set_xalign(GTK_LABEL(lbl), xalign);
    apply_name_and_class(lbl, NULL, 0, cls_ptr, cls_len);
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    if (parent && GTK_IS_BOX(parent)) {
        gtk_box_pack_start(GTK_BOX(parent), lbl, TRUE, TRUE, 0);
    }
    return (uint64_t)(uintptr_t)lbl;
}

void bgtk_set_label(uint64_t lbl_h, const uint8_t *text_ptr, size_t text_len) {
    GtkWidget *lbl = (GtkWidget *)(uintptr_t)lbl_h;
    if (!lbl || !GTK_IS_LABEL(lbl)) return;
    char *text = dup_slice(text_ptr, text_len);
    if (text) {
        gtk_label_set_text(GTK_LABEL(lbl), text);
        free(text);
    }
}

uint64_t bgtk_add_progress(uint64_t parent_h, double fraction) {
    GtkWidget *bar = gtk_progress_bar_new();
    gtk_progress_bar_set_fraction(GTK_PROGRESS_BAR(bar), fraction < 0.0 ? 0.0 : (fraction > 1.0 ? 1.0 : fraction));
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    if (parent && GTK_IS_BOX(parent)) {
        gtk_box_pack_start(GTK_BOX(parent), bar, TRUE, TRUE, 0);
    }
    return (uint64_t)(uintptr_t)bar;
}

uint64_t bgtk_add_button_exec(
    uint64_t parent_h,
    const uint8_t *label_ptr,
    size_t label_len,
    const uint8_t *cls_ptr,
    size_t cls_len,
    const uint8_t *cmd_ptr,
    size_t cmd_len
) {
    char *label = dup_slice(label_ptr, label_len);
    GtkWidget *btn = gtk_button_new_with_label(label ? label : "");
    if (label) free(label);
    apply_name_and_class(btn, NULL, 0, cls_ptr, cls_len);
    char *cmd = dup_slice(cmd_ptr, cmd_len);
    g_signal_connect_data(btn, "clicked", G_CALLBACK(on_exec_clicked), cmd, (GClosureNotify)free, 0);
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    if (parent && GTK_IS_BOX(parent)) {
        gtk_box_pack_start(GTK_BOX(parent), btn, TRUE, TRUE, 0);
    }
    return (uint64_t)(uintptr_t)btn;
}

uint64_t bgtk_add_button_quit(
    uint64_t parent_h,
    const uint8_t *label_ptr,
    size_t label_len,
    const uint8_t *cls_ptr,
    size_t cls_len
) {
    char *label = dup_slice(label_ptr, label_len);
    GtkWidget *btn = gtk_button_new_with_label(label ? label : "Close");
    if (label) free(label);
    apply_name_and_class(btn, NULL, 0, cls_ptr, cls_len);
    g_signal_connect(btn, "clicked", G_CALLBACK(on_quit_clicked), NULL);
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    if (parent && GTK_IS_BOX(parent)) {
        gtk_box_pack_start(GTK_BOX(parent), btn, FALSE, FALSE, 0);
    }
    return (uint64_t)(uintptr_t)btn;
}

void bgtk_setup_notch_toggle(uint64_t win_h, uint64_t pill_h, uint64_t body_h, uint64_t btn_h) {
    NotchToggleCtx *ctx = (NotchToggleCtx *)calloc(1, sizeof(NotchToggleCtx));
    if (!ctx) return;
    ctx->win = (GtkWidget *)(uintptr_t)win_h;
    ctx->pill = (GtkWidget *)(uintptr_t)pill_h;
    ctx->body = (GtkWidget *)(uintptr_t)body_h;
    ctx->expanded = FALSE;
    g_notch_ctx = ctx;
    GtkWidget *btn = (GtkWidget *)(uintptr_t)btn_h;
    if (btn) g_signal_connect(btn, "clicked", G_CALLBACK(on_toggle_click), ctx);
    signal(SIGUSR1, handle_sigusr1);
}

uint64_t bgtk_add_grid(uint64_t parent_h, int32_t spacing) {
    GtkWidget *grid = gtk_grid_new();
    gtk_grid_set_row_spacing(GTK_GRID(grid), spacing);
    gtk_grid_set_column_spacing(GTK_GRID(grid), spacing);
    gtk_grid_set_column_homogeneous(GTK_GRID(grid), TRUE);
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    if (parent && GTK_IS_BOX(parent)) {
        gtk_box_pack_start(GTK_BOX(parent), grid, TRUE, TRUE, 0);
    }
    return (uint64_t)(uintptr_t)grid;
}

void bgtk_attach_grid_btn(
    uint64_t grid_h,
    const uint8_t *label_ptr,
    size_t label_len,
    const uint8_t *cls_ptr,
    size_t cls_len,
    int32_t col,
    int32_t row,
    int32_t colspan,
    const uint8_t *cmd_ptr,
    size_t cmd_len
) {
    GtkWidget *grid = (GtkWidget *)(uintptr_t)grid_h;
    if (!grid) return;
    char *label = dup_slice(label_ptr, label_len);
    GtkWidget *btn = gtk_button_new_with_label(label ? label : "");
    if (label) free(label);
    apply_name_and_class(btn, NULL, 0, cls_ptr, cls_len);
    char *cmd = dup_slice(cmd_ptr, cmd_len);
    g_signal_connect_data(btn, "clicked", G_CALLBACK(on_exec_clicked), cmd, (GClosureNotify)free, 0);
    gtk_grid_attach(GTK_GRID(grid), btn, col, row, colspan > 0 ? colspan : 1, 1);
}

uint64_t bgtk_add_entry(uint64_t parent_h, const uint8_t *placeholder_ptr, size_t placeholder_len, const uint8_t *name_ptr, size_t name_len) {
    GtkWidget *entry = gtk_entry_new();
    char *ph = dup_slice(placeholder_ptr, placeholder_len);
    if (ph) { gtk_entry_set_placeholder_text(GTK_ENTRY(entry), ph); free(ph); }
    apply_name_and_class(entry, name_ptr, name_len, NULL, 0);
    GtkWidget *parent = (GtkWidget *)(uintptr_t)parent_h;
    if (parent && GTK_IS_BOX(parent)) {
        gtk_box_pack_start(GTK_BOX(parent), entry, FALSE, FALSE, 0);
    }
    return (uint64_t)(uintptr_t)entry;
}
