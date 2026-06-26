"""
BBN-ImageViewer - a small, fast image viewer for Linux.

Package layout:
    constants.py      - shared config, About-dialog metadata
    zoom.py           - ZoomController
    file_actions.py   - FileActions (dialogs, save, clipboard, reveal)
    folder_nav.py     - sort-key functions, folder scanning for next/prev
    image_canvas.py   - ImageCanvas (display, zoom, rotate/flip, pan)
    bookmark_store.py - BookmarkStore (pure data model, no GTK)
    bookmarks.py      - BookmarkPanel (sidebar widget)
    menu.py           - menu bar construction
    toolbar.py        - bottom bar with zoom controls and folder navigation
    settings.py       - settings persistence (read/write JSON)
    app_window.py     - ImageViewerWindow, the main window

Run BBN-ImageViewer.py at the project root to launch the app.
"""

from .constants import APP_NAME, APP_VERSION

__all__ = ["APP_NAME", "APP_VERSION"]
