# BBN-ImageViewer

A simple, fast image viewer for Linux, built with Python and GTK3.
Part of the **Breakfast By Noon** (BBN) software umbrella.

---

## Features

- **Broad format support** — JPG, PNG, BMP, WebP, GIF, TIFF, ICO, SVG, PNM, XPM, and anything else your system's GdkPixbuf loaders handle
- **Folder navigation** — step through all images in the same folder with the Left/Right arrow keys or the toolbar buttons; optionally loop back around when you reach either end; neighbouring images are preloaded in the background, and holding an arrow key skips ahead without decoding every image in between
- **Status bar** — shows the file name, resolution, file size, and current zoom level
- **Fit-to-window zoom** — opens every image scaled to fit the window; manually zoom in/out with the scroll wheel, Ctrl+/Ctrl−, or the toolbar buttons
- **Fast at any zoom level** — only the visible part of the image is drawn, so zooming in stays smooth and memory use stays flat even at 2000%
- **Zoom-centered panning** — zooming always keeps the current center of the viewport in place; drag-to-pan with the left mouse button, or nudge with Ctrl+Arrow
- **Automatic photo orientation** — photos from phones and cameras are shown upright according to their EXIF orientation tag
- **Non-destructive rotate & flip** — rotate 90° clockwise/counterclockwise and flip horizontally or vertically; transforms are in-memory only and applied to the file only when you explicitly Save As
- **Save As with format conversion** — save the current image (with any transforms baked in) to a new file; the format is inferred from the extension you type
- **Bookmarks sidebar** — pin images from any folder for quick access; resize by dragging the divider; dock on the left or right; drag images from Nemo (or any file manager) directly onto the panel to add them
- **Drag and drop** — drag an image from your file manager onto the main viewport to open it, or onto the bookmarks panel to add and immediately select it
- **Soft delete** — pressing Delete moves the current image to a `deleted_backup` subfolder in the same directory; optionally switch to permanent deletion (with a confirmation prompt) via Options
- **Persistent settings** — sort order, loop navigation, delete mode, bookmark list, sidebar width, and more are saved between sessions (on by default)
- **Theme-aware** — uses stock GTK3 widgets with no hardcoded colours; inherits whatever desktop theme is active

---

## Installation

Requires Python 3, GTK3/PyGObject, and pycairo. On most Linux desktops these are already present. If not:

