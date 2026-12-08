# Credits & Acknowledgements

BBN-ImageViewer is built on the following open-source libraries and tools.
Each is used as a runtime dependency (none of their source code is bundled
or modified), and their respective licenses govern their own distributions.

---

## GTK3 — GNU Lesser General Public License v2.1 or later

**The GIMP Toolkit (GTK)** provides the window, widgets, menus, dialogs,
drag-and-drop, and all other UI infrastructure in BBN-ImageViewer.

- Project: https://gtk.org
- License: LGPL-2.1-or-later — https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html
- Copyright: The GTK Team and contributors

---

## GdkPixbuf — GNU Lesser General Public License v2.1 or later

**GdkPixbuf** handles all image loading, scaling, rotation, and saving.
It supplies the format support for JPG, PNG, BMP, WebP, GIF, TIFF, ICO,
SVG, and every other image type BBN-ImageViewer can open or save.

- Project: https://docs.gtk.org/gdk-pixbuf/
- License: LGPL-2.1-or-later — https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html
- Copyright: The GTK Team and contributors

---

## PyGObject — GNU Lesser General Public License v2.1 or later

**PyGObject** provides the Python bindings for GTK3, GdkPixbuf, GLib,
Pango, and Gio, making all of the above accessible from Python code.

- Project: https://pygobject.gnome.org
- License: LGPL-2.1-or-later — https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html
- Copyright: The GNOME Project and contributors

---

## GLib / GIO — GNU Lesser General Public License v2.1 or later

**GLib** supplies the core event loop, idle callbacks, and data utilities
used throughout the application. **GIO** provides the application
information API used by the Open With dialog.

- Project: https://docs.gtk.org/glib/
- License: LGPL-2.1-or-later — https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html
- Copyright: The GTK Team and contributors

---

## Pango — GNU Lesser General Public License v2.1 or later

**Pango** handles the text layout and ellipsisation used in the bookmarks
panel's filename labels.

- Project: https://pango.gnome.org
- License: LGPL-2.1-or-later — https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html
- Copyright: The Pango Team and contributors

---

## cairo — GNU Lesser General Public License v2.1 or Mozilla Public License 1.1

**cairo** is the 2D graphics library GTK3 draws with. BBN-ImageViewer uses
it directly to paint the image, scaling only the visible region on the fly
so zooming stays fast at any level.

- Project: https://www.cairographics.org
- License: LGPL-2.1 or MPL-1.1 (your choice) — https://www.cairographics.org/download/
- Copyright: The cairo authors and contributors

---

## pycairo — GNU Lesser General Public License v2.1 or Mozilla Public License 1.1

**pycairo** provides the Python bindings for cairo.

- Project: https://pycairo.readthedocs.io
- License: LGPL-2.1-only or MPL-1.1 (your choice) — https://github.com/pygobject/pycairo/blob/main/COPYING
- Copyright: The pycairo authors and contributors

---

## Python — Python Software Foundation License v2

**Python 3** is the language BBN-ImageViewer is written in. The standard
library modules used include `os`, `sys`, `re`, `json`, `shutil`,
`subprocess`, `threading`, `queue`, and `urllib.parse`.

- Project: https://www.python.org
- License: PSF-2.0 — https://docs.python.org/3/license.html
- Copyright: Python Software Foundation

---

## LGPL Compliance Note

GTK3, GdkPixbuf, PyGObject, GLib/GIO, and Pango are all licensed under
the GNU Lesser General Public License v2.1 or later, and cairo and pycairo
are available under the LGPL v2.1 (or alternatively the MPL 1.1). BBN-ImageViewer uses
these libraries dynamically at runtime and does not incorporate or modify
their source code. Under the terms of the LGPL, this means:

- You are free to use, modify, and distribute BBN-ImageViewer (subject to
  its own MIT License above).
- If you modify any of the LGPL-licensed libraries themselves, you must
  make those modifications available under the LGPL.
- The unmodified LGPL libraries remain governed by their own licenses
  regardless of the license of this application.

For the full text of the LGPL v2.1, see:
https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html
