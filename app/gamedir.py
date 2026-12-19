"""Where Spirit Island Digital is installed.

Launching never needs this: the app starts the game through Steam's
steam:// link, which Steam resolves itself. The game folder is only read to
pull the spirit portraits and board pictures out of the game files
(_dev/extract_unity.py).

The folder that counts is the one holding SpiritIsland_Data, usually
    <Steam library>\\steamapps\\common\\Spirit Island
Steam libraries are found through the registry and libraryfolders.vdf, so
a game on another drive is found without asking.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

GAME = Path("steamapps") / "common" / "Spirit Island"
DATA = "SpiritIsland_Data"

FALLBACK_STEAM = [
    r"C:\Program Files (x86)\Steam",
    r"C:\Program Files\Steam",
    r"D:\Steam",
    r"D:\SteamLibrary",
    r"E:\SteamLibrary",
    "~/.steam/steam",
    "~/.local/share/Steam",
    "~/Library/Application Support/Steam",
]


def game_root(path: str | Path | None) -> Path | None:
    """The game folder for a given path - the folder itself, its parent when
    SpiritIsland_Data was picked, or None when it is not the game."""
    if not path:
        return None
    p = Path(path).expanduser()
    if p.name == DATA and p.is_dir():
        return p.parent
    if (p / DATA).is_dir():
        return p
    if (p / GAME / DATA).is_dir():          # a Steam folder was picked
        return p / GAME
    return None


def _steam_from_registry() -> list[Path]:
    if sys.platform != "win32":
        return []
    try:
        import winreg
    except ImportError:
        return []
    found = []
    for hive, key, value in (
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam",
             "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(hive, key) as k:
                found.append(Path(winreg.QueryValueEx(k, value)[0]))
        except OSError:
            continue
    return found


def _libraries(steam: Path) -> list[Path]:
    """Every library listed in Steam's libraryfolders.vdf."""
    vdf = steam / "steamapps" / "libraryfolders.vdf"
    try:
        text = vdf.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [Path(m.replace("\\\\", "\\"))
            for m in re.findall(r'"path"\s+"([^"]+)"', text)]


def candidates() -> list[Path]:
    """Steam folders and libraries to look in, most likely first."""
    steams = _steam_from_registry() + [Path(p).expanduser() for p in FALLBACK_STEAM]
    out: list[Path] = []
    for s in steams:
        for p in [s, *_libraries(s)]:
            if p not in out:
                out.append(p)
    return out


def detect() -> Path | None:
    """The game folder, found without help - or None."""
    for lib in candidates():
        root = game_root(lib)
        if root:
            return root
    return None


def find(stored: str | None) -> Path | None:
    """The stored folder if it still is the game, else whatever is found."""
    return game_root(stored) or detect()
