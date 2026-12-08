"""
Menu construction: File, Image, View, Options, and Help, assembled into
the menu bar. Items that need an open image to make sense (Open With,
Save As, Copy Filename, Go to Folder, Add to Bookmarks, all of Image's
contents) are collected into window._context_menu_items so the window
can hide them as a group when nothing is loaded.
"""

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from .folder_nav import SORT_MODES


def build_file_menu(window):
    """Builds the File menu item (with its submenu) and returns it."""
    file_menu = Gtk.Menu()
    file_item = Gtk.MenuItem(label="File")
    file_item.set_submenu(file_menu)

    def add_entry(label, handler, accel_label=None):
        text = label if not accel_label else f"{label}\t{accel_label}"
        item = Gtk.MenuItem(label=text)
        item.connect("activate", handler)
        file_menu.append(item)
        return item

    add_entry("Open...", window.on_open, "Ctrl+O")
    open_with_item = add_entry("Open With...", window.on_open_with, "Ctrl+W")

    sep_a = Gtk.SeparatorMenuItem()
    file_menu.append(sep_a)
    save_as_item = add_entry("Save As...", window.on_save_as, "Ctrl+S")

    sep_b = Gtk.SeparatorMenuItem()
    file_menu.append(sep_b)
    copy_filename_item = add_entry("Copy Filename", window.on_copy_filename, "Ctrl+C")
    goto_folder_item = add_entry("Go to Folder", window.on_goto_folder, "Ctrl+F")
    add_bookmark_item = add_entry("Add to Bookmarks", window.on_add_bookmark, "Ctrl+B")

    sep_c = Gtk.SeparatorMenuItem()
    file_menu.append(sep_c)
    add_entry("Quit", window.on_quit, "Ctrl+Q")

    # These - and the separators bordering them - only make sense once an
    # image is open, so the whole block hides together until then.
    window._context_menu_items.extend([
        open_with_item, save_as_item, copy_filename_item, goto_folder_item,
        add_bookmark_item, sep_a, sep_b, sep_c,
    ])

    return file_item


def build_image_menu(window):
    """
    Rotate/flip - non-destructive: they only change what's rendered and
    what Save As writes out, never the original file on disk.
    """
    image_menu = Gtk.Menu()
    image_item = Gtk.MenuItem(label="Image")
    image_item.set_submenu(image_menu)

    def add_entry(label, handler, accel_label=None):
        text = label if not accel_label else f"{label}\t{accel_label}"
        item = Gtk.MenuItem(label=text)
        item.connect("activate", lambda _widget: handler())
        image_menu.append(item)
        return item

    rotate_cw_item = add_entry(
        "Rotate Clockwise", window.canvas.rotate_clockwise, "Ctrl+R"
    )
    rotate_ccw_item = add_entry(
        "Rotate Counterclockwise", window.canvas.rotate_counterclockwise, "Ctrl+Shift+R"
    )

    sep = Gtk.SeparatorMenuItem()
    image_menu.append(sep)

    flip_h_item = add_entry(
        "Flip Horizontal", window.canvas.toggle_flip_horizontal, "Ctrl+H"
    )
    flip_v_item = add_entry(
        "Flip Vertical", window.canvas.toggle_flip_vertical, "Ctrl+Shift+H"
    )

    # Every item here needs an open image. Rather than leave an empty-
    # looking "Image" menu with nothing clickable inside it, the
    # top-level entry itself hides along with its contents.
    window._context_menu_items.extend([
        rotate_cw_item, rotate_ccw_item, flip_h_item, flip_v_item, sep, image_item,
    ])

    return image_item


