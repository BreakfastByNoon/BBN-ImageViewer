"""
Image loading: load_pixbuf() decodes a file with its EXIF orientation
applied, and ImagePreloader decodes the next/previous images in a
background thread so stepping through a folder doesn't wait on disk
and JPEG decoding.
"""

import os
import queue
import threading

import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib

# Images bigger than this (in pixels) aren't preloaded, so a folder of
# huge scans can't quietly eat hundreds of MB holding neighbours in memory.
PRELOAD_MAX_PIXELS = 50_000_000


def load_pixbuf(path):
    """Decode `path`, rotated/flipped per its EXIF orientation tag (phones
    store photos sideways plus a tag saying which way is up). Raises
    GLib.Error if the file can't be decoded."""
    pixbuf = GdkPixbuf.Pixbuf.new_from_file(path)
    return pixbuf.apply_embedded_orientation() or pixbuf


def _file_stamp(path):
    """(mtime, size) - lets the cache notice a file changed on disk."""
    try:
        st = os.stat(path)
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


class ImagePreloader:
    """
    Holds decoded pixbufs for a small set of "wanted" paths (the current
    image's neighbours). All public methods are called from the GTK main
    thread; the worker thread only decodes, and hands results back via
    GLib.idle_add so the cache itself is only ever touched on the main thread.
    """

    def __init__(self):
        self._cache = {}       # path -> (stamp, pixbuf)
        self._wanted = []
        self._queue = queue.Queue()
        threading.Thread(target=self._worker, daemon=True).start()

    def take(self, path):
        """Return the preloaded pixbuf for `path` if we have an up-to-date
        one, else None (caller then decodes it itself)."""
        entry = self._cache.get(path)
        if entry and entry[0] == _file_stamp(path):
            return entry[1]
        return None

    def prefetch(self, paths):
        """Replace the wanted set with `paths`; drop anything else from the
        cache and start decoding whatever isn't cached yet."""
        self._wanted = [p for p in paths if p]
        for path in list(self._cache):
            if path not in self._wanted:
                del self._cache[path]
        for path in self._wanted:
            if self.take(path) is None:
                self._queue.put(path)

    def clear(self):
        self.prefetch([])

    # -- worker thread -------------------------------------------------

    def _worker(self):
        while True:
            path = self._queue.get()
            # Skip jobs that went stale while queued (user moved on).
            if path not in self._wanted:
                continue
            try:
                info = GdkPixbuf.Pixbuf.get_file_info(path)
                if info[0] is None or info[1] * info[2] > PRELOAD_MAX_PIXELS:
                    continue
                stamp = _file_stamp(path)
                pixbuf = load_pixbuf(path)
            except GLib.Error:
                continue  # let the real load report the error if it's opened
            GLib.idle_add(self._store, path, stamp, pixbuf)

    def _store(self, path, stamp, pixbuf):
        if path in self._wanted:
            self._cache[path] = (stamp, pixbuf)
        return False
