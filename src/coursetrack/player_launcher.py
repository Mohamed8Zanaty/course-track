import os
import shutil
import subprocess
from pathlib import Path


def open_streamtube(url):
    override = os.environ.get("COURSETRACK_STREAMTUBE")
    candidates = [Path(override).expanduser()] if override else []
    for name in ("streamtube", "StreamTube"):
        executable = shutil.which(name)
        if executable:
            candidates.append(Path(executable))
    for folder in ("applications", "Applications", "downloads", "Downloads", ".local/bin"):
        directory = Path.home() / folder
        if directory.is_dir():
            candidates.extend(sorted(p for p in directory.iterdir()
                if "streamtube" in p.name.lower() and p.name.lower().endswith(".appimage")))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            try:
                subprocess.Popen([str(path), url], start_new_session=True,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except OSError:
                continue
    return False