def build_view_menu(window):
    """Builds the View menu item, including the Sort By submenu."""
    view_menu = Gtk.Menu()
    view_item = Gtk.MenuItem(label="View")
    view_item.set_submenu(view_menu)

    sort_item = Gtk.MenuItem(label="Sort By")
    sort_submenu = Gtk.Menu()
    sort_item.set_submenu(sort_submenu)

    group_members = []
    for mode_key, (_func, label) in SORT_MODES.items():
        radio = Gtk.RadioMenuItem.new_with_label(group_members, label)
        group_members = radio.get_group()
        if mode_key == window.sort_mode:
            radio.set_active(True)
        radio.connect("toggled", window.on_sort_mode_changed, mode_key)
        sort_submenu.append(radio)

    view_menu.append(sort_item)
    view_menu.append(Gtk.SeparatorMenuItem())

    reverse_item = Gtk.CheckMenuItem(label="Reverse Order")
    reverse_item.set_active(window.sort_reverse)
    reverse_item.connect("toggled", window.on_toggle_reverse)
    view_menu.append(reverse_item)

    view_menu.append(Gtk.SeparatorMenuItem())

    loop_item = Gtk.CheckMenuItem(label="Loop Navigation")
    loop_item.set_active(window.loop_navigation)
    loop_item.set_tooltip_text(
        "When off (default), navigation stops at the first or last "
        "image. When on, reaching the end wraps around to the other side."
    )
    loop_item.connect("toggled", window.on_toggle_loop_navigation)
    view_menu.append(loop_item)

    match_zoom_item = Gtk.CheckMenuItem(label="Keep Zoom Across Resolutions")
    match_zoom_item.set_active(window.match_zoom_across_sizes)
    match_zoom_item.set_tooltip_text(
        "When off (default), zoom is kept only when the next image has the "
        "same resolution. When on, an image of a different resolution is "
        "zoomed to show the same view, so two versions of the same picture "
        "line up exactly - handy for spotting upscales."
    )
    match_zoom_item.connect("toggled", window.on_toggle_match_zoom)
    view_menu.append(match_zoom_item)

    view_menu.append(Gtk.SeparatorMenuItem())

    bookmarks_item = Gtk.CheckMenuItem(label="Show Bookmarks")
    bookmarks_item.set_active(window.show_bookmarks)
    bookmarks_item.set_tooltip_text(
        "Show the bookmarks sidebar. Add the current image with "
        "Ctrl+B or File > Add to Bookmarks."
    )
    bookmarks_item.connect("toggled", window.on_toggle_show_bookmarks)
    view_menu.append(bookmarks_item)
    window._bookmarks_check_item = bookmarks_item  # needed by close-button sync

    bookmarks_left_item = Gtk.CheckMenuItem(label="Bookmarks on Left")
    bookmarks_left_item.set_active(window.bookmarks_side == "left")
    bookmarks_left_item.connect("toggled", window.on_toggle_bookmarks_side)
    view_menu.append(bookmarks_left_item)

    return view_item


def build_options_menu(window):
    """Standing preferences that aren't tied to any particular image."""
    options_menu = Gtk.Menu()
    options_item = Gtk.MenuItem(label="Options")
    options_item.set_submenu(options_menu)

    delete_permanently_item = Gtk.CheckMenuItem(label="Delete Permanently")
    delete_permanently_item.set_active(window.delete_permanently)
    delete_permanently_item.set_tooltip_text(
        "When off (default), pressing Delete moves the image to a "
        "'deleted_backup' subfolder instead of deleting it outright, "
        "and skips the confirmation prompt since it's easy to undo by "
        "hand. When on, deleting asks for confirmation first, since it "
        "can't be undone."
    )
    delete_permanently_item.connect("toggled", window.on_toggle_delete_permanently)
    options_menu.append(delete_permanently_item)

    options_menu.append(Gtk.SeparatorMenuItem())

    persist_item = Gtk.CheckMenuItem(label="Persist Settings")
    persist_item.set_active(window.persist_settings)
    persist_item.set_tooltip_text(
        "When on (default), all current toggle states (sort order, loop "
        "navigation, delete mode, etc.) are saved to disk and restored "
        "the next time BBN-ImageViewer is launched."
    )
    persist_item.connect("toggled", window.on_toggle_persist_settings)
    options_menu.append(persist_item)

    return options_item


def build_help_menu(window):
    """Builds the Help menu item, with a single About entry."""
    help_menu = Gtk.Menu()
    help_item = Gtk.MenuItem(label="Help")
    help_item.set_submenu(help_menu)

    about_item = Gtk.MenuItem(label="About")
    about_item.connect("activate", window.on_about)
    help_menu.append(about_item)

    return help_item


def build_menu_bar(window):
    """Assembles the full menu bar from each top-level menu."""
    window._context_menu_items = []  # filled in by build_file_menu / build_image_menu
    window._bookmarks_check_item = None  # filled in by build_view_menu

    menu_bar = Gtk.MenuBar()
    menu_bar.append(build_file_menu(window))
    menu_bar.append(build_image_menu(window))
    menu_bar.append(build_view_menu(window))
    menu_bar.append(build_options_menu(window))
    menu_bar.append(build_help_menu(window))

    # window.show_all() (called once at startup) recursively shows every
    # child widget, which would silently undo any set_visible(False) we've
    # already applied below. Marking these as "no show all" keeps them
    # exempt from that sweep, so our own visibility logic is what sticks.
    for item in window._context_menu_items:
        item.set_no_show_all(True)

    return menu_bar
