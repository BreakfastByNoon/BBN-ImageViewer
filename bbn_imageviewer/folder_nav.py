"""
Folder navigation: sort-key functions for the View > Sort By menu, and
the function that scans a directory for sibling images to step through
with the Left/Right arrow keys.
"""

import os
import re

from .constants import SUPPORTED_EXTENSIONS


def natural_sort_key(path):
    """Sort 'img2.jpg' before 'img10.jpg' instead of the reverse."""
    name = os.path.basename(path)
    return [int(tok) if tok.isdigit() else tok.lower()
            for tok in re.split(r"(\d+)", name)]


def _sort_key_date_modified(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0


def _sort_key_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _sort_key_type(path):
    # Group by extension first, then alphabetically by name within a type.
    ext = os.path.splitext(path)[1].lower()
    return (ext, natural_sort_key(path))


# Maps a sort-mode key (used internally and as menu radio-button state)
# to both the function that sorts it and the label shown in the View menu.
# Note: there's no "Date Created" mode here - on Linux, st_ctime is the
# metadata-change time, not creation time, so exposing it as "Date Created"
# would just be inaccurate. True creation time isn't reliably available
# across filesystems via the standard library.
SORT_MODES = {
    "name": (natural_sort_key, "Name"),
    "date_modified": (_sort_key_date_modified, "Date Modified"),
    "size": (_sort_key_size, "Size"),
    "type": (_sort_key_type, "Type"),
}


def list_images_in_folder(folder, sort_mode="name", reverse=False):
    """Sorted list of full paths to every supported image in `folder`."""
    try:
        entries = os.listdir(folder)
    except OSError:
        return []
    matches = [
        os.path.join(folder, name) for name in entries
        if os.path.splitext(name)[1].lower() in SUPPORTED_EXTENSIONS
    ]
    key_func, _label = SORT_MODES.get(sort_mode, SORT_MODES["name"])
    matches.sort(key=key_func, reverse=reverse)
    return matches
