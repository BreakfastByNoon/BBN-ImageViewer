"""
Shared constants for BBN-ImageViewer: file filters, zoom limits, the
rotation-degrees-to-GdkPixbuf-enum mapping, and About-dialog metadata.
"""

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

APP_NAME = "BBN-ImageViewer"
APP_VERSION = "1.0"
APP_AUTHOR = "Ben Brennan"
APP_COPYRIGHT = "Copyright \u00a9 2026 Ben Brennan"
APP_COMMENTS = "A simple, fast image viewer for Linux."

# Patterns for the Open dialog's file filter. GdkPixbuf will actually
# load anything its installed loaders support; this list just controls
# what shows up by default in the file chooser.
FILE_FILTER_PATTERNS = [
    "*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp", "*.gif",
    "*.tif", "*.tiff", "*.ico", "*.svg", "*.pnm", "*.xpm",
]

# Derived from the patterns above - used when scanning a folder for
# next/previous images to cycle through.
SUPPORTED_EXTENSIONS = {pattern[1:].lower() for pattern in FILE_FILTER_PATTERNS}

# Extension -> GdkPixbuf save type, used by Save As.
SAVE_TYPE_BY_EXTENSION = {
    ".jpg": "jpeg", ".jpeg": "jpeg",
    ".png": "png",
    ".bmp": "bmp",
    ".tif": "tiff", ".tiff": "tiff",
    ".ico": "ico",
    ".webp": "webp",  # only works if the system's gdk-pixbuf has a webp saver
}

ZOOM_STEP = 1.15      # multiplier per wheel-tick / Ctrl+/Ctrl-
ZOOM_MIN = 0.05
ZOOM_MAX = 20.0

PAN_STEP_PX = 60      # pixels nudged per Ctrl+Arrow keypress

# Cumulative clockwise rotation (degrees) -> GdkPixbuf rotation enum.
ROTATION_ENUM_BY_DEGREES = {
    0: GdkPixbuf.PixbufRotation.NONE,
    90: GdkPixbuf.PixbufRotation.CLOCKWISE,
    180: GdkPixbuf.PixbufRotation.UPSIDEDOWN,
    270: GdkPixbuf.PixbufRotation.COUNTERCLOCKWISE,
}

DEFAULT_WIDTH = 1000
DEFAULT_HEIGHT = 720

BOOKMARK_DEFAULT_WIDTH = 200    # default width of the bookmarks panel in pixels
BOOKMARK_MIN_WIDTH = 120        # minimum draggable width
BOOKMARK_THUMBNAIL_WIDTH = 160  # thumbnail max width in pixels
BOOKMARK_THUMBNAIL_HEIGHT = 120 # thumbnail max height in pixels
