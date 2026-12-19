"""Fetches spirit and adversary pictures for data/icons/.

Run:      _dev\\fetch_icons.bat        or        python _dev/fetch_icons.py

The source is the open Tabletop Simulator mod of Spirit Island:
  https://github.com/spirit-island/spirit-island-mod
It holds one object.json per object, carrying the official name and the image
address. The images themselves sit on Steam's content CDN
(steamusercontent-a.akamaihd.net) and can be fetched without signing in.

Why not the wiki: spiritislandwiki.com answers scripts with 403 Forbidden,
even with complete browser headers.

Procedure: download the repository as an archive once, search it locally for
names and image addresses, then fetch only the pictures that are needed.
Existing files are left untouched.
"""
from __future__ import annotations

import io
import json
import re
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REPO = "spirit-island/spirit-island-mod"
OUT = ROOT / "data" / "icons"
PAUSE = 0.25
UA = "SpiritIslandRandomizer/2.7 (private tool, fetches its own icons)"

# Fields in which Tabletop Simulator stores image addresses
URL_FIELDS = ("ImageURL", "FaceURL", "DiffuseURL")


def norm(text: str) -> str:
    """Make names comparable: letters and digits only, lowercase."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def fetch(url: str, timeout: int = 60, quiet: bool = False) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        if not quiet:
            print(f"    HTTP {exc.code}")
    except Exception as exc:                                   # noqa: BLE001
        if not quiet:
            print(f"    Error: {exc}")
    return None


def default_branch() -> str | None:
    """Ask for the repo's default branch - names do change."""
    raw = fetch(f"https://api.github.com/repos/{REPO}", timeout=25, quiet=True)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8")).get("default_branch")
    except ValueError:
        return None


def download_archive() -> bytes | None:
    """Fetch the repo as an archive - trying several address forms.

    GitHub offers the same content under different paths, and which of them
    are reachable depends on the network and whatever sits in between. So they
    are tried one after another, printing what happens with which.
    """
    branches: list[str] = []
    found = default_branch()
    if found:
        print(f"  default branch according to GitHub: {found}")
        branches.append(found)
    for name in ("master", "main"):
        if name not in branches:
            branches.append(name)

    attempts: list[str] = []
    for branch in branches:
        attempts += [
            f"https://codeload.github.com/{REPO}/tar.gz/refs/heads/{branch}",
            f"https://codeload.github.com/{REPO}/tar.gz/{branch}",
            f"https://github.com/{REPO}/archive/refs/heads/{branch}.tar.gz",
            f"https://api.github.com/repos/{REPO}/tarball/{branch}",
        ]
    attempts.append(f"https://api.github.com/repos/{REPO}/tarball")

    for url in attempts:
        short = url.replace("https://", "")
        print(f"  trying {short[:72]}")
        data = fetch(url, timeout=120)
        if data and len(data) > 10000:
            return data
    return None


