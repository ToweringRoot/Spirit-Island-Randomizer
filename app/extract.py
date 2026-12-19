"""Pull the pictures out of the user's own installed game.

Spirit Island Digital is a Unity game. Its art sits in Addressables bundles
under SpiritIsland_Data/StreamingAssets/aa/StandaloneWindows64 and in
SpiritIsland_Data/data.unity3d. The app ships without any of it - the art
belongs to the game - and copies what it shows from the game the user owns:

- one 512x512 round portrait per spirit and aspect (the spirit picker's),
  plus the small scenario banners,
- each adversary's flag (the 512x324 one from the adversary card), cut to a
  square around its emblem,
- the island boards, trimmed to the island,
- the ship from the main menu ("Ship3D").

The sprite names already are the launch identifiers ("LightningsSwiftStrike",
aspects "LightningsSwiftStrike_Wind"), so no mapping table is needed.

Nothing is written to the game folder - it is only read. No Qt in here: the
app runs this in a thread of its own.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

SIZE = 512                      # the round spirit and aspect portraits
SCENARIO_SIZE = (128, 118)      # the small scenario banners
FLAG_SIZE = (512, 324)          # the adversary card's flag
# Where the emblem sits, as a shift of the square from the flag's middle:
# the Swedish cross lies left of it, the mining hammer right.
FLAG_SHIFT = {"TheKingdomOfSweden": -32, "HabsburgMiningExpedition": 28}
# Raised when the extraction learns something new (1.1.1: the flags), so
# pictures copied by an older version are copied again.
EXTRACT_VERSION = 2
BOARD_W = 400                   # board pictures are scaled to this width
# Texture names in the *board2d bundles -> board id in the app. The thematic
# boards come in two paintings; the flat "-Balanced" one reads better small.
BOARDS = {f"Board{k}": k for k in "ABCDEFGH"}
BOARDS.update({f"{k}-Balanced": k for k in
               ("East", "West", "NorthEast", "NorthWest", "SouthEast", "SouthWest")})

Progress = Callable[[str], None]

errors: list[str] = []          # what went wrong, for userdata/fetch-error.txt


def available() -> bool:
    """UnityPy is there (always in the built app; from source: pip)."""
    try:
        import UnityPy  # noqa: F401, N813
    except ImportError:
        return False
    return True


def wanted_names(content_file: Path) -> tuple[set[str], set[str], set[str]]:
    """What content.json knows: portraits (spirits and aspects), scenarios,
    adversaries."""
    raw = json.loads(content_file.read_text(encoding="utf-8"))
    portraits = {s["id"] for s in raw["spirits"]}
    for a in raw.get("aspects", []):
        portraits.add(f'{a["spirit"]}_{a.get("launch", a["name"])}')
    scenarios = {s["id"] for s in raw.get("scenarios", []) if s.get("id")}
    adversaries = {a["id"] for a in raw.get("adversaries", [])}
    return portraits, scenarios, adversaries


def sources(data: Path) -> list[Path]:
    """Every file worth opening, biggest pool of art first."""
    found = sorted((data / "StreamingAssets" / "aa" / "StandaloneWindows64")
                   .glob("*.bundle"))
    single = data / "data.unity3d"
    if single.is_file():
        found.append(single)
    return found


def extract_portraits(data: Path, out: Path, content_file: Path,
                      progress: Progress | None = None) -> int:
    import UnityPy                                          # noqa: N813
    out.mkdir(parents=True, exist_ok=True)
    portraits, scenarios, flags = wanted_names(content_file)
    wanted = portraits | scenarios | flags
    seen: set[str] = set()
    files = sources(data)
    for k, src in enumerate(files, 1):
        if progress:
            progress(f"Portraits: file {k} of {len(files)}")
        try:
            env = UnityPy.load(str(src))
        except Exception as exc:                            # noqa: BLE001
            errors.append(f"{src.name}: {exc!r}")
            continue
        for obj in env.objects:
            if obj.type.name != "Sprite":
                continue
            try:
                d = obj.read()
                name = d.m_Name
                if name in seen or name not in wanted:
                    continue                                # UI art, not a picture
                size = (int(d.m_Rect.width), int(d.m_Rect.height))
                if name in portraits and size != (SIZE, SIZE):
                    continue
                if name in scenarios and size != SCENARIO_SIZE:
                    continue
                if name in flags:
                    if size != FLAG_SIZE:
                        continue                    # the small UI flags
                    _save_flag(d.image, name, out / f"{name}.png")
                    seen.add(name)
                    continue
                d.image.save(out / f"{name}.png")
                seen.add(name)
            except Exception as exc:                        # noqa: BLE001
                if not errors:                  # the first one in full
                    import traceback
                    errors.append(traceback.format_exc())
                elif len(errors) < 20:
                    errors.append(f"{src.name}: {exc!r}")
                continue
    return len(seen)


def _save_flag(img, name: str, path: Path) -> None:
    """A square as high as the flag, around its emblem."""
    w, h = img.size
    x = (w - h) // 2 + FLAG_SHIFT.get(name, 0)
    x = max(0, min(w - h, x))
    img.crop((x, 0, x + h, h)).save(path)


def extract_boards(data: Path, out: Path) -> int:
    """The island boards: big textures with a transparent sea around them."""
    import UnityPy                                          # noqa: N813
    out.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    folder = data / "StreamingAssets" / "aa" / "StandaloneWindows64"
    for src in sorted(folder.glob("*board2d*.bundle")):
        try:
            env = UnityPy.load(str(src))
        except Exception:                                   # noqa: BLE001
            continue
        for obj in env.objects:
            if obj.type.name != "Texture2D":
                continue
            try:
                d = obj.read()
                bid = BOARDS.get(d.m_Name)
                if not bid or bid in done:
                    continue
                img = d.image.convert("RGBA")
                box = img.getchannel("A").getbbox()
                if box:
                    img = img.crop(box)
                h = round(img.height * BOARD_W / img.width)
                img.resize((BOARD_W, h), 1).save(out / f"{bid}.png")
                done.add(bid)
            except Exception:                               # noqa: BLE001, S112
                continue
    return len(done)


def extract_ship(data: Path, out: Path) -> bool:
    """The ship from the main menu - the invaders' ship on the island."""
    import UnityPy                                          # noqa: N813
    single = data / "data.unity3d"
    if not single.is_file():
        return False
    try:
        env = UnityPy.load(str(single))
    except Exception:                                       # noqa: BLE001
        return False
    for obj in env.objects:
        if obj.type.name != "Sprite":
            continue
        try:
            d = obj.read()
            if d.m_Name != "Ship3D":
                continue
            img = d.image.convert("RGBA")
            box = img.getchannel("A").getbbox()
            if box:
                img = img.crop(box)
            out.mkdir(parents=True, exist_ok=True)
            img.save(out / "ship.png")
            return True
        except Exception:                                   # noqa: BLE001, S112
            continue
    return False


def extract_all(data: Path, out_root: Path, content_file: Path,
                progress: Progress | None = None) -> dict[str, int]:
    """Everything into out_root/icons, /boards, /ships. Returns the counts."""
    errors.clear()
    if progress:
        progress("Boards")
    boards = extract_boards(data, out_root / "boards")
    if progress:
        progress("Ship")
    ship = extract_ship(data, out_root / "ships")
    portraits = extract_portraits(data, out_root / "icons", content_file,
                                  progress)
    return {"portraits": portraits, "boards": boards, "ship": int(ship)}
