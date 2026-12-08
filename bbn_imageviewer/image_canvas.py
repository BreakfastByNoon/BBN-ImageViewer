"""
ImageCanvas: owns the scrollable image display - loading, scaling,
rendering, scroll-wheel zoom, and the non-destructive rotate/flip
transform (applied at render time and cached, never touching the
original pixbuf or the file on disk).
"""

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

from .constants import ROTATION_ENUM_BY_DEGREES
from .zoom import ZoomController
from .file_actions import FileActions
from .image_loader import load_pixbuf


class ImageCanvas:
    """
    Owns the scrollable image display: loading, scaling, rendering,
    scroll-wheel zoom, and click-drag / keyboard panning. Exposes a
    .widget for embedding.
    """

    def __init__(self, on_zoom_changed=None, on_file_dropped=None):
        self.original_pixbuf = None
        self.current_path = None
        self.zoom = ZoomController()
        self.on_zoom_changed = on_zoom_changed
        self._on_file_dropped = on_file_dropped

        # Non-destructive transform state: only affects what's rendered and
        # what Save As writes out - the original_pixbuf (and the file on
        # disk) is never modified directly.
        self.rotation_degrees = 0
        self.flip_horizontal = False
        self.flip_vertical = False
        self._transformed_cache = None
        self._transform_dirty = True

        # What the draw handler paints. Zoomed out (scale <= 1), this is a
        # pre-shrunk copy drawn 1:1 - never bigger than the original. Zoomed
        # in, it's the full-resolution image and cairo scales it on the fly,
        # computing only the pixels actually on screen. Either way, no
        # zoom level ever allocates an enlarged copy of the whole image.
        self._display_surface = None
        self._display_key = None     # (source pixbuf, scaled size) it was built for
        self._display_factor = (1.0, 1.0)  # extra (x, y) scale applied when drawing it
        self._display_w = 0
        self._display_h = 0
        # While the window is being resized, we stretch the existing surface
        # (cheap) and only rebuild it properly once resizing pauses.
        self._hq_timer = None

        # Click-drag panning state. No explicit "only when zoomed in" check
        # is needed anywhere below: when the image fits entirely within the
        # viewport, the scrollbar adjustments have zero scrollable range,
        # so any pan attempt - drag or keyboard - is naturally a no-op.
        self._dragging = False
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._drag_start_hadj = 0
        self._drag_start_vadj = 0

        self.image_widget = Gtk.DrawingArea()
        self.image_widget.connect("draw", self._on_draw)
        self.scrolled_window = Gtk.ScrolledWindow()
        self.scrolled_window.set_can_focus(True)  # allows click to return focus from bookmarks
        self.scrolled_window.add_with_viewport(self.image_widget)
        self.scrolled_window.add_events(
            Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.BUTTON1_MOTION_MASK
        )
        self.scrolled_window.connect("scroll-event", self._on_scroll)
        self.scrolled_window.connect("size-allocate", self._on_size_allocate)
        self.scrolled_window.connect("button-press-event", self._on_button_press)
        self.scrolled_window.connect("button-release-event", self._on_button_release)
        self.scrolled_window.connect("motion-notify-event", self._on_motion_notify)

        # Accept file drops from any file manager (Nemo, Nautilus, etc.)
        _dnd_targets = [Gtk.TargetEntry.new("text/uri-list", 0, 0)]
        self.scrolled_window.drag_dest_set(
            Gtk.DestDefaults.ALL, _dnd_targets, Gdk.DragAction.COPY
        )
        self.scrolled_window.connect("drag-data-received", self._on_drag_data_received)

        self.widget = self.scrolled_window

    # -- loading ---------------------------------------------------

    def load(self, path, preserve_zoom_if_same_size=False, pixbuf=None,
             match_view_across_sizes=False):
        """Show `path`. Pass `pixbuf` if it's already been decoded (e.g.
        by the preloader) to skip decoding it again.

        With preserve_zoom_if_same_size, a same-resolution image keeps the
        current zoom. Adding match_view_across_sizes extends that to images
        of other resolutions: the new image is zoomed so it appears at the
        same on-screen size as the old one, so two versions of the same
        picture line up exactly when flipping between them."""
        old_pixbuf = self.original_pixbuf
        # What's on screen now (rotation/flip included) - read before the
        # transform state is reset for the new image below.
        old_shown = self._ensure_transformed_pixbuf()
        new_pixbuf = pixbuf if pixbuf is not None else load_pixbuf(path)

        same_resolution = (
            preserve_zoom_if_same_size
            and old_pixbuf is not None
            and old_pixbuf.get_width() == new_pixbuf.get_width()
            and old_pixbuf.get_height() == new_pixbuf.get_height()
        )

        self.original_pixbuf = new_pixbuf
        self.current_path = path

        # Rotation/flip are per-image; a different file starts fresh.
        self.rotation_degrees = 0
        self.flip_horizontal = False
        self.flip_vertical = False
        self._transform_dirty = True

        if same_resolution:
            pass
        elif (preserve_zoom_if_same_size and match_view_across_sizes
                and old_shown is not None and not self.zoom.fit_mode):
            old_width_on_screen = old_shown.get_width() * self.zoom.manual_level
            self.zoom.set_level(old_width_on_screen / new_pixbuf.get_width())
        else:
            self.zoom.reset_to_fit()
        # else: leave zoom state exactly as it was (same fit_mode/manual_level)

        self._render()

    def clear(self):
        """Unload the current image entirely - used when there's nothing
        left to show, e.g. after deleting the last image in a folder."""
        self.original_pixbuf = None
        self.current_path = None
        self.rotation_degrees = 0
        self.flip_horizontal = False
        self.flip_vertical = False
        self._transformed_cache = None
        self._transform_dirty = True
        self._display_surface = None
        self._display_key = None
        self._cancel_hq_timer()
        self.zoom.reset_to_fit()
        self.image_widget.set_size_request(-1, -1)
        self.image_widget.queue_draw()

    # -- zoom control ------------------------------------------------

    def zoom_in(self):
        if self.original_pixbuf:
            self.zoom.zoom_in()
            self._render()

    def zoom_out(self):
        if self.original_pixbuf:
            self.zoom.zoom_out()
            self._render()

    def reset_zoom(self):
        if self.original_pixbuf:
            self.zoom.reset_to_fit()
            self._render()

    def current_zoom_percent(self):
        return round(self._effective_scale() * 100)

    def pan(self, dx, dy):
        """Nudge the scroll position by (dx, dy) pixels. GtkAdjustment
        clamps automatically, so this is a harmless no-op when the image
        already fits entirely within the viewport."""
        hadj = self.scrolled_window.get_hadjustment()
        vadj = self.scrolled_window.get_vadjustment()
        hadj.set_value(hadj.get_value() + dx)
        vadj.set_value(vadj.get_value() + dy)

    # -- rotate / flip -------------------------------------------------

    def rotate_clockwise(self):
        if self.original_pixbuf:
            self.rotation_degrees = (self.rotation_degrees + 90) % 360
            self._transform_dirty = True
            self._render()

    def rotate_counterclockwise(self):
        if self.original_pixbuf:
            self.rotation_degrees = (self.rotation_degrees - 90) % 360
            self._transform_dirty = True
            self._render()

    def toggle_flip_horizontal(self):
        if self.original_pixbuf:
            self.flip_horizontal = not self.flip_horizontal
            self._transform_dirty = True
            self._render()

    def toggle_flip_vertical(self):
        if self.original_pixbuf:
            self.flip_vertical = not self.flip_vertical
            self._transform_dirty = True
            self._render()

    def get_transformed_pixbuf(self):
        """Full-resolution pixbuf with the current rotation/flip baked in -
        what Save As should write to disk."""
        return self._ensure_transformed_pixbuf()

    # -- internals -----------------------------------------------------

    def _ensure_transformed_pixbuf(self):
        if not self.original_pixbuf:
            return None
        if self._transform_dirty or self._transformed_cache is None:
            pixbuf = self.original_pixbuf
            rotation_enum = ROTATION_ENUM_BY_DEGREES.get(
                self.rotation_degrees, GdkPixbuf.PixbufRotation.NONE
            )
            if rotation_enum != GdkPixbuf.PixbufRotation.NONE:
                pixbuf = pixbuf.rotate_simple(rotation_enum)
            if self.flip_horizontal:
                pixbuf = pixbuf.flip(True)
            if self.flip_vertical:
                pixbuf = pixbuf.flip(False)
            self._transformed_cache = pixbuf
            self._transform_dirty = False
        return self._transformed_cache

    def _on_scroll(self, _widget, event):
        if not self.original_pixbuf:
            return True
        direction = event.direction
        if direction == Gdk.ScrollDirection.UP:
            self.zoom_in()
        elif direction == Gdk.ScrollDirection.DOWN:
            self.zoom_out()
        elif direction == Gdk.ScrollDirection.SMOOTH:
            if event.delta_y < 0:
                self.zoom_in()
            elif event.delta_y > 0:
                self.zoom_out()
        return True  # consume - don't let it fall through to normal scrolling

    def _on_button_press(self, widget, event):
        # Left-click always grabs keyboard focus, even with no image loaded,
        # so clicking the canvas reliably pulls focus back from the bookmarks.
        if event.button != 1:
            return False
        widget.grab_focus()
        if not self.original_pixbuf:
            return False
        self._dragging = True
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root
        self._drag_start_hadj = self.scrolled_window.get_hadjustment().get_value()
        self._drag_start_vadj = self.scrolled_window.get_vadjustment().get_value()
        gdk_window = widget.get_window()
        if gdk_window:
            cursor = Gdk.Cursor.new_for_display(gdk_window.get_display(), Gdk.CursorType.FLEUR)
            gdk_window.set_cursor(cursor)
        return True

    def _on_drag_data_received(self, _widget, context, _x, _y, data, _info, time):
        """File dropped from a file manager onto the canvas."""
        uris = data.get_uris()
        handled = False
        if uris:
            path = FileActions.uri_to_path(uris[0])
            if path and self._on_file_dropped:
                self._on_file_dropped(path)
                handled = True
        Gtk.drag_finish(context, handled, False, time)

    def _on_button_release(self, widget, event):
        if event.button != 1:
            return False
        self._dragging = False
        gdk_window = widget.get_window()
        if gdk_window:
            gdk_window.set_cursor(None)  # back to the default cursor
        return True

    def _on_motion_notify(self, _widget, event):
        if not self._dragging:
            return False
        # Dragging right should move the visible content with the cursor,
        # i.e. shift the viewport left - hence subtracting the delta.
        dx = event.x_root - self._drag_start_x
        dy = event.y_root - self._drag_start_y
        self.scrolled_window.get_hadjustment().set_value(self._drag_start_hadj - dx)
        self.scrolled_window.get_vadjustment().set_value(self._drag_start_vadj - dy)
        return True

    def _on_size_allocate(self, _widget, _allocation):
        # Only auto-refit while the user hasn't manually zoomed.
        if self.original_pixbuf and self.zoom.fit_mode:
            self._render(quick=True)

    def _fit_scale(self):
        display_pixbuf = self._ensure_transformed_pixbuf()
        if not display_pixbuf:
            return 1.0
        alloc = self.scrolled_window.get_allocation()
        avail_w = max(alloc.width, 1)
        avail_h = max(alloc.height, 1)
        img_w = display_pixbuf.get_width()
        img_h = display_pixbuf.get_height()
        return min(avail_w / img_w, avail_h / img_h, 1.0)

    def _effective_scale(self):
        if self.zoom.fit_mode:
            return self._fit_scale()
        return self.zoom.manual_level

    def _render(self, quick=False):
        display_pixbuf = self._ensure_transformed_pixbuf()
        if not display_pixbuf:
            return

        hadj = self.scrolled_window.get_hadjustment()
        vadj = self.scrolled_window.get_vadjustment()

        # Capture what's currently centered in the viewport, as a fraction
        # of the image's *current* displayed size, before we touch
        # anything. Re-deriving the scroll position from this same
        # fraction after rescaling is what keeps that spot centered,
        # instead of the image always growing away from a fixed
        # top-left corner the way a naive resize would.
        page_w = hadj.get_page_size()
        page_h = vadj.get_page_size()
        old_total_w = hadj.get_upper()
        old_total_h = vadj.get_upper()
        # Only treat this as a meaningful fraction if there's actually
        # scrollable range (content wider/taller than the viewport).
        # Otherwise the content isn't scrolled at all - it's simply
        # centered/fully visible - so default to true center (0.5).
        frac_x = ((hadj.get_value() + page_w / 2) / old_total_w) if old_total_w > page_w else 0.5
        frac_y = ((vadj.get_value() + page_h / 2) / old_total_h) if old_total_h > page_h else 0.5

        scale = self._fit_scale() if self.zoom.fit_mode else self.zoom.manual_level
        img_w = display_pixbuf.get_width()
        img_h = display_pixbuf.get_height()
        new_w = max(1, int(img_w * scale))
        new_h = max(1, int(img_h * scale))
        self._update_display_surface(display_pixbuf, scale, new_w, new_h, quick)
        self._display_w = new_w
        self._display_h = new_h
        self.image_widget.set_size_request(new_w, new_h)
        self.image_widget.queue_draw()

        # Sync the adjustment bounds to the new size immediately, rather
        # than waiting on GTK's own (asynchronous) size-allocate cycle,
        # so the set_value() calls below clamp against the correct,
        # already-current range rather than a stale one.
        hadj.set_upper(new_w)
        vadj.set_upper(new_h)
        hadj.set_value(frac_x * new_w - page_w / 2)
        vadj.set_value(frac_y * new_h - page_h / 2)

        if self.on_zoom_changed:
            self.on_zoom_changed(round(scale * 100))

    def _update_display_surface(self, display_pixbuf, scale, new_w, new_h, quick=False):
        if quick and self._display_key and self._display_key[0] is display_pixbuf:
            # Resizing: stretch whatever surface we already have to the new
            # size and schedule a proper rebuild for when resizing pauses.
            fx = new_w / self._display_surface.get_width()
            fy = new_h / self._display_surface.get_height()
            # Only for modest changes, like the small steps of a drag. A big
            # enlargement (e.g. the window first appearing, when the existing
            # surface was built for a 1x1 allocation) would just be a smear
            # of solid colour, so rebuild properly right away instead.
            if (fx, fy) != (1.0, 1.0) and max(fx, fy) <= 1.25:
                self._display_factor = (fx, fy)
                self._cancel_hq_timer()
                self._hq_timer = GLib.timeout_add(150, self._on_hq_timer)
                return
        if scale < 1.0:
            key = (display_pixbuf, new_w, new_h)
            if key != self._display_key:
                scaled = display_pixbuf.scale_simple(
                    new_w, new_h, GdkPixbuf.InterpType.BILINEAR
                )
                self._display_surface = Gdk.cairo_surface_create_from_pixbuf(scaled, 1, None)
                self._display_key = key
            self._display_factor = (1.0, 1.0)
        else:
            key = (display_pixbuf, None, None)
            if key != self._display_key:
                self._display_surface = Gdk.cairo_surface_create_from_pixbuf(display_pixbuf, 1, None)
                self._display_key = key
            self._display_factor = (scale, scale)

    def _on_hq_timer(self):
        self._hq_timer = None
        if self.original_pixbuf:
            self._render()
        return False

    def _cancel_hq_timer(self):
        if self._hq_timer is not None:
            GLib.source_remove(self._hq_timer)
            self._hq_timer = None

    def _on_draw(self, widget, cr):
        if not self.original_pixbuf or self._display_surface is None:
            return False
        # The viewport stretches us to fill it when the image is smaller
        # than the window, so center the image within our allocation.
        off_x = max(0, (widget.get_allocated_width() - self._display_w) // 2)
        off_y = max(0, (widget.get_allocated_height() - self._display_h) // 2)
        cr.translate(off_x, off_y)
        cr.rectangle(0, 0, self._display_w, self._display_h)
        cr.clip()
        cr.scale(*self._display_factor)
        cr.set_source_surface(self._display_surface, 0, 0)
        pattern = cr.get_source()
        pattern.set_filter(cairo.FILTER_BILINEAR)
        pattern.set_extend(cairo.EXTEND_PAD)  # no faded edge at high zoom
        cr.paint()
        return False