**Debian / Ubuntu / Linux Mint**
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0
```

**Fedora**
```bash
sudo dnf install python3-gobject python3-cairo gtk3
```

**Arch**
```bash
sudo pacman -S python-gobject python-cairo gtk3
```

**OpenSUSE**
```bash
sudo zypper install python3-gobject python3-gobject-cairo gtk3
```

### Install (per-user, no root required)

```bash
bash install.sh
```

This copies the app to `~/.local/share/bbn-imageviewer/`, creates a `bbn-imageviewer` command in `~/.local/bin/`, and installs a desktop entry so BBN-ImageViewer appears in your application menu and as an "Open With" option for image files.

### Uninstall

```bash
bash uninstall.sh
```

### Run directly (no install)

```bash
python3 BBN-ImageViewer.py [path/to/image]
```

---

## Keyboard Shortcuts

### File

| Action | Shortcut |
|---|---|
| Open | Ctrl+O |
| Open With | Ctrl+W |
| Save As | Ctrl+S |
| Copy Filename to Clipboard | Ctrl+C |
| Go to Folder (reveal in file manager) | Ctrl+F |
| Add to Bookmarks | Ctrl+B |
| Quit | Ctrl+Q |

### Navigation

| Action | Shortcut |
|---|---|
| Previous image in folder | Left Arrow |
| Next image in folder | Right Arrow |
| Delete / move to deleted_backup | Delete |

### Zoom & Pan

| Action | Shortcut |
|---|---|
| Zoom in | Ctrl++ or scroll wheel up |
| Zoom out | Ctrl+− or scroll wheel down |
| Fit to window (reset zoom) | Ctrl+0 |
| Pan | Click and drag, or Ctrl+Arrow |

### Image Transforms

| Action | Shortcut |
|---|---|
| Rotate clockwise | Ctrl+R |
| Rotate counterclockwise | Ctrl+Shift+R |
| Flip horizontal | Ctrl+H |
| Flip vertical | Ctrl+Shift+H |

### Bookmarks

| Action | How |
|---|---|
| Add current image | Ctrl+B or File → Add to Bookmarks |
| Navigate bookmarks | Up / Down arrow (when panel is focused) |
| Open highlighted bookmark | Enter or single click |
| Remove highlighted bookmark | Delete (when panel is focused) |
| Remove a specific bookmark | Click the ✕ on its thumbnail |
| Add via drag and drop | Drag from file manager onto the panel |
| Close panel | Click ✕ in panel header, or View → Show Bookmarks |

---

## Menus

### File
- **Open** — open an image file via dialog
- **Open With** — choose an external application to open the current image
- **Save As** — save the current image (with any rotation/flip applied) to a new file
- **Copy Filename** — copy the current filename (without path) to the clipboard
- **Go to Folder** — reveal the current image in your file manager
- **Add to Bookmarks** — add the current image to the bookmarks panel
- **Quit**

### Image
All transforms are non-destructive — the original file on disk is never modified unless you explicitly use Save As.

- **Rotate Clockwise / Counterclockwise**
- **Flip Horizontal / Vertical**

### View
- **Sort By** — sort folder images by Name, Date Modified, Size, or Type
- **Reverse Order** — reverse the current sort direction
- **Loop Navigation** — when off (default), navigation stops at the first/last image; when on, it wraps around
- **Keep Zoom Across Resolutions** — when off (default), your zoom carries over to the next image only if it has the same resolution; when on, an image of a different resolution is zoomed to show exactly the same view, so you can flip between two versions of the same picture (e.g. an original and an upscale) and compare them directly
- **Show Bookmarks** — toggle the bookmarks sidebar
- **Bookmarks on Left** — dock the sidebar on the left instead of the right

### Options
- **Delete Permanently** — when off (default), Delete moves images to `deleted_backup` with no confirmation prompt; when on, deletion is permanent and asks for confirmation first
- **Persist Settings** — when on (default), all toggle states and the bookmark list are saved to `~/.config/bbn-imageviewer/settings.json` and restored on next launch

### Help
- **About** — version and copyright information

---

## Bookmarks Sidebar

The sidebar can be shown via **View → Show Bookmarks**. Once visible:

- Drag the divider left or right to resize it; the width is remembered between sessions
- Dock it on either side via **View → Bookmarks on Left**
- Add images by dragging from Nemo or another file manager directly onto the panel
- Click a thumbnail (or press Enter when it's highlighted) to open it in the main viewport
- Arrow keys move the highlight without loading; only Enter or a click loads the image
- The panel only responds to keyboard events when it has focus; clicking the main image area returns focus to the viewport and clears the bookmark highlight

---

## Soft Delete

By default, pressing Delete moves the current image to a `deleted_backup` folder inside its parent directory. No confirmation is shown since this is easily reversible by hand. To recover a file, open `deleted_backup` in your file manager and move it back.

Enable **Options → Delete Permanently** to switch to true deletion with a confirmation prompt.

---

## Drag and Drop

Drag any image file from Nemo (or any GTK-aware file manager) onto:

- **The main viewport** — opens it as the current image and updates folder navigation to its directory
- **The bookmarks panel** — adds it to the bookmarks list and opens it immediately

---

## Dependencies

BBN-ImageViewer has no bundled dependencies. At runtime it requires:

- **Python 3** (3.8 or later)
- **GTK3** — window toolkit (`gtk3` / `libgtk-3`)
- **PyGObject** — Python GTK bindings (`python3-gi` / `python-gobject`)
- **GdkPixbuf** — image loading, included with GTK3 (`gir1.2-gdkpixbuf-2.0`)
- **pycairo** — Python cairo bindings used to draw the image (`python3-gi-cairo` / `python-cairo`)

WebP save support requires the GdkPixbuf WebP saver plugin (`webp` loader is usually present; the saver may need a separate package on some distributions).

---

## License

Copyright © 2026 Ben Brennan. Released under the **MIT License** — see [LICENSE](LICENSE) for the full text.

BBN-ImageViewer is built on GTK3, GdkPixbuf, PyGObject, GLib, and Pango, all of which are licensed under the LGPL v2.1 or later; on cairo and pycairo, which are dual-licensed under the LGPL v2.1 and MPL 1.1; and on Python, which is licensed under the PSF License. Full attribution and license references for all dependencies are in [CREDITS.md](CREDITS.md).
