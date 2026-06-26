"""
BookmarkStore: an ordered list of bookmarked image paths with no duplicates.
Pure Python - no GTK dependency - so it can be unit-tested independently and
used before any GTK initialisation occurs.
"""


class BookmarkStore:

    def __init__(self):
        self._paths = []

    def add(self, path):
        """Add path if not already present. Returns True if it was added."""
        if path not in self._paths:
            self._paths.append(path)
            return True
        return False

    def remove(self, path):
        """Remove path if present. Returns True if it was removed."""
        if path in self._paths:
            self._paths.remove(path)
            return True
        return False

    def contains(self, path):
        return path in self._paths

    def paths(self):
        """Return a copy of the current bookmark list."""
        return list(self._paths)

    def load(self, data):
        """Restore from a list of path strings (e.g. from JSON)."""
        self._paths = [p for p in data if isinstance(p, str)]

    def dump(self):
        """Return the path list ready for JSON serialisation."""
        return list(self._paths)
