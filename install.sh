#!/usr/bin/env bash
#
# install.sh - installs BBN-ImageViewer for the current user.
#
# Everything here lives under the user's own home directory - no root
# is needed for the app itself. The only place this script touches sudo
# is to install the GTK3/PyGObject/pycairo dependencies if they're missing, and even
# then only after asking first.

set -euo pipefail

APP_NAME="BBN-ImageViewer"
INSTALL_DIR="$HOME/.local/share/bbn-imageviewer"
BIN_DIR="$HOME/.local/bin"
BIN_LINK="$BIN_DIR/bbn-imageviewer"
DESKTOP_DIR="$HOME/.local/share/applications"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "$(id -u)" -eq 0 ]; then
    echo "Please run this as your normal user, not with sudo/root."
    echo "(It installs into your home directory, not system-wide.)"
    exit 1
fi

echo "Installing $APP_NAME for $USER..."
echo

# -- 1. Check for GTK3 / PyGObject / pycairo -------------------------------

if python3 -c "import gi, cairo; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk; gi.require_foreign('cairo')" 2>/dev/null; then
    echo "GTK3 / PyGObject / pycairo already available."
else
    echo "GTK3 / PyGObject / pycairo not found - $APP_NAME needs these to run."

    if command -v apt-get >/dev/null 2>&1; then
        INSTALL_CMD="sudo apt-get install -y python3-gi python3-gi-cairo gir1.2-gtk-3.0"
    elif command -v dnf >/dev/null 2>&1; then
        INSTALL_CMD="sudo dnf install -y python3-gobject python3-cairo gtk3"
    elif command -v pacman >/dev/null 2>&1; then
        INSTALL_CMD="sudo pacman -S --needed python-gobject python-cairo gtk3"
    elif command -v zypper >/dev/null 2>&1; then
        INSTALL_CMD="sudo zypper install -y python3-gobject python3-gobject-cairo gtk3"
    else
        INSTALL_CMD=""
    fi

    if [ -n "$INSTALL_CMD" ]; then
        echo "Detected command for your system:"
        echo "  $INSTALL_CMD"
        read -r -p "Run this now? [y/N] " REPLY
        if [[ "$REPLY" =~ ^[Yy]$ ]]; then
            eval "$INSTALL_CMD"
        else
            echo "Skipped - install the above manually before running $APP_NAME."
        fi
    else
        echo "Couldn't detect your package manager automatically."
        echo "Install GTK3, PyGObject and pycairo (commonly the 'python3-gi'"
        echo "or 'python-gobject' package, its cairo support package such as"
        echo "'python3-gi-cairo', plus the GTK3 typelib/'gtk3' package) using"
        echo "whatever your distro provides."
    fi
fi

echo

# -- 2. Copy the application files ------------------------------------------

mkdir -p "$INSTALL_DIR"
rm -rf "$INSTALL_DIR/bbn_imageviewer"
cp -r "$SCRIPT_DIR/bbn_imageviewer" "$INSTALL_DIR/"
cp "$SCRIPT_DIR/BBN-ImageViewer.py" "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR/BBN-ImageViewer.py"
find "$INSTALL_DIR" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true

echo "Copied application files to $INSTALL_DIR"

# -- 3. Create a launcher on PATH --------------------------------------------

mkdir -p "$BIN_DIR"
cat > "$BIN_LINK" <<EOF
#!/usr/bin/env bash
exec python3 "$INSTALL_DIR/BBN-ImageViewer.py" "\$@"
EOF
chmod +x "$BIN_LINK"

echo "Created launcher at $BIN_LINK"

case ":$PATH:" in
    *":$BIN_DIR:"*)
        ;;
    *)
        echo
        echo "Note: $BIN_DIR isn't on your PATH yet. Add this line to"
        echo "~/.bashrc (or your shell's equivalent) and open a new"
        echo "terminal to run 'bbn-imageviewer' directly:"
        echo
        echo "    export PATH=\"\$HOME/.local/bin:\$PATH\""
        echo
        ;;
esac

# -- 4. Install the desktop entry, so it shows up in the app menu -----------

mkdir -p "$DESKTOP_DIR"
cp "$SCRIPT_DIR/bbn-imageviewer.desktop" "$DESKTOP_DIR/"

echo "Installed desktop entry: $DESKTOP_DIR/bbn-imageviewer.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
fi

echo
echo "Done. $APP_NAME should now appear in your application menu,"
echo "and as an 'Open With' option for image files in your file manager."
echo "You can also launch it from a terminal with: bbn-imageviewer"
