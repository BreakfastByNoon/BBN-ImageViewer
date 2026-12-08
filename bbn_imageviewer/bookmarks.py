"""
BookmarkPanel: the sidebar widget that lists bookmarked images as
thumbnails. Communicates back to the window via four callbacks:

    on_close()           - user clicked the × button
    on_select(path)      - user activated a bookmark (click or Enter)
    on_changed()         - the store was modified (bookmark removed)
    on_file_dropped(path) - a file was dragged from a file manager onto the panel
"""

import os

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, Pango

from .constants import (
    BOOKMARK_MIN_WIDTH,
    BOOKMARK_THUMBNAIL_WIDTH,
    BOOKMARK_THUMBNAIL_HEIGHT,
)
from .file_actions import FileActions


class BookmarkPanel:
    """
    A vertical panel containing a header bar (title + close button) and a
    scrollable ListBox of thumbnail + filename rows. The panel widget is
    intended to be packed as the second child of a Gtk.Paned.
    """

    def __init__(self, store, on_close, on_select, on_changed, on_file_dropped=None):
        self._store = store
        self._on_select = on_select
        self._on_changed = on_changed
        self._on_file_dropped = on_file_dropped
        # path -> (mtime, thumbnail pixbuf), so refresh() doesn't re-decode
        # every bookmarked image each time one is added or removed.
        self._thumb_cache = {}

        self._build_widget(on_close)

    # -- public interface --------------------------------------------------

    def refresh(self):
        """Rebuild the list from the current store contents, preserving
        the selection if the previously selected path is still present."""
        selected = self.get_selected_path()

        for child in self.list_box.get_children():
            child.destroy()

        paths = self._store.paths()
        for path in list(self._thumb_cache):
            if path not in paths:
                del self._thumb_cache[path]
        for path in paths:
            self.list_box.add(self._make_row(path))

        self.list_box.show_all()

        if selected:
            for row in self.list_box.get_children():
                if getattr(row, "_path", None) == selected:
                    self.list_box.select_row(row)
                    break

    def get_selected_path(self):
        """Return the path of the currently selected (highlighted) row,
        or None if nothing is selected."""
        row = self.list_box.get_selected_row()
        return getattr(row, "_path", None) if row else None

    def remove_selected(self):
        """Remove the highlighted bookmark from the store and refresh.
        Does not touch the file on disk."""
        path = self.get_selected_path()
        if path:
            self._remove_by_path(path)

    def _remove_by_path(self, path):
        self._store.remove(path)
        self.refresh()
        self._on_changed()

    # -- construction ------------------------------------------------------

    def _build_widget(self, on_close):
        self.widget = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.widget.set_size_request(BOOKMARK_MIN_WIDTH, -1)

        self.widget.pack_start(self._build_header(on_close), False, False, 0)
        self.widget.pack_start(
            Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0
        )

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self.list_box = Gtk.ListBox()
        self.list_box.set_can_focus(True)
        self.list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.list_box.set_activate_on_single_click(True)
        self.list_box.connect("row-activated", self._on_row_activated)

        scroll.add(self.list_box)
        self.widget.pack_start(scroll, True, True, 0)

        # Accept file drops from any file manager onto the whole panel.
        _dnd_targets = [Gtk.TargetEntry.new("text/uri-list", 0, 0)]
        self.widget.drag_dest_set(
            Gtk.DestDefaults.ALL, _dnd_targets, Gdk.DragAction.COPY
        )
        self.widget.connect("drag-data-received", self._on_drag_data_received)

    def _on_drag_data_received(self, _widget, context, _x, _y, data, _info, time):
        """File dropped from a file manager onto the bookmark panel."""
        uris = data.get_uris()
        handled = False
        if uris:
            path = FileActions.uri_to_path(uris[0])
            if path and self._on_file_dropped:
                self._on_file_dropped(path)
                handled = True
        Gtk.drag_finish(context, handled, False, time)

    def _build_header(self, on_close):
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        header.set_margin_start(8)
        header.set_margin_end(4)
        header.set_margin_top(4)
        header.set_margin_bottom(4)

        title = Gtk.Label()
        title.set_markup("<b>Bookmarks</b>")
        title.set_halign(Gtk.Align.START)
        title.set_hexpand(True)
        header.pack_start(title, True, True, 0)

        close_btn = Gtk.Button(label="✕")
        close_btn.set_relief(Gtk.ReliefStyle.NONE)
        close_btn.set_tooltip_text("Close bookmarks")
        close_btn.connect("clicked", lambda _: on_close())
        header.pack_end(close_btn, False, False, 0)

        return header

    def _make_row(self, path):
        row = Gtk.ListBoxRow()
        row._path = path  # stored for retrieval in callbacks

        # Content: thumbnail above truncated filename
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        content.set_margin_top(6)
        content.set_margin_bottom(6)
        content.set_margin_start(6)
        content.set_margin_end(6)

        image = Gtk.Image()
        pixbuf = self._thumbnail(path)
        if pixbuf:
            image.set_from_pixbuf(pixbuf)
        else:
            image.set_from_icon_name("image-missing", Gtk.IconSize.DIALOG)
        image.set_halign(Gtk.Align.CENTER)
        content.pack_start(image, False, False, 0)

        label = Gtk.Label(label=os.path.basename(path))
        label.set_ellipsize(Pango.EllipsizeMode.END)
        label.set_max_width_chars(18)
        label.set_halign(Gtk.Align.CENTER)
        label.set_justify(Gtk.Justification.CENTER)
        content.pack_start(label, False, False, 0)

        # Overlay: × button floats over the top-right corner of the thumbnail.
        # Clicking it removes the bookmark only — it never touches the file.
        overlay = Gtk.Overlay()
        overlay.add(content)

        remove_btn = Gtk.Button(label="✕")
        remove_btn.set_halign(Gtk.Align.END)
        remove_btn.set_valign(Gtk.Align.START)
        remove_btn.set_margin_top(2)
        remove_btn.set_margin_end(2)
        remove_btn.set_relief(Gtk.ReliefStyle.NONE)
        remove_btn.set_tooltip_text("Remove from bookmarks")
        remove_btn.connect("clicked", lambda _btn, p=path: self._remove_by_path(p))
        overlay.add_overlay(remove_btn)

        row.add(overlay)
        return row

    def _thumbnail(self, path):
        """Cached thumbnail for `path`, EXIF orientation applied; None if
        the file is missing or can't be decoded."""
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            return None
        cached = self._thumb_cache.get(path)
        if cached and cached[0] == mtime:
            return cached[1]
        # Orientation may swap width and height, so decode into a square
        # box first, rotate, then fit the result to the thumbnail size.
        box = max(BOOKMARK_THUMBNAIL_WIDTH, BOOKMARK_THUMBNAIL_HEIGHT)
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, box, box, True)
        except Exception:
            return None
        pixbuf = pixbuf.apply_embedded_orientation() or pixbuf
        w, h = pixbuf.get_width(), pixbuf.get_height()
        fit = min(BOOKMARK_THUMBNAIL_WIDTH / w, BOOKMARK_THUMBNAIL_HEIGHT / h, 1.0)
        if fit < 1.0:
            pixbuf = pixbuf.scale_simple(
                max(1, int(w * fit)), max(1, int(h * fit)), GdkPixbuf.InterpType.BILINEAR
            )
        self._thumb_cache[path] = (mtime, pixbuf)
        return pixbuf

    # -- signal handlers ---------------------------------------------------

    def _on_row_activated(self, _list_box, row):
        path = getattr(row, "_path", None)
        if path and os.path.isfile(path):
            self._on_select(path)
