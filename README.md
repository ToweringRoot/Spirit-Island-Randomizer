# Spirit Island Randomizer

Rolls a random setup for **Spirit Island** on Steam (the digital edition by
Handelabra) and starts the game with it in one click: spirits and aspects,
boards, adversaries with their levels, scenario, extra board and the
one-board-apart archipelago, all within the difficulty range you choose.

## Download

Get `SpiritIslandRandomizer-<version>-windows.zip` from the
[Releases](../../releases) page, unzip it anywhere (a USB stick works too) and
run `SpiritIslandRandomizer.exe`. Nothing gets installed.

- **Windows** and **Spirit Island on Steam** are needed. The game is started
  through Steam's `steam://` link.
- **First start:** the app looks for your Spirit Island installation and
  copies the spirit portraits, the board pictures and the ship from it
  (a few seconds, only once). The game is only read, never changed. If the
  game is not found, the app uses its own drawn icons; choose the folder later
  under the gear › *fetch pictures*.
- Settings, profiles and the last rolls stay in the `userdata` folder next to
  the exe. Delete it to start afresh.

## From source

```
py -3 -m pip install -r _dev/requirements.txt
Start.bat                        (or: py -3 app/main.py)
```

`_dev/test_engine.py` runs the tests; `_dev/build.py` builds the portable app
and the release zip into `dist/`.

## Releasing

Push a version tag; GitHub Actions builds the zip on Windows and attaches it
to a new release:

```
git tag v1.0.0
git push origin v1.0.0
```

The version lives in `app/version.py`, the changes in `docs/CHANGELOG.md`.

## Note

A fan project, not affiliated with Greater Than Games or Handelabra Games.
Spirit Island is a trademark of Greater Than Games, LLC. This repository holds
no art from the game: the pictures are copied from your own installation on
your own computer.
