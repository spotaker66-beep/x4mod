#!/usr/bin/env bash
# Install x4mod into ~/.local
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
command -v 7z >/dev/null || echo "Warning: 7z is missing (sudo apt install p7zip-full)"
install -Dm755 x4mod "$HOME/.local/bin/x4mod"
install -Dm644 gui.py "$HOME/.local/share/x4mod/gui.py"
install -Dm644 ui.html "$HOME/.local/share/x4mod/ui.html"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/x4mod.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=X4 Mod Manager
Comment=Install, remove and update X4 mods
Exec="$HOME/.local/bin/x4mod" gui
Terminal=false
Categories=Game;
DESKTOP
echo "Installed. Run: x4mod gui"
