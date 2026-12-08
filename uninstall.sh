#!/usr/bin/env bash
#
# uninstall.sh - removes everything install.sh created for the current
# user. Doesn't touch the GTK3/PyGObject system dependency, since other
# applications on the system likely rely on it too.

set -euo pipefail

APP_NAME="BBN-ImageViewer"
INSTALL_DIR="$HOME/.local/share/bbn-imageviewer"
BIN_LINK="$HOME/.local/bin/bbn-imageviewer"
DESKTOP_FILE="$HOME/.local/share/applications/bbn-imageviewer.desktop"

if [ "$(id -u)" -eq 0 ]; then
    echo "Please run this as your normal user, not with sudo/root."
    echo "(install.sh only ever wrote into your own home directory.)"
    exit 1
fi

echo "Uninstalling $APP_NAME for $USER..."
echo

removed_anything=false

if [ -d "$INSTALL_DIR" ]; then
    rm -rf "$INSTALL_DIR"
    echo "Removed $INSTALL_DIR"
    removed_anything=true
fi

if [ -f "$BIN_LINK" ]; then
    rm -f "$BIN_LINK"
    echo "Removed $BIN_LINK"
    removed_anything=true
fi

if [ -f "$DESKTOP_FILE" ]; then
    rm -f "$DESKTOP_FILE"
    echo "Removed $DESKTOP_FILE"
    removed_anything=true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
fi

echo
if [ "$removed_anything" = true ]; then
    echo "Done. $APP_NAME has been uninstalled."
    echo "(GTK3/PyGObject itself was left in place - other apps use it too.)"
else
    echo "Nothing found to remove - $APP_NAME doesn't appear to be"
    echo "installed for this user."
fi
