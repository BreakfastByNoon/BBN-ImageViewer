"""
ImageViewerWindow: the main application window. Wires together the
canvas, menu bar, toolbar, and status bar; owns folder navigation and
sort state; and holds every File/Image/View/Help menu action handler.
"""

import os

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from .constants import (
    APP_NAME, APP_VERSION, APP_AUTHOR, APP_COPYRIGHT, APP_COMMENTS,
    DEFAULT_WIDTH, DEFAULT_HEIGHT, PAN_STEP_PX,
    BOOKMARK_DEFAULT_WIDTH, BOOKMARK_MIN_WIDTH,
)
from .image_canvas import ImageCanvas
from .image_loader import ImagePreloader
from .file_actions import FileActions
from .folder_nav import list_images_in_folder
from .bookmark_store import BookmarkStore
from .bookmarks import BookmarkPanel
from .menu import build_menu_bar
from .toolbar import build_bottom_bar
from . import settings


class ImageViewerWindow(Gtk.Window):

    def __init__(self, initial_path=None):
        super().__init__(title=APP_NAME)
        self.set_default_size(DEFAULT_WIDTH, DEFAULT_HEIGHT)

        self.canvas = ImageCanvas(
            on_zoom_changed=self._update_status,
            on_file_dropped=self._on_canvas_drop,
        )
        self.folder_files = []
        self.folder_index = -1
        self.preloader = ImagePreloader()
        # Arrow-key presses only move folder_index; the actual load happens
        # in an idle callback, so holding an arrow key skips straight past
        # images instead of decoding every one of them in turn.
        self._pending_nav = None
        self._settings_save_timer = None

        # In-code defaults for every persisted toggle. These are
        # overwritten by settings.apply() below before the menu bar is
        # built, so the checkboxes always initialise from the right values.
        self.sort_mode = "name"
        self.sort_reverse = False
        self.loop_navigation = False
        self.match_zoom_across_sizes = False
        self.delete_permanently = False
        self.persist_settings = True
        self.show_bookmarks = False
        self.bookmarks_side = "right"
        self.bookmarks_width = BOOKMARK_DEFAULT_WIDTH

        # BookmarkStore must exist before settings.apply() since that call
        # may load a saved bookmark list directly into the store.
        self.bookmark_store = BookmarkStore()
        settings.apply(self, settings.load())

        self.bookmark_panel = BookmarkPanel(
            store=self.bookmark_store,
            on_close=self._on_close_bookmarks,
            on_select=self._load_path,
            on_changed=lambda: settings.save(self),
            on_file_dropped=self._on_bookmark_drop,
        )
        self.bookmark_panel.refresh()

        # _bookmarks_adjusting suppresses settings saves during programmatic
        # paned position changes (notify::position fires for those too).
        # _paned_position_initialized gates the position-change handler until
        # _set_paned_position has run at least once; before that, any position
        # events are GTK doing its own layout, not user drags.
        self._bookmarks_adjusting = False
        self._paned_position_initialized = False

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        vbox.pack_start(build_menu_bar(self), False, False, 0)

        self.center_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.center_paned.connect("notify::position", self._on_paned_position_changed)
        self._apply_bookmarks_side()          # packs both children in the right order
        vbox.pack_start(self.center_paned, True, True, 0)
        vbox.pack_start(build_bottom_bar(self), False, False, 0)

        self.status_bar = Gtk.Statusbar()
        self.status_context = self.status_bar.get_context_id("main")
        vbox.pack_start(self.status_bar, False, False, 0)

        self.add(vbox)

        self.connect("key-press-event", self._on_key_press)
        self.connect("set-focus", self._on_focus_widget_changed)
        self.connect("destroy", self._on_destroy)

        if initial_path and os.path.isfile(initial_path):
            self._load_path(initial_path)
        else:
            self._update_status(None)

        self._update_context_menu_items_visibility()

        # Defer paned position until the window is realised and we know
        # actual pixel widths. If bookmarks are off, nothing to position.
        if self.show_bookmarks:
            GLib.idle_add(self._set_paned_position)

    # -- private helpers -----------------------------------------------

    def _apply_bookmarks_side(self):
        """(Re-)pack the paned children in the correct order for the
        current side setting, then apply current show/hide state."""
        c1 = self.center_paned.get_child1()
        c2 = self.center_paned.get_child2()
        if c1:
            self.center_paned.remove(c1)
        if c2:
            self.center_paned.remove(c2)

        if self.bookmarks_side == "right":
            self.center_paned.pack1(self.canvas.widget, resize=True, shrink=True)
            self.center_paned.pack2(self.bookmark_panel.widget, resize=False, shrink=True)
        else:
            self.center_paned.pack1(self.bookmark_panel.widget, resize=False, shrink=True)
            self.center_paned.pack2(self.canvas.widget, resize=True, shrink=True)

        self.canvas.widget.show()
        if self.show_bookmarks:
            self.bookmark_panel.widget.set_no_show_all(False)
            self.bookmark_panel.widget.show_all()
        else:
            self.bookmark_panel.widget.hide()
            # Prevent window.show_all() from un-hiding the panel, the same
            # way we protect context menu items from that recursive sweep.
            self.bookmark_panel.widget.set_no_show_all(True)
        # Repacking resets the paned's default position, so our saved
        # position hasn't been applied yet until _set_paned_position runs.
        self._paned_position_initialized = False

    def _set_paned_position(self):
        """Set the divider so the bookmarks panel occupies bookmarks_width
        pixels. Returns False so it can be used directly with GLib.idle_add."""
        if not self.show_bookmarks:
            return False
        total = self.center_paned.get_allocated_width()
        if total <= 1:
            return False
        self._bookmarks_adjusting = True
        if self.bookmarks_side == "right":
            self.center_paned.set_position(max(1, total - self.bookmarks_width))
        else:
            self.center_paned.set_position(
                min(self.bookmarks_width, total - BOOKMARK_MIN_WIDTH)
            )
        self._bookmarks_adjusting = False
        self._paned_position_initialized = True
        return False

    def _on_paned_position_changed(self, paned, _param):
        """Track user-dragged paned position → update bookmarks_width and save.
        Suppressed during programmatic position changes, when the paned
        hasn't been fully allocated yet, and before _set_paned_position has
        run at least once (early GTK layout events are not user drags)."""
        if (self._bookmarks_adjusting
                or not self.show_bookmarks
                or not self._paned_position_initialized):
            return
        total = paned.get_allocated_width()
        if total <= BOOKMARK_MIN_WIDTH * 2:
            # Paned not yet sized properly — don't trust this position.
            return
        pos = paned.get_position()
        if self.bookmarks_side == "right":
            new_width = max(BOOKMARK_MIN_WIDTH, total - pos)
        else:
            new_width = max(BOOKMARK_MIN_WIDTH, pos)
        if new_width == self.bookmarks_width:
            return  # nothing changed — no need to write to disk
        self.bookmarks_width = new_width
        # This fires for every pixel of a drag, so write once it settles.
        if self._settings_save_timer is not None:
            GLib.source_remove(self._settings_save_timer)
        self._settings_save_timer = GLib.timeout_add(500, self._on_settings_save_timer)

    def _on_settings_save_timer(self):
        self._settings_save_timer = None
        settings.save(self)
        return False

    def _on_destroy(self, *_):
        if self._settings_save_timer is not None:  # flush a pending save
            GLib.source_remove(self._settings_save_timer)
            self._on_settings_save_timer()
        Gtk.main_quit()

    def _on_close_bookmarks(self):
        """Called by the × button inside the bookmark panel."""
        self.show_bookmarks = False
        self.bookmark_panel.widget.hide()
        self.bookmark_panel.widget.set_no_show_all(True)
        if self._bookmarks_check_item:
            self._bookmarks_check_item.handler_block_by_func(
                self.on_toggle_show_bookmarks
            )
            self._bookmarks_check_item.set_active(False)
            self._bookmarks_check_item.handler_unblock_by_func(
                self.on_toggle_show_bookmarks
            )
        settings.save(self)

    def _on_focus_widget_changed(self, _window, widget):
        """Clear the bookmark selection when focus moves to the main viewport
        or anywhere else outside the bookmark panel."""
        if not self.show_bookmarks or widget is None:
            return
        if not self._is_inside_bookmark_panel(widget):
            self.bookmark_panel.list_box.unselect_all()

    def _is_inside_bookmark_panel(self, widget):
        """True if widget is the bookmark panel itself or any descendant of it."""
        return (widget is self.bookmark_panel.widget
                or widget.is_ancestor(self.bookmark_panel.widget))

    def _load_path(self, path, preserve_zoom_if_same_size=False, rescan_folder=True):
        self._cancel_pending_nav()
        try:
            self.canvas.load(
                path,
                preserve_zoom_if_same_size=preserve_zoom_if_same_size,
                pixbuf=self.preloader.take(path),
                match_view_across_sizes=self.match_zoom_across_sizes,
            )
        except GLib.Error as e:
            self._show_error(f"Couldn't open this file:\n{e.message}")
            return
        self.set_title(f"{os.path.basename(path)} - {APP_NAME}")
        self._update_status(self.canvas.current_zoom_percent())
        self._update_context_menu_items_visibility()
        if rescan_folder:
            self._refresh_folder_listing(path)
        self._prefetch_neighbours()

    def _prefetch_neighbours(self):
        """Start decoding the images either side of the current one."""
        files, i = self.folder_files, self.folder_index
        if not files or i < 0:
            self.preloader.clear()
            return
        if self.loop_navigation:
            neighbours = [files[(i + 1) % len(files)], files[(i - 1) % len(files)]]
        else:
            neighbours = [files[i + 1] if i + 1 < len(files) else None,
                          files[i - 1] if i > 0 else None]
        self.preloader.prefetch([p for p in neighbours if p != files[i]])

    def _update_context_menu_items_visibility(self):
        """Hide (not just grey out) menu items that need an open image,
        per the user's preference, when there's nothing currently loaded."""
        has_image = self.canvas.current_path is not None
        for item in self._context_menu_items:
            item.set_visible(has_image)

    def _refresh_folder_listing(self, path):
        folder = os.path.dirname(os.path.abspath(path))
        self.folder_files = list_images_in_folder(
            folder, sort_mode=self.sort_mode, reverse=self.sort_reverse
        )
        target = os.path.abspath(path)
        try:
            self.folder_index = self.folder_files.index(target)
        except ValueError:
            self.folder_index = -1

    # -- View and Options menu toggle handlers ----------------------------

    def on_sort_mode_changed(self, radio_item, mode_key):
        if not radio_item.get_active():
            return  # the radio group fires "toggled" for the deselected item too
        self.sort_mode = mode_key
        self._resort_current_folder()
        settings.save(self)

    def on_toggle_reverse(self, check_item):
        self.sort_reverse = check_item.get_active()
        self._resort_current_folder()
        settings.save(self)

    def on_toggle_loop_navigation(self, check_item):
        self.loop_navigation = check_item.get_active()
        self._prefetch_neighbours()
        settings.save(self)

    def on_toggle_match_zoom(self, check_item):
        self.match_zoom_across_sizes = check_item.get_active()
        settings.save(self)

    def on_toggle_delete_permanently(self, check_item):
        self.delete_permanently = check_item.get_active()
        settings.save(self)

    def on_toggle_persist_settings(self, check_item):
        self.persist_settings = check_item.get_active()
        settings.save(self)  # always write, even when turning it off

    def on_toggle_show_bookmarks(self, check_item):
        self.show_bookmarks = check_item.get_active()
        if self.show_bookmarks:
            self.bookmark_panel.widget.set_no_show_all(False)
            self.bookmark_panel.widget.show_all()
            GLib.idle_add(self._set_paned_position)
        else:
            self.bookmark_panel.widget.hide()
            self.bookmark_panel.widget.set_no_show_all(True)
        settings.save(self)

    def on_toggle_bookmarks_side(self, check_item):
        self.bookmarks_side = "left" if check_item.get_active() else "right"
        self._apply_bookmarks_side()
        if self.show_bookmarks:
            GLib.idle_add(self._set_paned_position)
        settings.save(self)

    def _resort_current_folder(self):
        if self.canvas.current_path:
            self._refresh_folder_listing(self.canvas.current_path)
            self._prefetch_neighbours()

    # -- folder navigation ---------------------------------------------

    def show_next_image(self):
        self._step_folder(1)

    def show_previous_image(self):
        self._step_folder(-1)

    def _step_folder(self, step):
        if not self.folder_files or self.folder_index < 0:
            return
        new_index = self.folder_index + step
        if self.loop_navigation:
            new_index = new_index % len(self.folder_files)
        else:
            new_index = max(0, min(new_index, len(self.folder_files) - 1))
        if new_index == self.folder_index:
            return  # already at the end, nothing to do
        self.folder_index = new_index
        if self._pending_nav is None:
            # Idle priority runs after any queued key-repeat events, so a
            # held arrow key just keeps moving folder_index until we load.
            self._pending_nav = GLib.idle_add(self._load_pending_nav)

    def _load_pending_nav(self):
        self._pending_nav = None
        next_path = self.folder_files[self.folder_index]
        # rescan_folder=False: we already have the listing, no need to
        # re-scan disk on every arrow press.
        self._load_path(next_path, preserve_zoom_if_same_size=True, rescan_folder=False)
        return False

    def _cancel_pending_nav(self):
        if self._pending_nav is not None:
            GLib.source_remove(self._pending_nav)
            self._pending_nav = None

    def _update_status(self, zoom_percent):
        self.status_bar.pop(self.status_context)
        if not self.canvas.original_pixbuf:
            self.status_bar.push(self.status_context, "No image loaded")
            return
        w = self.canvas.original_pixbuf.get_width()
        h = self.canvas.original_pixbuf.get_height()
        name = os.path.basename(self.canvas.current_path)
        zp = zoom_percent if zoom_percent is not None else self.canvas.current_zoom_percent()
        try:
            size = "   " + GLib.format_size(os.path.getsize(self.canvas.current_path))
        except OSError:
            size = ""  # file moved/deleted since it was opened
        self.status_bar.push(self.status_context, f"{name}   {w}x{h}px{size}   {zp}%")

    def _show_error(self, message):
        dialog = Gtk.MessageDialog(
            transient_for=self, flags=0, message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK, text=message,
        )
        dialog.run()
        dialog.destroy()

    def _require_open_file(self):
        if not self.canvas.current_path:
            self._show_error("No image is currently open.")
            return False
        return True

    # -- key bindings: Ctrl+ / Ctrl- / Ctrl+0 / Ctrl+O / Ctrl+S / Ctrl+C / Ctrl+Q
    # -- Ctrl+R / Ctrl+Shift+R / Ctrl+H / Ctrl+Shift+H for rotate/flip
    # -- Left/Right (no Ctrl) for folder navigation
    # -- Ctrl+Arrow keys to pan when zoomed in

    def _on_key_press(self, _widget, event):
        keyval = event.keyval
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)

        if not ctrl:
            if keyval == Gdk.KEY_Left:
                self.show_previous_image()
                return True
            elif keyval == Gdk.KEY_Right:
                self.show_next_image()
                return True
            elif keyval in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete):
                # Route Delete to the bookmark panel when any widget inside it
                # has keyboard focus. Using get_focus()/is_ancestor() is more
                # reliable than list_box.has_focus(), which doesn't cover child
                # widgets like the per-row × buttons.
                focused = self.get_focus()
                if (self.show_bookmarks
                        and focused is not None
                        and self._is_inside_bookmark_panel(focused)):
                    self.bookmark_panel.remove_selected()
                else:
                    self.on_delete_key()
                return True
            return False

        if keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
            self.canvas.zoom_in()
        elif keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
            self.canvas.zoom_out()
        elif keyval in (Gdk.KEY_0, Gdk.KEY_KP_0):
            self.canvas.reset_zoom()
        elif keyval == Gdk.KEY_o:
            self.on_open(None)
        elif keyval == Gdk.KEY_w:
            self.on_open_with(None)
        elif keyval == Gdk.KEY_s:
            self.on_save_as(None)
        elif keyval == Gdk.KEY_c:
            self.on_copy_filename(None)
        elif keyval == Gdk.KEY_f:
            self.on_goto_folder(None)
        elif keyval == Gdk.KEY_q:
            self.on_quit(None)
        # GDK delivers Shift+letter as a distinct keyval (e.g. KEY_R vs
        # KEY_r), so both rotation directions are handled here directly.
        elif keyval == Gdk.KEY_r:
            self.canvas.rotate_clockwise()
        elif keyval == Gdk.KEY_R:
            self.canvas.rotate_counterclockwise()
        elif keyval == Gdk.KEY_h:
            self.canvas.toggle_flip_horizontal()
        elif keyval == Gdk.KEY_H:
            self.canvas.toggle_flip_vertical()
        elif keyval == Gdk.KEY_b:
            self.on_add_bookmark(None)
        # Ctrl+Arrow pans. No need to check whether we're actually zoomed
        # in - canvas.pan() is a harmless no-op when there's nothing to
        # scroll (see ImageCanvas for why).
        elif keyval == Gdk.KEY_Left:
            self.canvas.pan(-PAN_STEP_PX, 0)
        elif keyval == Gdk.KEY_Right:
            self.canvas.pan(PAN_STEP_PX, 0)
        elif keyval == Gdk.KEY_Up:
            self.canvas.pan(0, -PAN_STEP_PX)
        elif keyval == Gdk.KEY_Down:
            self.canvas.pan(0, PAN_STEP_PX)
        else:
            return False
        return True

    # -- File menu handlers ----------------------------------------------

    def on_open(self, _widget):
        path = FileActions.choose_open_file(self)
        if path:
            self._load_path(path)

    def on_open_with(self, _widget):
        if self._require_open_file():
            FileActions.open_with_dialog(self, self.canvas.current_path)

    def on_save_as(self, _widget):
        if not self._require_open_file():
            return
        path = FileActions.choose_save_file(self, self.canvas.current_path)
        if path:
            try:
                # Bakes in whatever rotation/flip is currently applied -
                # the in-memory original and the file on disk stay untouched
                # unless the user explicitly saves here.
                FileActions.save_pixbuf(self.canvas.get_transformed_pixbuf(), path)
            except GLib.Error as e:
                self._show_error(f"Couldn't save file:\n{e.message}")

    def on_copy_filename(self, _widget):
        if self._require_open_file():
            FileActions.copy_filename_to_clipboard(self.canvas.current_path)

    def on_goto_folder(self, _widget):
        if self._require_open_file():
            FileActions.reveal_in_file_manager(self.canvas.current_path)

    def on_add_bookmark(self, _widget):
        if not self.canvas.current_path:
            return
        if self.bookmark_store.add(self.canvas.current_path):
            self.bookmark_panel.refresh()
            settings.save(self)

    def on_quit(self, _widget):
        self.destroy()  # goes through _on_destroy, so pending saves are flushed

    # -- drag-and-drop handlers ----------------------------------------

    def _on_canvas_drop(self, path):
        """File dragged from a file manager onto the main viewport."""
        if os.path.isfile(path):
            self._load_path(path)

    def _on_bookmark_drop(self, path):
        """File dragged from a file manager onto the bookmarks panel.
        Adds it to the bookmarks, selects it in the list, and loads it."""
        if not os.path.isfile(path):
            return
        added = self.bookmark_store.add(path)
        self.bookmark_panel.refresh()
        if added:
            settings.save(self)
        # Select the dropped item in the list and load it in the viewport
        for row in self.bookmark_panel.list_box.get_children():
            if getattr(row, "_path", None) == path:
                self.bookmark_panel.list_box.select_row(row)
                break
        self._load_path(path)

    # -- Delete key handler --------------------------------------------

    def on_delete_key(self):
        if not self._require_open_file():
            return

        if not self.delete_permanently:
            # Recoverable by hand from deleted_backup - no need to ask.
            self._delete_current_image()
            return

        name = os.path.basename(self.canvas.current_path)
        message = f'Permanently delete "{name}"? This cannot be undone.'

        dialog = Gtk.MessageDialog(
            transient_for=self, flags=0, message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.YES_NO, text=message,
        )
        dialog.set_default_response(Gtk.ResponseType.NO)
        response = dialog.run()
        dialog.destroy()

        if response == Gtk.ResponseType.YES:
            self._delete_current_image()

    def _delete_current_image(self):
        """The actual deletion logic, split out from on_delete_key() so the
        confirmation dialog isn't required to exercise or test this part."""
        path = self.canvas.current_path
        try:
            FileActions.delete_file(path, permanent=self.delete_permanently)
        except OSError as e:
            self._show_error(f"Couldn't delete this file:\n{e}")
            return

        folder = os.path.dirname(os.path.abspath(path))
        remaining = list_images_in_folder(
            folder, sort_mode=self.sort_mode, reverse=self.sort_reverse
        )

        if remaining:
            # Show whatever now sits at roughly the same position the
            # deleted image occupied.
            old_index = self.folder_index if self.folder_index >= 0 else 0
            new_index = min(old_index, len(remaining) - 1)
            self.folder_files = remaining
            self.folder_index = new_index
            self._load_path(remaining[new_index], rescan_folder=False)
        else:
            self.folder_files = []
            self.folder_index = -1
            self.preloader.clear()
            self.canvas.clear()
            self.set_title(APP_NAME)
            self._update_status(None)
            self._update_context_menu_items_visibility()

    # -- Help menu handler -------------------------------------------------

    def on_about(self, _widget):
        dialog = Gtk.AboutDialog(transient_for=self, modal=True)
        dialog.set_program_name(APP_NAME)
        dialog.set_version(APP_VERSION)
        dialog.set_copyright(APP_COPYRIGHT)
        dialog.set_comments(APP_COMMENTS)
        dialog.set_authors([APP_AUTHOR])
        dialog.run()
        dialog.destroy()
