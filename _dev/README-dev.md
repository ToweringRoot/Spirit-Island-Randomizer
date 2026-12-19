# Development

Everything in this folder belongs to building and checking, not to the app itself.

## Setup

    py -3 -m pip install -r _dev/requirements.txt

## Running from source

    py -3 app/main.py

or double-click `Start.bat` in the project root - that picks up the exe if it
exists and falls back to Python otherwise.

## Building the exe

    _dev\build.bat

PyInstaller in `--onedir` mode. Result:
`dist/SpiritIslandRandomizer/SpiritIslandRandomizer.exe`.
`Start.bat` in the root finds it on its own afterwards.

After the build, `build.py` writes a `_dev/build-report.txt` with the file size
and MD5 of the exe plus the total size of the folder - for comparison on updates.

## Tests

    py -3 _dev/test_engine.py

Tests the difficulty engine and the rolling without Qt. Runs even without
PySide6 installed, because `app/model.py` has no Qt dependency.

## Maintaining content

`data/content.json` - spirits, adversaries, scenarios, expansions, boards,
aspects. No code change needed.

After a build, `dist/SpiritIslandRandomizer/data/content.json` applies: that
copy takes precedence over the baked-in one, so new content can be added there
without rebuilding.

`"verified": false` marks an identifier that was only derived from the naming
scheme. The game silently ignores unknown identifiers.

## Version

`app/version.py` is the single place. Bump it on every change and add an entry
to `docs/CHANGELOG.md`.
