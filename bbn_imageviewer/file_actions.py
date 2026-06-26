"""
FileActions: file-system-facing operations - open/save dialogs, the
Open With app chooser, clipboard, saving, and revealing a file in
whatever file manager the desktop has installed.
"""

import os
import shutil
import subprocess

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio

from .constants import FILE_FILTER_PATTERNS, SAVE_TYPE_BY_EXTENSION


class FileActions:

    @staticmethod
    def build_file_filter():
        f = Gtk.FileFilter()
        f.set_name("Images")
        for pattern in FILE_FILTER_PATTERNS:
            f.add_pattern(pattern)
        return f

    @staticmethod
    def choose_open_file(parent_window):
        dialog = Gtk.FileChooserDialog(
            title="Open Image", parent=parent_window,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
            Gtk.STOCK_OPEN, Gtk.ResponseType.OK,
        )
        dialog.add_filter(FileActions.build_file_filter())
        response = dialog.run()
        path = dialog.get_filename() if response == Gtk.ResponseType.OK else None
        dialog.destroy()
        return path

    @staticmethod
    def choose_save_file(parent_window, current_path):
        dialog = Gtk.FileChooserDialog(
            title="Save Image As", parent=parent_window,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons(
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
            Gtk.STOCK_SAVE, Gtk.ResponseType.OK,
        )
        dialog.set_do_overwrite_confirmation(True)
        if current_path:
            dialog.set_current_folder(os.path.dirname(current_path))
            dialog.set_current_name(os.path.basename(current_path))
        response = dialog.run()
        path = dialog.get_filename() if response == Gtk.ResponseType.OK else None
        dialog.destroy()
        return path

    @staticmethod
    def open_with_dialog(parent_window, file_path):
        gfile = Gio.File.new_for_path(file_path)
        dialog = Gtk.AppChooserDialog.new(parent_window, Gtk.DialogFlags.MODAL, gfile)
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            app_info = dialog.get_app_info()
            if app_info:
                app_info.launch([gfile], None)
        dialog.destroy()

    @staticmethod
    def copy_filename_to_clipboard(file_path):
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text(os.path.basename(file_path), -1)
        clipboard.store()

    @staticmethod
    def reveal_in_file_manager(file_path):
        """
        Open the file's parent folder, highlighting the file itself when
        the installed file manager supports it. Tries file managers from
        a few mainstream desktop environments in turn, since which one is
        actually installed varies by distro/desktop; falls back to just
        opening the parent folder (without a selection) via xdg-open,
        which works as long as the desktop has a default file manager set.
        """
        folder = os.path.dirname(file_path)

        select_aware_commands = [
            ["nautilus", file_path],             # GNOME
            ["nemo", file_path],                 # Cinnamon
            ["dolphin", "--select", file_path],  # KDE Plasma
        ]
        for command in select_aware_commands:
            try:
                subprocess.Popen(command)
                return
            except FileNotFoundError:
                continue

        # These don't support selecting a specific file, but at least
        # land the user in the right folder.
        folder_only_commands = [
            ["thunar", folder],   # XFCE
            ["pcmanfm", folder],  # LXDE / LXQt
        ]
        for command in folder_only_commands:
            try:
                subprocess.Popen(command)
                return
            except FileNotFoundError:
                continue

        # Last resort: whatever the desktop has registered as its
        # default handler for directories.
        try:
            subprocess.Popen(["xdg-open", folder])
        except Exception:
            pass

    @staticmethod
    def save_pixbuf(pixbuf, path):
        ext = os.path.splitext(path)[1].lower()
        save_type = SAVE_TYPE_BY_EXTENSION.get(ext, "png")
        pixbuf.savev(path, save_type, [], [])

    @staticmethod
    def uri_to_path(uri):
        """Convert a file:// URI (as delivered by a file manager drag) to a
        local filesystem path. Returns None for non-file URIs."""
        from urllib.parse import urlparse, unquote
        try:
            parsed = urlparse(uri)
            if parsed.scheme == "file":
                return unquote(parsed.path)
        except Exception:
            pass
        return None

    @staticmethod
    def delete_file(path, permanent=False):
        """
        Removes `path` from its folder. By default (permanent=False) the
        file is moved into a 'deleted_backup' subfolder alongside it,
        rather than truly deleted, so it's easy to recover by hand. If a
        file with the same name is already in there (e.g. a previously
        "deleted" file), a " (1)", " (2)", etc. suffix is added rather
        than silently overwriting it.

        Returns the new path if moved, or None if permanently deleted.
        """
        if permanent:
            os.remove(path)
            return None

        folder = os.path.dirname(path)
        backup_dir = os.path.join(folder, "deleted_backup")
        os.makedirs(backup_dir, exist_ok=True)

        name = os.path.basename(path)
        target = os.path.join(backup_dir, name)

        if os.path.exists(target):
            stem, ext = os.path.splitext(name)
            counter = 1
            while os.path.exists(target):
                target = os.path.join(backup_dir, f"{stem} ({counter}){ext}")
                counter += 1

        shutil.move(path, target)
        return target