# --------------------------------------------------------------------------- #
# Search the mod archive
# --------------------------------------------------------------------------- #
def _deck_info(node: dict) -> tuple[str, int, int, int] | None:
    """Atlas address and cell of a Tabletop Simulator card.

    Cards are not stored as single pictures but as a grid inside one sheet.
    CardID is deck_key*100 + running index, and the grid is given as
    NumWidth/NumHeight in CustomDeck.
    """
    card = node.get("CardID")
    decks = node.get("CustomDeck")
    if card is None or not isinstance(decks, dict):
        return None
    try:
        card = int(card)
    except (TypeError, ValueError):
        return None
    key = str(card // 100)
    deck = decks.get(key) or next(iter(decks.values()), None)
    if not isinstance(deck, dict):
        return None
    url = deck.get("FaceURL")
    if not isinstance(url, str) or not url.startswith("http"):
        return None
    width = int(deck.get("NumWidth") or 1)
    height = int(deck.get("NumHeight") or 1)
    return (url, max(width, 1), max(height, 1), card % 100)


def collect_images(data: bytes) -> list[tuple[list[str], str, str]]:
    """All (name variants, object kind, image address) from the archive.

    Every object.json is searched deliberately instead of following
    index.list - that keeps the script working when the mod is restructured.

    Several names are collected per object: the nickname and the name derived
    from the description. Adversary pieces are often called just "L" in the
    nickname, while the description reads "Habsburg-Mining Lv 4".
    """
    hits: list[tuple[list[str], str, str]] = []

    def walk(node) -> None:
        if isinstance(node, dict):
            nick = (node.get("Nickname") or "").strip()
            description = (node.get("Description") or "").strip()
            kind = node.get("Name") or ""
            names: list[str] = []
            if nick and len(nick) > 1:
                names.append(nick)
            if description:
                from_text = re.split(r"\s+Lv\s*\d*", description)[0].strip()
                if from_text and from_text not in names:
                    names.append(from_text)
            if names:
                deck = _deck_info(node)
                if deck:
                    hits.append((names, kind, deck))
                else:
                    found = None
                    for field in URL_FIELDS:
                        url = node.get(field)
                        if isinstance(url, str) and url.startswith("http"):
                            found = url
                            break
                    if found is None:
                        for value in node.values():
                            if not isinstance(value, dict):
                                continue
                            for field in URL_FIELDS:
                                url = value.get(field)
                                if isinstance(url, str) and url.startswith("http"):
                                    found = url
                                    break
                            if found:
                                break
                    if found:
                        hits.append((names, kind, (found, 1, 1, 0)))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    try:
        tar = tarfile.open(fileobj=io.BytesIO(data), mode="r:gz")
    except tarfile.TarError as exc:
        print(f"  archive not readable: {exc}")
        return hits
    with tar:
        for member in tar:
            if not member.isfile() or not member.name.endswith("object.json"):
                continue
            fh = tar.extractfile(member)
            if fh is None:
                continue
            try:
                walk(json.loads(fh.read().decode("utf-8", "replace")))
            except ValueError:
                continue
    return hits


# Words that give away a side piece - backs, markers, overlays
SIDE_WORDS = ("overlay", "back", "token", "marker", "reminder", "presence",
              "destroyed", "reverse", "blight", "setup")


def best_image(candidates: list[tuple[str, tuple, str]]):
    """Pick the actual panel out of several pictures sharing one name.

    In this mod Custom_Tile is the spirit panel; next to it sit markers, card
    backs and overlays carrying the same name. So first sort out anything with
    a side-piece word, then order by object kind.
    """
    if not candidates:
        return None

    def rank(entry) -> tuple[int, int, int]:
        kind, image, name = entry
        single_image = image[1] == 1 and image[2] == 1
        side_piece = any(w in name.lower() for w in SIDE_WORDS)
        if kind == "Custom_Tile":
            kind_rank = 0
        elif "Tile" in kind or "Card" in kind:
            kind_rank = 1
        else:
            kind_rank = 2
        # Single pictures beat a cell out of the sheet, but only when they
        # really show the panel.
        return (1 if side_piece else 0, kind_rank, 1 if single_image else 0)

    return sorted(candidates, key=rank)[0][1]


def extension(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:2] == b"\xff\xd8":
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".png"


# --------------------------------------------------------------------------- #
# Split up sheets
# --------------------------------------------------------------------------- #
MAX_EDGE = 900           # stored pictures stay manageable
_atlas_cache: dict[str, bytes] = {}


def fetch_atlas(url: str) -> bytes | None:
    """Load a sheet only once, even when twenty cards sit inside it."""
    if url in _atlas_cache:
        return _atlas_cache[url]
    data = fetch(url, timeout=180)
    if data:
        _atlas_cache[url] = data
        print(f"    sheet loaded ({len(data) / 1048576:.1f} MB)")
    return data


def save_cell(image: tuple[str, int, int, int],
              target_stem: Path) -> Path | None:
    """Cut one cell out of the sheet and store it scaled down.

    Without this every spirit would get the same multi-megabyte atlas - the
    same picture for all of them, and a sluggish program start.
    """
    url, columns, rows, index = image
    data = fetch_atlas(url)
    if not data or len(data) < 1000:
        return None

    if columns == 1 and rows == 1:
        target = target_stem.with_suffix(extension(data))
        target.write_bytes(data)
        return target

    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage
    except ImportError:
        print("    PySide6 is missing - the sheet cannot be split up")
        return None

    atlas = QImage()
    if not atlas.loadFromData(data):
        print("    sheet not readable")
        return None

    cw = atlas.width() // columns
    ch = atlas.height() // rows
    x = (index % columns) * cw
    y = (index // columns) * ch
    if cw <= 0 or ch <= 0 or y + ch > atlas.height():
        print(f"    cell {index} lies outside the {columns}x{rows} grid")
        return None

    cell = atlas.copy(x, y, cw, ch)
    if max(cell.width(), cell.height()) > MAX_EDGE:
        cell = cell.scaled(MAX_EDGE, MAX_EDGE,
                           Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
    target = target_stem.with_suffix(".png")
    return target if cell.save(str(target), "PNG") else None


# --------------------------------------------------------------------------- #
def main() -> int:
    from app.model import Content

    content = Content.load()
    OUT.mkdir(parents=True, exist_ok=True)

    wanted: dict[str, tuple[str, str]] = {}    # normalised name -> (id, display)
    for s in content.spirits:
        wanted[norm(s.name)] = (s.id, s.name)
    for a in content.adversaries:
        wanted[norm(a.name)] = (a.id, a.name)

    # Oversized files come from an earlier run that gave every spirit the
    # whole sheet. Those get replaced.
    TOO_BIG = 3 * 1024 * 1024
    pending: dict[str, tuple[str, str]] = {}
    replaced = 0
    for k, v in wanted.items():
        existing = list(OUT.glob(v[0] + ".*"))
        if not existing:
            pending[k] = v
            continue
        if any(f.stat().st_size > TOO_BIG for f in existing):
            for f in existing:
                f.unlink()
            pending[k] = v
            replaced += 1
    print(f"{len(wanted)} entries, {len(wanted) - len(pending)} of them already there.")
    if replaced:
        print(f"{replaced} oversized file(s) from an earlier run removed - "
              "those contained the whole sheet.")
    if not pending:
        print("Nothing to do.")
        return 0

    print(f"Loading mod data from github.com/{REPO} ...")
    archive = download_archive()
    if archive is None:
        print("\nNone of the archive addresses answered.")
        print("Check in a browser whether https://github.com/" + REPO + " is")
        print("reachable. If it is, something on the network is probably "
              "blocking the archive addresses (codeload.github.com).")
        return 1
    print(f"  {len(archive) / 1048576:.1f} MB loaded, looking for image addresses ...")

    hits = collect_images(archive)
    print(f"  {len(hits)} named objects with a picture found.\n")

    # Exact name matches first, only then partial ones - otherwise an
    # "England Build Overlay" grabs the spot of the actual England panel.
    mapping: dict[str, list[tuple[str, str, str]]] = {}
    for names, kind, url in hits:
        for name in names:
            if norm(name) in pending:
                mapping.setdefault(norm(name), []).append(
                    (kind, url, " ".join(names)))
                break

    for names, kind, url in hits:
        if any(norm(name) in pending for name in names):
            continue
        for name in names:
            n = norm(name)
            if len(n) < 4:
                continue
            # Partial match, e.g. "Habsburg-Mining" <-> "Habsburg Mining
            # Expedition". "Habsburg" alone fits Monarchy AND Mining
            # Expedition - then the name that overshoots least wins.
            matching = [k for k in pending
                        if (k.startswith(n) or n.startswith(k)) and not mapping.get(k)]
            if not matching:
                continue
            matching.sort(key=lambda k: abs(len(k) - len(n)))
            if len(matching) > 1 and \
                    abs(len(matching[0]) - len(n)) == abs(len(matching[1]) - len(n)):
                continue                      # equally close - better not guess
            mapping.setdefault(matching[0], []).append(
                (kind, url, " ".join(names)))
            break

    fetched = missing = 0
    gaps: list[str] = []
    for key, (ident, display) in sorted(pending.items(),
                                        key=lambda kv: kv[1][1]):
        image = best_image(mapping.get(key, []))
        if not image:
            print(f"  {display}: not found in the mod")
            gaps.append(f"{ident}  ({display})")
            missing += 1
            continue
        grid = "" if image[1] * image[2] == 1 else f"  [cell {image[3]} of {image[1]}x{image[2]}]"
        print(f"  {display}{grid}")
        target = save_cell(image, OUT / ident)
        if target is None:
            print("    the picture could not be fetched")
            gaps.append(f"{ident}  ({display})")
            missing += 1
            continue
        print(f"    -> {target.name}  ({target.stat().st_size // 1024} KB)")
        fetched += 1
        time.sleep(PAUSE)

    total = sum(f.stat().st_size for f in OUT.glob("*") if f.is_file())
    print(f"\n{fetched} fetched, {missing} without a result. "
          f"Folder is now {total / 1048576:.1f} MB.")
    if fetched:
        print("The next time the app starts, the placeholder icons are replaced.")
    if gaps:
        list_file = ROOT / "_dev" / "icons-missing.txt"
        list_file.write_text("\n".join(gaps) + "\n", encoding="utf-8")
        print(f"What is missing is listed in {list_file.name} - put it in by hand under")
        print(f"  {OUT}\\<id>.png")
    print("\nThe app crops the pictures to a circle when it displays them.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
