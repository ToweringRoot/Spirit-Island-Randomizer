"""Build the launch URL and hand it to Steam.

No browser is involved: the OS shell resolves the steam:// URL, exactly like a
double click on a shortcut would. That sidesteps the browser protocol prompt
which blocked the HTML predecessor in Firefox.

Nothing here knows where Steam is installed. steam:// is a protocol the Steam
client registers with the operating system, so the app works regardless of the
install folder - on Windows, macOS and Linux alike.
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from .model import Content, Setup, layout_pairs, layout_param

STEAM_APP_ID = "1236720"
WEB_BASE = "http://play.spiritislanddigital.com/"
SCHEME_BASE = "spiritisland://"


def query(setup: Setup, content: "Content | None" = None) -> str:
    """Query part of the launch URL, following the Handelabra spec."""
    p: list[str] = ["spirits=" + ",".join(setup.spirits)]
    if setup.boards:
        p.append("boards=" + ",".join(setup.boards))
        if setup.apart in setup.boards:
            # one board apart: the whole layout, the archipelago pair last
            river = setup.candidate.scenario == "TheGreatRiver"
            pairs = layout_pairs(len(setup.boards), river,
                                 setup.boards.index(setup.apart))
            p.append("layout=" + layout_param(setup.boards, pairs))
    c = setup.candidate
    p.append("adversary=" + c.adversary)
    if c.level > 0:
        p.append("adversaryLevel=" + str(c.level))
    if c.support:
        p.append("supportingAdversary=" + c.support)
        if c.support_level and c.support_level > 0:
            p.append("supportingAdversaryLevel=" + str(c.support_level))
    if c.scenario:
        p.append("scenario=" + c.scenario)
    if setup.expansions:
        p.append("useExpansions=" + ",".join(setup.expansions))
    p.append("useTokens=1")
    if setup.events:
        p.append("useEvents=1")
    if setup.progression:
        p.append("progressionSpirits=" + ",".join(setup.progression))
    if setup.aspects:
        # display name -> launch identifier (e.g. "Hostility" -> "SpreadingHostility")
        ids = [setup.aspect_ids.get(a, a) for a in setup.aspects]
        p.append("aspects=" + ",".join(ids))
    return "screen/NewGame?" + "&".join(p)


def scheme_url(setup: Setup) -> str:
    return SCHEME_BASE + query(setup)


def web_url(setup: Setup) -> str:
    return WEB_BASE + query(setup)


def steam_url(setup: Setup) -> str:
    return f"steam://run/{STEAM_APP_ID}/?url=" + quote(scheme_url(setup), safe="")


def launch(setup: Setup) -> tuple[bool, str]:
    """Start the game. Returns (worked, message for the UI)."""
    url = steam_url(setup)
    system = platform.system()
    try:
        if system == "Windows":
            os.startfile(url)                      # noqa: S606  (Windows-only)
            return True, "Handed to Steam."
        if system == "Darwin":
            subprocess.Popen(["open", url])
            return True, "Handed to Steam."
        subprocess.Popen(["xdg-open", url])
        return True, "Handed to Steam."
    except OSError as exc:
        return False, f"Launch failed: {exc}"


def shortcut_suffix() -> str:
    """File type the current system understands as a clickable link."""
    system = platform.system()
    if system == "Windows":
        return ".url"
    if system == "Darwin":
        return ".webloc"
    return ".desktop"


def _shortcut_body(url: str, title: str) -> tuple[str, str]:
    """(text, newline) for the shortcut file of the current system."""
    system = platform.system()
    if system == "Windows":
        return f"[InternetShortcut]\nURL={url}\nIconIndex=0\n", "\r\n"
    if system == "Darwin":
        # .webloc is a plist; Finder opens it like a bookmark.
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                '<plist version="1.0">\n<dict>\n\t<key>URL</key>\n'
                f'\t<string>{url}</string>\n</dict>\n</plist>\n'), "\n"
    return (f"[Desktop Entry]\nType=Link\nName={title}\nURL={url}\n"
            "Icon=applications-games\n"), "\n"


def write_shortcut(setup: Setup, target_dir: Path, content: Content) -> Path:
    """Write a clickable link file - to keep a setup or pass it on.

    Windows gets an .url internet shortcut, macOS a .webloc bookmark, Linux a
    .desktop link. All three open the same steam:// URL.
    """
    c = setup.candidate
    stem = "SpiritIsland-{adv}-L{lvl}-D{diff}".format(
        adv="".join(ch for ch in content.adversary_name(c.adversary) if ch.isalpha()),
        lvl=c.level, diff=setup.difficulty)
    suffix = shortcut_suffix()
    path = target_dir / f"{stem}{suffix}"
    i = 2
    while path.exists():
        path = target_dir / f"{stem}_{i}{suffix}"
        i += 1
    text, newline = _shortcut_body(steam_url(setup), stem)
    with path.open("w", encoding="utf-8", newline=newline) as fh:
        fh.write(text)
    if suffix == ".desktop":
        try:
            path.chmod(0o755)          # some desktops only trust executables
        except OSError:
            pass
    return path


def reveal(path: Path) -> None:
    """Show the folder in Explorer/Finder/file manager."""
    try:
        if platform.system() == "Windows":
            subprocess.Popen(["explorer", "/select,", str(path)])
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", "-R", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path.parent)])
    except OSError:
        pass


def is_windows() -> bool:
    return platform.system() == "Windows"


def python_info() -> str:
    return f"Python {sys.version.split()[0]}"
