"""
Settings persistence: reads and writes a small JSON file at
~/.config/bbn-imageviewer/settings.json.

The 'persist_settings' flag itself is always written and always read,
regardless of its value - otherwise we'd have no way to know on the
next launch whether the user had opted into persistence. Every other
setting is only written/read when persist_settings is True.

Designed to fail silently on any I/O or parse error, so a corrupted
or missing settings file never prevents the app from starting.
"""

import json
import os

SETTINGS_DIR = os.path.join(os.path.expanduser("~"), ".config", "bbn-imageviewer")
SETTINGS_FILE = os.path.join(SETTINGS_DIR, "settings.json")


def load():
    """
    Returns a dict of saved settings. Always includes 'persist_settings'
    (defaults False if not found). All other keys are only included when
    persist_settings was True at the time of the last save.
    """
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {}
        return data
    except (OSError, json.JSONDecodeError, ValueError):
        return {}


def save(window):
    """
    Writes the current state of all tracked toggles to disk. Always
    writes persist_settings itself. Writes everything else only when
    persist_settings is True.
    """
    data = {"persist_settings": window.persist_settings}

    if window.persist_settings:
        data["sort_mode"] = window.sort_mode
        data["sort_reverse"] = window.sort_reverse
        data["loop_navigation"] = window.loop_navigation
        data["match_zoom_across_sizes"] = window.match_zoom_across_sizes
        data["delete_permanently"] = window.delete_permanently
        data["show_bookmarks"] = window.show_bookmarks
        data["bookmarks_side"] = window.bookmarks_side
        data["bookmarks_width"] = window.bookmarks_width
        data["bookmarks"] = window.bookmark_store.dump()

    try:
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass  # never crash the app over a settings write failure


def apply(window, data):
    """
    Pushes loaded settings onto a window instance. Called once at
    startup, before the menu bar is built, so the menu checkboxes
    initialise from the right values rather than the code defaults.
    Bookmark data goes into window.bookmark_store, which must already
    exist before this is called.
    """
    if "persist_settings" in data:
        window.persist_settings = bool(data["persist_settings"])

    if not window.persist_settings:
        return  # everything else stays at its in-code default

    if "sort_mode" in data:
        window.sort_mode = data["sort_mode"]
    if "sort_reverse" in data:
        window.sort_reverse = bool(data["sort_reverse"])
    if "loop_navigation" in data:
        window.loop_navigation = bool(data["loop_navigation"])
    if "match_zoom_across_sizes" in data:
        window.match_zoom_across_sizes = bool(data["match_zoom_across_sizes"])
    if "delete_permanently" in data:
        window.delete_permanently = bool(data["delete_permanently"])
    if "show_bookmarks" in data:
        window.show_bookmarks = bool(data["show_bookmarks"])
    if "bookmarks_side" in data and data["bookmarks_side"] in ("left", "right"):
        window.bookmarks_side = data["bookmarks_side"]
    if "bookmarks_width" in data:
        window.bookmarks_width = max(120, int(data["bookmarks_width"]))
    if "bookmarks" in data and isinstance(data["bookmarks"], list):
        window.bookmark_store.load(data["bookmarks"])
