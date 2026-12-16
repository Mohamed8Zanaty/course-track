
#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${PIPX_BIN_DIR:-$HOME/.local/bin}"
APP_DIR="$HOME/.local/share/applications"
SERVICE_DIR="$HOME/.config/systemd/user"

echo "Installing CourseTrack..."

# Check requirements
if ! command -v pipx >/dev/null 2>&1; then
    echo "pipx is required."
    echo "Fedora: sudo dnf install pipx"
    echo "Arch:   sudo pacman -S python-pipx"
    exit 1
fi

# Install or upgrade CourseTrack
pipx install --force "$PROJECT_DIR[gui]"
pipx ensurepath

# Verify installation
if [[ ! -x "$BIN_DIR/coursetrack" || ! -x "$BIN_DIR/ct" ]]; then
    echo "Installation verification failed."
    exit 1
fi

# Create desktop launcher
mkdir -p "$APP_DIR"

cat > "$APP_DIR/coursetrack.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=CourseTrack
GenericName=Course Progress Tracker
Comment=Track your YouTube learning progress
Exec="$BIN_DIR/coursetrack"
Icon=applications-education
Terminal=false
Categories=Education;Utility;
StartupNotify=true
EOF

# Configure automatic tracking
if command -v systemctl >/dev/null 2>&1 &&
   systemctl --user show-environment >/dev/null 2>&1; then

    mkdir -p "$SERVICE_DIR"

    cat > "$SERVICE_DIR/coursetrack.service" <<EOF
[Unit]
Description=CourseTrack automatic tracking server
After=network.target

[Service]
Type=simple
ExecStart="$BIN_DIR/ct" serve
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF

    systemctl --user daemon-reload
    systemctl --user enable coursetrack.service
    systemctl --user restart coursetrack.service

else
    echo "Automatic server startup was not configured."
    echo "Start the server manually using: ct serve"
fi

echo ""
echo "CourseTrack installed successfully!"
echo "GUI: coursetrack"
echo "CLI: ct"
echo "You can also launch CourseTrack from your application menu."
