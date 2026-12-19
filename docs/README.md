# Spirit Island Randomizer

Rolls games for **Spirit Island Digital** on Steam out of your own spirit pool
and launches them with one click.

## Starting it

Windows: double click `Start.bat`.
macOS and Linux: double click `Start.command` (on macOS, the first time you may
need right click → Open, or `chmod +x Start.command` once in Terminal).

That is the only file you need here – it takes the built executable if there is
one, and otherwise Python.

Without a built executable you need Python 3 with PySide6:

    py -3 -m pip install -r _dev/requirements.txt      # Windows
    python3 -m pip install -r _dev/requirements.txt    # macOS / Linux

A standalone executable is built with `_dev\build.bat`.

## How it works

Handelabra, the developer of the digital version, offers a
[launch URL interface](https://www.handelabra.com/spirit-island-launch-url-specification):
a complete setup can be handed to the game as a URL. The app builds that URL
and passes it to the operating system – Steam starts the game fully configured.

Steam should be closed. If the game is already running it discards the URL,
per the specification.

**The install folder does not matter.** `steam://` is a protocol the Steam
client registers with the operating system; nothing here looks for a Steam
directory. The app itself is just as location-independent: every path is
derived at runtime from where the app sits, so the folder can be unpacked
anywhere, renamed, or carried on a stick.

**The game folder** is only needed for pulling pictures out of the game files
(see Icons). The ⚙ button next to the configuration list shows the folder the
app found and lets you choose another: the folder that holds
`SpiritIsland_Data`, usually `<Steam library>\steamapps\common\Spirit Island`
(in Steam: right-click the game › Manage › Browse local files). It is found
through the registry and Steam's `libraryfolders.vdf`, on any drive.

## Controls

The window has two halves: the spirit gallery on the left, everything you set
on the right.

**Spirit pool** – one row per spirit: the portrait from the game, the name,
and three boxes on the right.

| Column | Meaning |
|---|---|
| required | must be in every game |
| allowed | may be drawn |
| blocked | never comes up |

The three buttons above the list set every row at once; the boxes in the
column heading do the same for their own column. A blocked spirit stays in
place, struck through - the list never reshuffles while you work through it.

There are never more required spirits than players. The app remembers the
order you marked them in: going down from three players to two releases the
spirit marked last back to allowed.
In the result they take the first seats, from the left in the same order;
the drawn spirits follow. With every seat taken, a click on another spirit's "required"
box swaps: the spirit marked last goes back to allowed.

**Aspects** sit indented under their spirit and carry three boxes of their
own. In the game an aspect is
a separate version of the spirit, not an extra option, and it is drawn
accordingly: Wind can end up in the game even though Lightning's Swift Strike
itself is blocked. Per game each spirit appears in one version only, and a
required aspect pulls in its spirit.

The counter in the title says how many spirits are drawable in total, aspects
included. If that is fewer than the player count, a warning appears.

**Scenarios** are the tags below the list, each with its own banner from
the game. The first tag, "no scenario", is a choice like the others: tick it
and the draw may land on it. Nothing ticked at all still means never a
scenario – nothing ticked means never a
scenario. The number is the difficulty contribution.

**Difficulty** is a slider with two handles: you set a window, not a level.
The app adds up every adversary combination that fits into it and says how
many that is. The arithmetic:

    difficulty = adversary + scenario + map + extra board

With two adversaries the harder one counts in full, the other at 60 %. The
extra board costs 2, 3 or 4 depending on the base value.

**Boards** are the lettered squares. The three buttons set A–F, A–H or the
thematic map; each group also has its own mark-all box. A–D are the oldest
boards, E–H came with later expansions. Thematic boards add +1 difficulty.

**Mark all / unmark all** – above or beside every block of marks sits a small
box. Ticking it sets everything below at once, unticking does the opposite,
and the box shows filled, empty or half filled depending on what is below it.

**Adversaries** – three states as well, but separately for slot 1 and slot 2.
So England can be nailed down as the first opponent and Sweden ruled out as
the second. A required opponent displaces the allowed ones in its column.
There is no separate switch for a second adversary: mark nothing in the second
column and every game has one opponent. "allow level 0" sits in the same
box – it lets the base rules of an adversary count without a level.

**Power Progression** (above the gallery) – a game variant: instead of
choosing from drawn cards each turn, every spirit gets its predefined sequence
of power cards. Takes decisions away, makes games comparable and helps while
learning an unfamiliar spirit. **Events** have a small group of their own in
the header, next to the players.

**The window** has three parts and is laid out for a full-HD screen (at
least 1800 px wide). On top a band with configuration, difficulty, players
(1–6),
expansions and events. In the middle the spirit pool on the left, in two
columns that scroll together (a spirit always stays with its aspects), and on
the right the map - every board as the game paints it, balanced and thematic
in one grid - and below it the adversaries ("as first" and "as second" on two
tinted stripes) next to the scenarios (one column of tags).

**The result band** runs across the foot of the window. One upright card per
spirit: portrait and board side by side, the name below (the aspect in
brackets, a required spirit in brown). An extra board gets a dashed card of
its own. Then the adversaries (1st and 2nd side by side, each with its own
level) above the scenario, the difficulty large, and
on the right "Launch in Steam", below it the history arrows and "Roll a
setup". URL and shortcut are the two small icons in the top right corner.
A spirit marked required shows at once, in its seat on a pale card with a
question mark for the board, and a seat added since the roll shows empty;
"Launch in Steam" waits for the next roll in both cases.
The triangle on the left folds the band to a single line.

**The last five rolls** are kept. The two arrows in the result band step back
and forth through them, the counter between them says where you are. Going
back rolls nothing again - the earlier setup comes back on screen with its own
launch button. They live in `userdata/history.json`, so the app opens with the
last roll still there.

**Configurations** – any number of named profiles in `userdata/profiles.json`.
The field opens a panel: the saved configurations on top (picking one loads
it at once; drag them by the grip into any order), below it, set apart, the
field and "save" for a new one. The app opens with the configuration picked
last time. As soon as the settings differ from it, the second line shows
"changed" and "update ‘name’". The "⋯" button holds update, delete, "reset"
(shipping state, saved configurations stay) and export/import of a JSON
file for passing around.

## Icons

**The app's own icons** - the seal for the app and its windows, the small
signs in front of the headings - are drawn in code (`app/ui/seal.py`);
`data/app.ico` is the seal for the exe.

The app ships no images – the illustrations belong to Greater Than Games.
Where a file is missing it draws the icon itself: a circle with a gradient and a monogram,
the colour derived stably from the identifier. Adversaries get warmer tones
and a second, inner ring.

**Boards** come from `data/boards/<Id>.png` (A–H, East, West, NorthEast, …),
pulled out of the game by `_dev\extract_unity.bat` like the portraits. Without
them the app draws a small island symbol instead.

**Your own images win.** If `data/icons/<Id>.png` exists (also .jpg or .webp)
it is used, cropped to a circle. The Id is in `data/content.json`.

You can drop in a complete spirit panel without cropping it first: the app
notices the landscape format and takes the square from the upper left area
where the illustration sits – not the middle with the rules text. Square
images are taken centred, shifted slightly upwards.

On first display the app writes a 256 px square per image into
`userdata/iconcache` and loads only that afterwards. Large originals slow the
start down the very first time only. The folder can be deleted at any time, it
rebuilds itself.

`_dev\extract_unity.bat` takes the pictures out of the installed game. Spirit
Island Digital is a Unity game, and among its sprites there is one 512x512
round portrait per spirit and per aspect – the picture the game itself shows
in the spirit picker. The sprite names are the launch identifiers
(`LightningsSwiftStrike`, `LightningsSwiftStrike_Wind`), so the files land
under the right name on their own. The script takes the folder as an
argument, else the one from the settings (⚙), else searches the Steam
libraries; reads only, and needs
UnityPy (it installs it if missing).

Two spirits and seven aspects have no picture in the game – the same entries
whose identifiers were never confirmed. That is a good sign they are not in
the digital version yet.

The eight adversary icons are the flag from the adversary card, cropped square
out of screenshots.

`_dev\fetch_icons.bat` is the older route: it fetches images from the open Tabletop
Simulator mod ([spirit-island/spirit-island-mod](https://github.com/spirit-island/spirit-island-mod)):
it lists the official name per object along with an image address, and the
images sit on Steam's content CDN. One run downloads the mod archive once and
after that only the missing images.

The spirit panels are stored there as a grid inside shared atlas images. The
script loads each atlas once, cuts out the right cell and saves it at 900 px
at most. Files over 3 MB in the icon folder are left over from an earlier run
and get replaced.

The Spirit Island wiki is no longer queried – its bot protection answers
scripts with `403 Forbidden`, even with browser headers.

**Element dots, optional:** add a field `"elements": ["fire", "air"]` to a
spirit and the app draws those colours as small dots along the bottom edge of
the icon. Known values: sun, moon, fire, air, water, earth, plant, animal.
Without the field nothing happens; no element data ships with the app, because
I have no sourced reference for it.

## Where things live

    Start.bat              the starter on Windows
    Start.command          the starter on macOS and Linux
    app/                   program code
    data/content.json      spirits, adversaries, scenarios, boards, aspects
    data/icons/            optional images, <Id>.png
    userdata/              your profiles and settings (portable)
    userdata/shortcuts/    saved link files
    docs/                  this file and the changelog
    _dev/                  build tools and tests

Nothing is written to `%APPDATA%`, `~/Library` or the registry. The whole
folder can be copied to a stick.

The one exception: if the app folder itself cannot be written to – an app
bundle in /Applications, a read-only share – user data falls back to the usual
per-user location of the system, so the app still starts.

## Adding new content

Edit `data/content.json` – no code changes needed. After a build,
`dist/SpiritIslandRandomizer/data/content.json` takes precedence, so content
can be added there without rebuilding.

`"hidden": true` on an entry takes it out of the app without deleting it.
Removing the field or setting it to false brings it back.

## Does it run on a Mac?

The code does, and so does the launch mechanism: `app/launcher.py` hands the
URL to `open` on macOS and to `xdg-open` on Linux, exactly as it uses the
Windows shell on Windows. Qt and PySide6 are cross-platform.

Two things are worth knowing:

- An executable built with PyInstaller only runs on the system it was built
  on. The Windows build in `dist/` is of no use on a Mac – there you run it
  from source via `Start.command`, or build a `.app` on a Mac.
- The game itself has to be installed through Steam on that machine. Which
  folder it sits in does not matter, see above.

**Netlify cannot host this.** Netlify serves static web pages; this is a
desktop program with a Qt interface and it needs Python on the machine it runs
on. What you can put on Netlify is the folder as a download (a zip), together
with the two notes above. A browser version would have to go back to the
`steam://` link in a web page – that was version 1.x, and Firefox blocks the
protocol handover unless the link is clicked manually.

## Limits, named honestly

The identifiers and the difficulty tables come from the source of
[Steve Ballantine's randomizer](https://github.com/SteveBallantine/spirit-island-randomiser),
because Handelabra's canonical list sits in a Google Sheet that could not be
read. **Not checked against the rulebook.** If a number looks wrong to you:
`data/content.json`, section `adversaries`, the seven values are level 0 to 6.

**The identifiers are no longer guesswork.** The sprite names in the game's
own asset bundles are exactly the launch identifiers, aspects included
(`LightningsSwiftStrike_Wind`), so the former asterisk marks are gone.

Three spirits are set to `hidden` in `data/content.json`: Covets Gleaming
Shards of Earth, Hearth-Vigil and Spreading Rot Renews the Earth. Remove the
flag to bring one back.

The combined-adversary arithmetic (60 %) and the extra board costs are
Ballantine's implementation, not a sourced official rule.
