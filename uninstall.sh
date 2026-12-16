
#!/usr/bin/env bash

set -euo pipefail

APP_DIR="$HOME/.local/share/applications"
SERVICE_DIR="$HOME/.config/systemd/user"

echo "Uninstalling CourseTrack..."

# Stop and disable automatic tracking
if command -v systemctl >/dev/null 2>&1 &&
   systemctl --user show-environment >/dev/null 2>&1; then

    systemctl --user disable --now \
        coursetrack.service 2>/dev/null || true
fi

# Remove service file
rm -f "$SERVICE_DIR/coursetrack.service"

if command -v systemctl >/dev/null 2>&1 &&
   systemctl --user show-environment >/dev/null 2>&1; then

    systemctl --user daemon-reload
fi

# Remove desktop launcher
rm -f "$APP_DIR/coursetrack.desktop"

# Uninstall Python package
if command -v pipx >/dev/null 2>&1; then
    pipx uninstall course-track
else
    echo "pipx not found. Package removal skipped."
fi

# Refresh KDE application menu
if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 --noincremental
fi

echo ""
echo "CourseTrack uninstalled."
echo "Your courses, progress and preferences are preserved."
echo "Remove the Firefox extension separately if desired."
