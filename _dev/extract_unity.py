"""Copy the game's pictures into data/ (from source, for development).

The app does the same by itself on the first start, into userdata/art/
(app/extract.py). This script writes to data/icons, data/boards and
data/ships instead; userdata/art wins when both exist. data/ art is never
committed - it belongs to the game (.gitignore).

Needs UnityPy:      py -3 -m pip install UnityPy
Run:                py -3 _dev\\extract_unity.py [path to the game folder]

Without a path the folder chosen in the app's settings (gear next to the
configuration) is used, else the Steam libraries are searched.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import extract, gamedir, storage  # noqa: E402


def main() -> int:
    if not extract.available():
        print("\n  UnityPy is missing.  py -3 -m pip install UnityPy\n")
        return 1
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    root = gamedir.game_root(arg) if arg else \
        gamedir.find(storage.load_app_settings().get("game_dir"))
    if root is None:
        print("\n  The game folder was not found. Pass it as an argument, e.g."
              '\n  py -3 _dev\\extract_unity.py "D:\\Steam\\steamapps\\common\\Spirit Island"\n')
        return 1
    print(f"  Game: {root}")
    got = extract.extract_all(root / gamedir.DATA, ROOT / "data",
                              ROOT / "data" / "content.json", progress=print)
    print(f"\n  {got['portraits']} portraits, {got['boards']} boards, "
          f"{'a' if got['ship'] else 'no'} ship written to data/")
    print("  Delete userdata/iconcache so the app rebuilds its thumbnails.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
