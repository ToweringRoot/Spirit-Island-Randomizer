# Spirit Island Randomizer

**Tired of playing the same setup?**
Want *your* spirit every game, but never *that* one? Itching to see what
England does to a random trio of spirits?

Set your rules, hit **Roll**, and the Randomizer throws together a new
Spirit Island game – spirits, aspects, boards, adversaries, scenario – and
starts it on Steam with one click.

![Set your rules, roll, launch in Steam](docs/images/demo.gif)

## Start

1. Download the zip from [Releases](https://github.com/ToweringRoot/Spirit-Island-Randomizer/releases), unzip, run `SpiritIslandRandomizer.exe`.
2. Windows warning *"Windows protected your PC"*: **More info › Run anyway**.
3. First start: the app copies the pictures from your installed game (a few seconds; again after updates).

Needs Windows and Spirit Island on Steam.

## The window

![The app after a roll](docs/images/overview.png)

| | |
|---|---|
| **1** Configuration | save and load your choices |
| **2** Difficulty | only setups inside this range |
| **3** Players | number of spirits, extra board, board apart |
| **4** Events | event cards on/off |
| **5** Expansions | what you own – the rest fades out and never comes up |
| **6** Spirit pool | which spirits and aspects may be drawn |
| **7** Map | which boards may be used |
| **8** Adversaries | first and second adversary |
| **9** Scenarios | which scenarios may come up (+ difficulty) |
| **10** Result | the rolled setup |
| **11** Launch / Roll | start the game, or roll again |
| **12** Island | show the island as the game builds it |

## Spirits

![The spirit pool](docs/images/pool.png)

**required** – always · **allowed** – maybe · **blocked** – never.
An aspect counts as its own version of the spirit.
Hold the mouse button and sweep over the boxes to tick many at once.

## Extra board and board apart

![Players and boards](docs/images/header.png)

Both need Jagged Earth.

## Roll and launch

![The rolled spirits](docs/images/band_left.png)

![Adversary, difficulty and the buttons](docs/images/band_right.png)

Close the game before launching – a running game ignores the new setup.

## Island

![The unfolded island](docs/images/island.png)

## Example

3 players · *Finder of Paths Unseen* required · difficulty 4–12 ·
**Roll a setup** · **Launch in Steam**. That is the setup in the pictures above.

## Settings

![Settings](docs/images/settings.png)

Your settings are in the `userdata` folder next to the exe; delete it to start afresh.

## From source

```
py -3 -m pip install -r _dev/requirements.txt
py -3 app/main.py
```

Tests: `_dev/test_engine.py` · Build: `_dev/build.py` · Release: push a tag like `v1.0.0`.

---

Fan project, not affiliated with Greater Than Games or Handelabra Games.
Spirit Island is a trademark of Greater Than Games, LLC. No game art in this
repository; the app copies it from your own installation.
