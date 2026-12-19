"""Directories of the app.

User data lives portably next to the executable (or next to the project folder
when running from source). Nothing is written to %APPDATA%, ~/Library or the
registry - the whole folder can be moved to a stick.

Every path is derived at runtime, so the app does not care which folder it was
unpacked into, nor where Steam itself is installed. The one exception: if the
app folder is read-only (macOS /Applications, a shared drive), user data falls
back to the usual per-user location of the system.
"""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

APP_FOLDER = "SpiritIslandRandomizer"


def _is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def app_root() -> Path:
    """Root of the installation.

    Frozen (PyInstaller --onedir): the folder holding the executable.
    From source: the project folder, i.e. the parent of app/.
    """
    if _is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    """Folder with the bundled data (data/content.json)."""
    if _is_frozen():
        # PyInstaller puts bundled files under sys._MEIPASS; with --onedir
        # that is the _internal directory next to the executable.
        base = Path(getattr(sys, "_MEIPASS", app_root()))
        candidate = base / "data"
        if candidate.is_dir():
            return candidate
        return app_root() / "data"
    return app_root() / "data"


def content_file() -> Path:
    """content.json - a user-kept copy next to the executable wins."""
    external = app_root() / "data" / "content.json"
    if external.is_file():
        return external
    return resource_dir() / "content.json"


def _fallback_userdata() -> Path:
    """Per-user location, used when the app folder cannot be written to."""
    system = platform.system()
    if system == "Windows":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")
    elif system == "Darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    return base / APP_FOLDER


def userdata_dir() -> Path:
    """Portable folder for settings and profiles.

    Normally userdata/ next to the app. If that cannot be created or written
    to - an app bundle in /Applications, a read-only share - the per-user
    location of the system is used instead, so the app still starts.
    """
    d = app_root() / "userdata"
    try:
        d.mkdir(parents=True, exist_ok=True)
        probe = d / ".write-test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return d
    except OSError:
        pass
    d = _fallback_userdata()
    d.mkdir(parents=True, exist_ok=True)
    return d


def art_dir() -> Path:
    """Pictures copied from the user's own game (app/extract.py): icons/,
    boards/, ships/. They belong to the game, so the app ships none."""
    return userdata_dir() / "art"


def history_file() -> Path:
    """The last few rolls, so they are still there after a restart."""
    return userdata_dir() / "history.json"


def profiles_file() -> Path:
    return userdata_dir() / "profiles.json"


def settings_file() -> Path:
    return userdata_dir() / "settings.json"


def shortcuts_dir() -> Path:
    d = userdata_dir() / "shortcuts"
    old = userdata_dir() / "verknuepfungen"
    if old.is_dir() and not d.exists():
        try:
            old.rename(d)              # keep shortcuts saved by older versions
        except OSError:
            d = old
    d.mkdir(parents=True, exist_ok=True)
    return d
