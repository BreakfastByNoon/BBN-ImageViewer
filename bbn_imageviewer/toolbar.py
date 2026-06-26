"""
The bottom toolbar strip: zoom controls (zoom-out / fit-to-window /
zoom-in) on the left, just like eog and xviewer place them, and
previous/next image navigation on the right. Every button tries a
couple of standard icon names before falling back to a plain text
symbol, so things still look reasonable on a system with no icon
theme installed at all.
"""

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


def _find_icon_widget(candidate_names, size=Gtk.IconSize.SMALL_TOOLBAR):
    """
    Try each freedesktop icon name in order; return the first one the
    current icon theme actually has. Returns None if none are found, so
    the caller can fall back to a plain text symbol that's guaranteed to
    render regardless of icon theme.
    """
    theme = Gtk.IconTheme.get_default()
    if theme:
        for name in candidate_names:
            if theme.has_icon(name):
                return Gtk.Image.new_from_icon_name(name, size)
    return None


def _add_icon_button(toolbar, candidate_names, fallback_symbol, tooltip, handler):
    btn = Gtk.ToolButton()
    icon_widget = _find_icon_widget(candidate_names)
    btn.set_icon_widget(icon_widget if icon_widget else Gtk.Label(label=fallback_symbol))
    btn.set_tooltip_text(tooltip)
    btn.connect("clicked", lambda *_: handler())
    toolbar.insert(btn, -1)
    return btn


def build_zoom_toolbar(window):
    """Zoom-out / fit-to-window / zoom-in buttons."""
    toolbar = Gtk.Toolbar()
    toolbar.set_style(Gtk.ToolbarStyle.ICONS)
    toolbar.set_icon_size(Gtk.IconSize.SMALL_TOOLBAR)

    _add_icon_button(
        toolbar, ["zoom-out-symbolic", "zoom-out"], "-",
        "Zoom Out (Ctrl + -)", window.canvas.zoom_out,
    )
    _add_icon_button(
        toolbar, ["zoom-fit-best-symbolic", "zoom-fit-best", "view-restore-symbolic"], "Fit",
        "Fit to Window (Ctrl + 0)", window.canvas.reset_zoom,
    )
    _add_icon_button(
        toolbar, ["zoom-in-symbolic", "zoom-in"], "+",
        "Zoom In (Ctrl + +)", window.canvas.zoom_in,
    )

    return toolbar


def build_nav_toolbar(window):
    """Previous/next buttons - the same action as the Left/Right keys."""
    toolbar = Gtk.Toolbar()
    toolbar.set_style(Gtk.ToolbarStyle.ICONS)
    toolbar.set_icon_size(Gtk.IconSize.SMALL_TOOLBAR)

    _add_icon_button(
        toolbar, ["go-previous-symbolic", "go-previous"], "<",
        "Previous Image (Left)", window.show_previous_image,
    )
    _add_icon_button(
        toolbar, ["go-next-symbolic", "go-next"], ">",
        "Next Image (Right)", window.show_next_image,
    )

    return toolbar


def build_bottom_bar(window):
    """Combines both toolbars into one row: zoom controls on the left,
    previous/next navigation on the right."""
    bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    bar.pack_start(build_zoom_toolbar(window), False, False, 0)
    bar.pack_end(build_nav_toolbar(window), False, False, 0)
    return bar
