#!/usr/bin/env python3
"""
BBN-ImageViewer entry point. Run this file directly:

    python3 BBN-ImageViewer.py [path/to/image]

The actual implementation lives in the sibling bbn_imageviewer/ package -
see that package's __init__.py for the module layout.
"""

import sys

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from bbn_imageviewer.app_window import ImageViewerWindow


def main():
    initial_path = sys.argv[1] if len(sys.argv) > 1 else None
    window = ImageViewerWindow(initial_path)
    window.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
