# Changelog

*From 3.0.1 on this file is in English throughout – the older entries have
been translated as well.*

## 1.2.0 - 2026-12-20

- Expansions really switch content off now. Until now they were only passed
  on to the game, so a spirit of an expansion that is off could still be
  rolled. Every spirit, aspect, adversary, scenario and board in
  content.json names its expansion ("expansion"); with that expansion off
  it fades out, cannot be changed and never comes up. Its state is kept
  for when the expansion comes back. Checked against the digital DLCs:
  Branch & Claw, Jagged Earth, Promo Pack 1 (Flame), Promo Pack 2
  (Feather), Horizons, Nature Incarnate.
- Board F comes with Jagged Earth and with Horizons (G, H only Horizons,
  E and the thematic SE/SW only Jagged Earth). An aspect also needs its
  spirit's expansion (Hostility: Nature Incarnate and Branch & Claw).
- Without Jagged Earth: no extra board, no board apart, no second
  adversary, at most 4 spirits. Without Branch & Claw and Jagged Earth:
  no events.
- Counts, required seats and the roll all go by what is in play; a
  required spirit of an expansion that is off takes no seat.

## 1.1.1 - 2026-12-19

- The adversaries' flags now come from the game too (the flag of the
  adversary card, cut square around its emblem). Until now they were only in
  the development copy, so a downloaded app showed drawn monograms.
- Pictures copied by an older version are copied again on the next start.

## 1.1.0 - 2026-12-19

- The window adapts to its size, live while it is resized (mockup 47):
  - **Small** (below 1840 px wide - 1366 × 768, or 1920 × 1080 laptops at
    125 %): spirit pool in one column; the top band is tighter (Players
    boxes captioned R / a / b, "Promo Pack 2" with the full name in the
    tooltip); lower map tiles, narrower adversary names; result band
    176 px. With many players the cards show the portrait only and the
    board as "board F" underneath. While the island is open the band folds
    to one line, so the island gets the height.
  - **Large** (from 2300 px, QHD): Launch and Roll stop at 380 px; the
    room goes to the spirits - pool in three columns, cards up to 270 px;
    adversary and scenario written out ("1st adversary", "level 4 of 6 ·
    difficulty 7", "no second adversary", "+3 difficulty"). Map,
    adversaries and scenarios stay at the top without a gap.
- The smallest window is 1360 × 680 (was 1840 × 880).
- The open island grows with the window (was capped at 940 × 660);
  portraits and ships scale with it.

## 1.0.13 - 2026-12-19

- Top band: the difficulty scale is wider (334 px instead of 300), the six
  player buttons sit a little further right; the expansions take a little
  less gap. The smallest window is 1840 px wide now (was 1800), so the band
  never overlaps.

## 1.0.12 - 2026-12-19

- The difficulty scale reaches 28, the hardest game there is (two
  adversaries at their top levels, the hardest scenario, thematic boards,
  extra board and a board apart); it stopped at 20.

## 1.0.11 - 2026-12-19

- The difficulty scale starts at 1, the easiest game there is (adversary
  at level 0, no scenario, balanced boards); it used to start at -2.

## 1.0.10 - 2026-12-19

- Sweeping down the required column: with every seat taken, the oldest
  mark makes way (a click still swaps out the one marked last). So the
  golden boxes follow the hand - with 3 players the last three spirits
  swept. Aspects of one spirit still share its single seat.

## 1.0.9 - 2026-12-19

- No tooltips while the mouse button is held: sweeping over the boxes made
  each one flash its tooltip ("Blocked - never drawn" …) as a little window.

## 1.0.8 - 2026-12-19

- Never more golden boxes than players: a spirit and its aspects share one
  seat, so marking an aspect required sets the plain spirit (and any other
  aspect of it) back to allowed, and the other way round. With every seat
  taken, the entry marked last steps back as before - also while sweeping
  down the required column.

## 1.0.7 - 2026-12-19

- A ticked box no longer sends out a ring: it dips to about 80 % and comes
  back, like a pressed key (mockup 45b, "soft press"), by click or sweep.

## 1.0.6 - 2026-12-19

- A spirit has one required aspect at most: marking another aspect of the
  same spirit as required sets the first one back to allowed. A sweep over
  the required column could mark several (e.g. Madness and Reach), and
  only the first counted.

## 1.0.5 - 2026-12-19

- Sweeping over the boxes is no longer tied to one column: hold the left
  button and every required / allowed / blocked box the pointer passes is
  ticked. The sweep may start on a box or next to it (not on sliders,
  scroll bars, lists or text fields).
- A ticked box answers with a small ring that swells and fades, by click
  or by sweep.

## 1.0.4 - 2026-12-19

- Press on a required / allowed / blocked box and drag up or down: every
  box of that column the pointer passes gets ticked too (spirits, aspects,
  adversaries). The pointer is followed in its own column only.

## 1.0.3 - 2026-12-19

- The corners and outline of each board picture are measured once and kept
  in userdata/art/board-geometry.json; later starts read them from there
  (measured again only when a picture changes). The traced seam edges on
  the band look at the outline only, too. Window built in about 0.3 s
  instead of 1.5 s.

## 1.0.2 - 2026-12-19

- First start without the game found: a window says so ("Spirit Island was
  not found") and offers "Choose game folder…"; picked, the pictures are
  copied right away. "Not now" keeps the drawn icons. Shown once; the gear
  › fetch pictures works any time.

## 1.0.1 - 2026-12-19

- "reset to the shipping state" also empties the band: no rolled setup, no
  roll history, the island closed. The shipping state is 1 player and no
  scenario ticked (none ticked = play without a scenario).
- Faster start: finding the corners of the board pictures for the island
  scanned every pixel; it now looks at the outline only (window built in
  about a third of the time).
- The game's pictures are copied again by themselves after an update of
  the app (new spirits) or of the game (new art), not only on the first
  start.

## 1.0.0 - 2026-12-16

First public release. The numbering starts afresh; the development builds
before it (up to 3.16.3) are listed below.

- No more little white windows flashing up while the app starts: the
  aspect lists of the spirit pool were shown before they had a parent and
  briefly became windows of their own. Building the window takes about
  half as long now.
- The island button on the band follows the adversary block and the
  controls as the band's layout settles, so it no longer sits off its
  place before the first roll.
- The app ships without the game's art. On the first start it finds the
  Spirit Island installation and copies the spirit portraits, board
  pictures and the ship from it, with a small progress window (a few
  seconds, once). Settings (gear) has a "fetch pictures" button to do it
  again. The pictures go to userdata/art; any error to
  userdata/fetch-error.txt.
- Portable release: _dev/build.py builds the app folder and
  SpiritIslandRandomizer-<version>-windows.zip (no userdata, no game art,
  UnityPy bundled for the pictures). A GitHub Actions workflow builds the
  zip on Windows for every version tag and attaches it to the release.
- README, .gitignore (userdata, game art, build output stay out of the
  repository) and _dev/requirements.txt.
- Boards A-H are on by default (were A-F).

---

# Development builds

## 3.16.3 - 2026-12-16

- The unfolded island is turned like the game's new-game screen, checked
  against twelve game screenshots: the first board (first player's) lies
  upright, ocean to the left. With a board apart, that board lies upright
  instead and the island turns to face it - unless it faces the first
  board of an island of two or more boards.
- No ship anchors in the strait any more: the two coasts that face each
  other across it stay free. With a single board plus the board apart,
  the ships lie off the far sides.

## 3.16.2 - 2026-12-16

- The unfolded island (and its miniature on the button) is turned the way
  the game shows it on the new-game screen: the second board of the first
  joined pair lies upright, ocean to the left. Compared with a game
  screenshot (7 boards, G apart) the shapes now match.

## 3.16.1 - 2026-12-16

- The board apart touches nothing on the unfolded island: if one of its
  corners came near another board, it is pushed further out to sea until
  a strait lies between it and every other board.

## 3.16.0 - 2026-12-16

One board apart (mockup 44, A1).

- **Extra board and one board apart, three columns each** in PLAYERS:
  R (every roll) / allowed (the dice decide) / blocked (never). Both start
  blocked; an old "extra board" tick becomes R.
- **One board apart:** one board lies apart as its own island, across the
  sea - a spirit's board or the extra board, by chance; never two boards
  without a spirit. The launch URL then carries the whole `layout`: the
  others joined as the game joins them, the one apart ocean side to ocean
  side ("F3:D3", the game's archipelago - needs Jagged Earth) with the
  coast that looks furthest out to sea. Difficulty +1 (the game's
  ArchipelagoDifficultyAdjustment). Not with the Great River or thematic
  boards; R with a single board is an error.
- If the dice pick an extra board / a board apart that leaves no
  adversary combination in the window, the other choice is tried.
- The unfolded island shows the board apart across a strait; its card in
  the band carries an APART mark.

## 3.15.7 - 2026-12-16

- Relentless Gaze of the Sun is hidden - not in the game yet. It stays in
  data/content.json ("hidden": true); removing that line shows it again.

## 3.15.6 - 2026-12-16

- Fixed: with 5 or more boards the last spirits on the unfolded island
  stayed pale - their fade-in ran past the end of the opening. The steps
  between them now shrink so the last one is in place with the island.

## 3.15.5 - 2026-12-15

- **As many ships as the level.** Every adversary sends as many ships as
  its level, at least one (England 6 + Sweden 2 = 8 ships); without an
  adversary one plain ship comes. They spread over the boards' coasts;
  where many share a coast they lie in rows, and crowded fleets sail in
  smaller ships so all stay in sight. Ship size no longer depends on level.
- The arms sit in the middle of the banner (centred cut of the flag).

## 3.15.4 - 2026-12-15

- Two adversaries always send two ships, even to a single board: every
  adversary has at least one ship under its banner. Ships that share a
  coast lie side by side along it.

## 3.15.3 - 2026-12-15

- A new roll while the island is open sends the ships out to sea again;
  they come in anew under the new adversary's banner. Other refreshes
  (extra board, required spirits) leave them at anchor.

## 3.15.2 - 2026-12-15

- **The game's own ship.** The invaders now sail in as the ship from the
  game's main menu - sprite "Ship3D" from data.unity3d, saved as
  data/ships/ship.png; `_dev/extract_unity.py` writes it too. The drawn ship
  only stands in when that picture is missing.
- The adversary's arms fly as an opaque banner at the main masthead - no
  more see-through tint on the sails. Without an adversary: no banner.
- Ships off a southern coast keep clear of the land and never sink below
  the band.

## 3.15.1 - 2026-12-15

- Ships drawn in the manner of the game's: white rounded sails bellying
  forward, a jib to the bowsprit, a long white hull, heavy dark outlines and
  grey shading strokes. The adversary shows as a faint tint in the sails and
  a banner at the masthead; without one the ships are plain white.
- At anchor the ships lie still - no more rocking once they have arrived
  (the redraw timer stops too).

## 3.15.0 - 2026-12-15

- **The invaders sail in.** Once the island has unfolded, one ship per board
  comes in from the open sea and stops off that board's coast. Its sails and
  the flag on the tallest mast show the adversary (two adversaries take
  turns from board to board); without an adversary the ships sail under
  plain white canvas and no flag. A higher level means a bigger ship with
  more masts (1 up to level 2, 2 up to level 4, then 3). The ships bob on
  the swell and fold away with the island.
- Fixed: the island (button and unfolded) was cut at its edges - the board
  art reaches past the rhombus the boards are joined by; the bounds now come
  from the painted silhouette.
- Adversary names no longer get cut in the band: they break at a word (or
  after a hyphen) onto a second line and step down a little in size if
  needed; "no 2nd" takes less room, so a single adversary has most of it.
- Expansions: the all/none box sits right of the heading, captioned "all".

## 3.14.1 - 2026-12-15

- The island button is always there, greyed out (an empty board outline)
  until a complete roll is on the band.
- The unfolded island shows only the island: no heading, no close mark, no
  hint - a click anywhere, the button or Esc still fold it away.

## 3.14.0 - 2026-12-15

The island, unfolded (mockup 43).

- **Island button on the result band.** A small tile with the rolled
  island in miniature sits on the band's top edge, right of the cards.
- **Pressed, the island unfolds** in the middle of the window: it grows out
  of the button, a sea spreads from the island outwards, and every spirit
  appears on its board - portrait with a golden ring when required, a tag
  with board letter, name and player number; the extra board gets a dashed
  tag. Everything above the band fades back; the band stays as it is.
- A click anywhere, the button again or Esc folds the island back into the
  button. A new roll while it is open updates it in place.
- No button without a complete roll, or with thematic boards (their map is
  printed). New module `app/ui/island.py`.

## 3.13.3 - 2026-12-15

- "block all" now blocks the aspects too while aspects are switched on.

## 3.13.2 - 2026-12-15

- Fixed: "clear required" left required aspects in place (the counter
  still showed one). It now sends aspects back to allowed as well.

## 3.13.1 - 2026-12-15

- **Each seam has its own colour.** The two edges that meet - one on each
  board - share a colour (red, blue, green, purple, ...), so it shows at a
  glance which board fits where. The tooltip names the colour too.
- `board_neighbours()` now gives (side, neighbour, seam) per edge.

## 3.13.0 - 2026-12-14

- **Joined edges on the board pictures.** In the result band every board
  traces, in red, the edges where the next board lies; the tooltip names
  the side and the neighbour ("bottom edge -> B (player 2)").
- The layout is the one the game builds when the launch URL carries no
  `layout` - read from the game itself (NewGameDataContainer.
  GetDefaultBoardLayout): boards join in URL order; 2 boards bottom to
  bottom, 3 a triangle, 4 a ring, 5-7 triangles with additions. The Great
  River lays them in a chain. Thematic boards keep their printed map and
  get no edges.
- `model.island_layout()` / `board_neighbours()`; sides as the launch URL
  counts them: 0 top, 1 right, 2 bottom, 3 ocean.

## 3.12.3 - 2026-12-14

- **Required cards stay still on the next roll.** A required spirit that
  was already on a rolled card no longer turns over or catches the shine;
  only new cards flip. A required spirit's first roll still animates.

## 3.12.2 - 2026-12-14

- **Required aspects count in the marking order.** Fewer players now send
  whatever was marked required last back to allowed - a spirit or an
  aspect - so its card leaves the band (before, 3 -> 2 players kept all
  three cards when one seat came from an aspect).
- Marking a required aspect when every seat is taken swaps out the entry
  marked last, the same way a spirit does.
- The band never shows more fixed seats than players; the hint counts
  seats, aspects included.

## 3.12.1 - 2026-12-14

- **A spirit brought in by a required aspect is golden too** in the result
  band and keeps its fixed seat (after the spirits marked required). Before
  a roll it shows on a pale card with the aspect's picture.

## 3.12.0 - 2026-12-14

Icons of its own (mockups 33, 35, 37).

- **App icon: the seal** - a clay disc with the spirit spiral and three
  pips. In the title bar, the taskbar (an app id of its own, so a run from
  source no longer shows Python's icon) and, via `data/app.ico`, on the
  built exe (`_dev/build.py` passes it to PyInstaller).
- **Every window carries its own sign on the seal**: Settings (gear),
  Delete (bin), Reset (turning arrow), Export, Import, game folder.
- **File dialogs are Qt's own** - the Windows one cannot carry an icon.
- **Every section heading has its small seal**: Configuration, Difficulty,
  Players, Events, Expansions, Spirit pool, Map, Adversaries, Scenarios,
  Spirits & boards, Adversary · Scenario. `seal.SECTION_STYLE = "line"`
  switches them to plain brown strokes (mockup 38).
- All icons are drawn in code (`app/ui/seal.py`), nothing from the game.

## 3.11.1 - 2026-12-14

- **The golden shine passes only after a roll** - once, when the cards lie
  face up - instead of every 4 s. Otherwise the gold stays still.

## 3.11.0 - 2026-12-14

- **Configurations in one panel** (mockup 40): the field opens a panel in
  the style of the other fields. Saved configurations on top with a grip -
  drag them into any order, the order is saved; a tick and "last used" mark
  the loaded one. Below, set apart: "name a new configuration" and save.
- **The last configuration comes back**: the app opens with the one picked
  last time (the settings themselves stay as they were left).
- **Second line of the header** is empty until the settings differ from the
  loaded configuration - then a dot, "changed" and "update ‘name’".
- **Faster motion**: die 0.56 s instead of 0.84 s, cards turn in 0.34 s
  (50 ms apart instead of 80), reels stop after 0.42 / 0.56 s.

## 3.10.0 - 2026-12-14

Motion and shine (mockup 41).

- **The die rolls**: "Roll a setup" shakes its die, flips it three times
  (the pips change) and lands it on a face with a small hop - about 0.85 s.
- **Cards turn over** after a roll: they lie face down (clay back with the
  spiral) and turn one after the other, 80 ms apart, in one smooth motion.
- **Difficulty on reels** like a slot machine: the digits roll directly in
  the card, the tens stop before the ones.
- **Required is golden**: the result card and the pool row get a golden
  gradient, a band of light passes every 4 s; the "required" box itself is
  gold.
- **"mark every blocked" is red** (light red when only some are blocked),
  like the boxes below it - pool and adversary headings.
- **Buttons lift**: Launch, Roll and save cast a growing shadow under the
  mouse and flatten when pressed; the big buttons' content sinks by 2 px.
- Only painting is animated - nothing moves the layout.

## 3.9.7 - 2026-12-12

- Only portraits and boards keep a fixed place on the cards; the text below
  them flows freely again, the aspect back in brackets right after the
  name (no line of its own).

## 3.9.6 - 2026-12-12

- **Portraits and boards no longer jump** between rolls. Every card in the
  result band follows one grid from the top: picture line, two name lines
  (three on narrow cards with six or seven seats), and a line of its own
  for the aspect. Before, the content was centred, so a name over two lines
  or an aspect moved the pictures up.

## 3.9.5 - 2026-12-12

- **Adversary card in two halves** (mockup 30): "1st" and "2nd" side by
  side on the same tinted stripes as in the adversary list, each with flag,
  name and its own level - no level can be read against the wrong
  adversary. Without a second one the right half stays dashed ("no 2nd").
  The block is 380 px wide instead of 250; replaces the overlapping flags
  of 3.9.4.

## 3.9.4 - 2026-12-12

- **Two adversaries: their flags overlap** in the result band, the leading
  one in front; the tooltip names both.

## 3.9.3 - 2026-12-12

- **"Required" is always clickable.** With as many required spirits as
  players the other boxes used to be locked (and looked no different). Now
  a click there swaps: the spirit marked last goes back to allowed, the new
  one becomes required; the status line says which.
- **Fewer players shrink the result band right away**: the cards on the
  right disappear (required spirits sit on the left and stay). Launch, URL
  and shortcut use exactly what the band shows; the extra board and the
  difficulty stay. Going back up shows the spirits again, empty cards
  beyond the roll.
- **Required spirits show in the band at once**, before the next roll: a
  spirit marked required that is not in the roll appears on a pale card in
  its fixed seat, with a question mark where its board will be. Launch
  waits until a roll has filled every seat (also for empty seats after
  adding players); the tooltip says so.

## 3.9.2 - 2026-12-12

- **Fixed: "required" boxes stayed locked after adding players.** Once the
  limit was reached, the other spirits' boxes were locked - and stayed
  locked when the player count went up. The lock now follows every change
  of the player count.
- **Empty cards for seats not rolled yet.** Adding players (or switching
  on the extra board) after a roll shows a dashed card per new seat in the
  result band - "player 3 · not rolled yet" - until the next roll.

## 3.9.1 - 2026-12-12

- **Header on one grid**: every group has a heading line and two control
  lines of 30 px, so headings, first and second lines run straight across
  the band. The "⋯" and ⚙ buttons are square and as tall as the list;
  "save" ends flush with them. The difficulty slider fits one line, the
  hint below it stays on one line (whole text in the tooltip).
- **Events have a small group of their own** next to the players.
- Messages about configurations ("saved", "deleted") go to the status
  line - the header keeps its height.

## 3.9.0 - 2026-12-12

- **Up to six players.** The header has buttons 1-6; six players with an
  extra board get seven boards (pick A-H, A-F holds only six). Older
  settings with a higher number are clamped to six.
- **The chosen player count is highlighted** - the buttons had no checked
  state before and all looked alike.

## 3.8.1 - 2026-12-12

- **Required spirits have fixed seats** in the result band (and in the
  game): they fill the cards from the left in the order they were marked;
  a spirit pulled in only by a required aspect follows them. The drawn
  spirits take the seats after them, in random order.

## 3.8.0 - 2026-12-12

Layout 27 from the mockups.

- **Spirit pool in two columns** that scroll together, each with its own
  heading; the split falls between two spirits, so aspects stay with their
  spirit. Box columns 44 px, names that do not fit end in "…" (whole in
  the tooltip).
- **Map with the game's own boards**: balanced and thematic in one grid of
  equal columns, H ends at the right edge. In a narrower window the pictures
  shrink, the letters stay.
- **Adversaries and scenarios side by side**; the scenarios in one column.
- **Result band of cards** (200 px): one upright card per spirit - portrait
  and board, name below - a dashed card for the extra board, adversary and
  scenario as two cards (scenario line also says whether events are on),
  the difficulty large, "Launch in Steam" large with history and "Roll a
  setup" below. Cards follow the width of the band. Folded, the buttons
  stand in one row.
- `_dev/extract_unity.py` also writes the boards to `data/boards`
  (trimmed to the island, 400 px wide).
- Minimum window size 1800 × 880.

## 3.7.0 - 2026-12-12

- **Required spirits remember the order they were marked in.** Going down
  to fewer players releases the spirits marked *last* back to allowed (it
  used to cut by list position). The status line names them. The order is
  kept in settings and configurations.
- **Settings (⚙ next to the configuration list)**: shows the game folder
  and lets you choose another. Launching needs no path at all - the game
  starts through Steam's `steam://` link. The folder is only read to pull
  pictures out of the game files. It is found in the Steam libraries
  (registry and `libraryfolders.vdf`, so any drive); only a folder chosen
  by hand is stored.
- `_dev/extract_unity.py` takes the folder from the settings when called
  without an argument.

## 3.6.1 - 2026-12-11

- **The result band keeps one height**, open and folded, whatever was
  rolled: room for four names and two caption lines is always reserved.
  Messages after launching, copying or saving a shortcut appear in the
  status line for a while instead of adding a line to the band; a failed
  roll shows its reason where the names stand.
- **History, "Roll a setup" and "Launch in Steam" are as tall as the
  portraits** (52 px). "Launch in Steam" grows into the free width up to
  380 px, the other two keep their size.

## 3.6.0 - 2026-12-11

- **Every column of boxes lines up.** Aspect rows sat 8 px left of their
  spirit (the smaller picture pulled the boxes along), and the pool's
  heading sat 8 px left of both - a spacer gets no layout spacing after it.
  The adversary heading drifted by the width of the scroll bar. All three
  now share one lead-in and are checked by measuring the boxes.
- **Adversary rows have a fixed name column**, like the pool: the two
  stripes follow right after the name instead of at the far edge.
- **Adversary, scenario and difficulty have fixed places** in the result
  band. Portraits and names share one area of fixed width - the names follow
  the last portrait directly, a name too long for the area ends in "…" and
  stays whole in the tooltip. Free width gathers between the difficulty and
  the buttons.
- **The top band is two lines high** instead of three. Update, delete,
  reset, export and import sit behind the "⋯" button next to the list;
  events moved next to the extra board; expansions run in two lines.
- **Less empty paper**: the pool is exactly as wide as its rows, rows are
  36 px instead of 42, sections and band have tighter margins, map and
  adversary sections are as tall as their content, scenarios show all their
  rows when there is room (at least three), board tiles and scenario tags
  are narrower (four columns).
- **Aspects are on by default.**
- **No example configuration any more.** It is no longer created on the
  first start.
- The smallest window is now 1360 x 820.

## 3.5.0 - 2026-12-11

The window is rebuilt after mockup 18 of the layout canvas. Every function is
where it was in spirit; only the arrangement changed.

- **A band across the top** holds what is set once per evening:
  configuration, the difficulty window, players with the extra board,
  expansions and events. The configuration's update / delete / reset /
  export / import sit in one quiet line under the list, so the list gets the
  full width for its names.
- **Expansions are set in columns** under their all/none box instead of being
  run together in a row.
- **The spirit pool is narrower** (name column 262 px instead of 320, box
  columns 50 instead of 56) and takes the left half of the window.
- **Map, adversaries and scenarios are three framed sections** on the right,
  never wider than 760 px, so names and boxes stay close together.
- **Every board has a small island symbol** next to its letter - the game
  has no board pictures to extract, so it is drawn.
- **"As first" and "as second" sit on two tinted stripes** with air between
  them; the R / a / b captions are in the stripe's heading.
  "allow level 0" moved up into the section's heading line.
- **Scenarios are compact tags in three columns** with a fixed height of
  three rows; the rest scrolls.
- **The result band is a grid.** One line of headings (spirits, adversary,
  scenario, difficulty). Below it, on one centre line: the rolled spirits as
  overlapping portraits, their names, adversary and scenario as round
  pictures, the difficulty as a large number, and on the right the history
  (back · n/m · forward), "Roll a setup" with a dice symbol and "Launch in
  Steam". Under each portrait its board, as island symbol with letter; an
  extra board gets its own dashed place at the end of the stack.
- **URL and shortcut are small icon buttons** in the band's top right
  corner, out of the way of the main buttons.
- **The result band is lighter** than the window ground, and folds down to
  one line of summary plus the buttons.
- The smallest window is now 1280 x 840.

## 3.4.0 - 2026-12-11

- **The result is a bar across the foot of the window.** It used to sit at
  the bottom of the right-hand panel, as wide as that panel and no wider.
  Now it runs the full width, under both columns: the widest thing in the
  window, and the last thing before Steam.
- **The roll is shown as tiles**, one per spirit plus one each for adversary
  and scenario, with the portrait at 52 px instead of 24 - a drawn aspect
  brings its own picture as before, and board, level and "required" sit
  under the name. With four players the tiles can be pushed sideways
  instead of being squeezed.
- **The bar folds away.** The triangle on the left closes the tiles; the top
  strip stays, with the roll in one line, the difficulty, both buttons and
  the history arrows - so rolling and launching work folded, too.
- **"Roll a setup" and "Launch in Steam" moved up into that strip**, where
  they are always in the same place, whatever has been rolled.
- Messages ("Saved:", "Not possible") take no room while there is nothing to
  say, so the bar is never taller than what it shows.

## 3.3.0 – 2026-12-10

- **"no scenario" is a choice of its own.** It used to be the absence of a
  choice: nothing ticked meant never a scenario. Now it is the first tag in
  the row, and ticking it puts it into the draw like any other - so a game
  can come out without a scenario while the others stay possible. Nothing
  ticked still means never a scenario.
- **The scenario has its own line in the result**, with its own picture,
  instead of trailing behind the adversary where it was easy to miss.
- **A drawn aspect brings its own portrait** into the result; the spirit's
  own picture only stands in where the game has none.
- **The result rows read shorter**: the aspect is in brackets behind the
  name, "required" is a small marker on the right instead of shouting in
  capitals mid-sentence.
- **"Launch in Steam" outranks "Roll a setup" now.** Rolling is the step you
  repeat, launching is the one you are after - the sizes say so.
- **Aspects are always open.** The triangle stays, but folding them away only
  hid half the pool.

## 3.2.0 – 2026-11-11

- **The boxes sit next to the pictures now.** The name used to stretch across
  the whole window and push the three boxes against the far edge, so eye and
  hand had to travel the full width. The name column is fixed at 320 px and
  the boxes follow right after it; the column headings with their mark-all
  boxes use the same lead-in, so everything lines up.
- **Bigger portraits** in the list, 34 px instead of 26.
- **Scenarios have their picture.** The game has a small banner for each of
  the thirteen, 128x118, and `_dev/extract_unity.bat` now fetches those too -
  it knows two sizes, the square portraits and the scenario banners.
- **"hide blocked" is gone.** A list that reshuffles itself while you are
  clicking through it is worse than a few struck-through rows.

## 3.1.0 – 2026-11-11

- **The pool is a list again**, one row per spirit: portrait, name, and the
  three boxes for required / allowed / blocked lined up in a column of their
  own. The gallery looked good but reading it took longer - thirty-five names
  in a grid have no order the eye can follow, and the marks had nowhere to
  sit. The aspects are back where they belong: indented under their spirit,
  opened by the triangle, with three boxes of their own.
- **The last five rolls are kept.** Two small arrows in the result card step
  back and forth through them, and the counter in between says where you are.
  Going back rolls nothing again - the earlier setup simply comes back on
  screen, with its own launch button and URL.
- **They survive the restart.** The rolls land in `userdata/history.json`,
  and the app opens with the last one already on screen rather than an empty
  card.

## 3.0.3 – 2026-10-27

- **Scenarios get two buttons, "all" and "none", side by side.** The mark-all
  box fitted the columns of marks it was built for, but here it sat alone at
  the far end of a row of tags and read like a filter rather than an action.
- **Fixed: ticked tags and board squares had no fill.** A QWidget of one's own
  paints neither background nor border from a stylesheet until it carries
  `WA_StyledBackground`, so the two only differed by the colour of their text.

## 3.0.2 – 2026-10-27

- **Opens maximised.** The gallery lives off its width, so a half-size window
  wasted the point of it. Maximised rather than true fullscreen, so the title
  bar stays and the window can still be moved or shrunk.

## 3.0.1 – 2026-10-25

- **English everywhere, code included.** Interface, messages, tooltips, the
  starters, the dev scripts, this file and every comment and docstring. German
  identifiers were renamed along with them, so nothing is half-translated:
  `_galerie` is `_gallery`, `_quellbild` is `_source_pixmap`, `pflicht` is
  `forced`, and so on.
- **Fixed: saving a configuration crashed.** `on_profile_save` read a field
  called `txt_profile` while the line edit was built as `ed_name` - a leftover
  from the rewrite in 3.0.0, so "save" raised an AttributeError. Both names are
  `ed_name` now.
- `data/content.json`: the last German key `_quelle` became `_source`.

## 3.0.0 – 2026-10-25

Draft D built: gallery on the left, controls on the right, everything on
parchment.

- **The spirits are tiles now.** Every portrait from the game is a tile,
  72 px round. A click allows or blocks it, a right-click turns it into a
  requirement. The ring tells the state: green allowed, clay required, grey
  and pale blocked. Aspects stand as tiles of their own right next to their
  spirit – in italics and with the spirit's name underneath – because in the
  game they are versions in their own right and are drawn that way too.
- **Light parchment look.** Same place as before, only different values:
  `style.py` has eleven colours, everything else is derived from them. Clay
  for anything leading, green for "can be drawn", red for "never".
- **Difficulty as a slider with two handles.** Qt does not come with such a
  thing – `QSlider` has exactly one – so it is drawn by hand
  (`widgets.RangeSlider`): track, filled window, two handles, scale
  underneath. The handle nearer the click is the one that moves.
- **A fixed bar on the right** with configuration, difficulty, game, map,
  adversaries with both columns, and expansions. It scrolls when the window
  is short; the result card and the roll button stay at the bottom.
- **The result no longer slides open**, it simply sits there. In a narrow bar
  the drawer was only in the way.
- **Scenarios as tags**, boards as squares with letters, both with their
  mark-all boxes.
- Interface back in German, to match the rest of the controls.

## 2.12.1 – 2026-10-25

- **Start.bat rewritten without parenthesised blocks.** cmd.exe expands every
  variable inside `( ... )` while it reads the block, not while it runs it.
  That made `set "RC=%ERRORLEVEL%"` inside a block capture the wrong value,
  and it is the usual suspect when cmd suddenly complains about a command
  that is really half a word out of an `echo` line. Plain jump labels now, no
  brackets anywhere, ASCII only. Same for `_dev\extract_unity.bat`.
- **A second Python is tried before offering to install.** If `py -3` points
  at an interpreter without PySide6 but plain `python` has it, the app simply
  starts.

## 2.12.0 – 2026-10-25

Start time, properly this time. Two causes, both outside the app's own code.

- **Start.bat loaded Qt twice.** Before starting the app it ran
  `python -c "import PySide6"` to check the library was there - a second
  process pulling in the whole of Qt. On Windows, with a virus scanner going
  through those DLLs, that is the larger half of the wait. The check is gone;
  `main.py` reports a missing PySide6 itself with exit code 3, and only then
  does the starter offer to install it. Same for `Start.command`.
- **Icons are drawn after the window appears.** Seventy portraits cost about
  a second during the build, while nothing was on screen yet. The rows are
  now created empty and filled twelve at a time from the event loop. Window
  build is 0.35 s; the pictures trickle in over the next half second.
- **Mark all / unmark all now covers the aspects** as well, whether or not
  they are switched on - they sit in the same column.
- **The boxes have a fixed size**, so two next to each other cannot sit at
  different heights.

Still true: without a built exe, `Start.bat` runs from source and Python plus
Qt have to be loaded every time. `_dev\build.bat` is what removes that.

## 2.11.0 – 2026-10-25

- **Start is quick again.** The portraits from the game are small files, and
  writing a 256 px cache copy of each one cost a second on every cold start.
  Files under 600 KB are now loaded straight away; the cache stays for the
  large hand-dropped panels. Measured: window build 3.6 s to 0.9 s.
- **The mark-all boxes did nothing.** `clicked(bool)` connected straight to a
  signal's `emit` drops its argument in PySide
  ("apply_all(bool) needs 1 argument(s), 0 given"). Fixed, and a half-filled
  box now actually looks half-filled instead of full.
- **The boxes sit in their column now**, vertically centred and no longer cut
  off at the bottom edge.
- **No asterisks any more.** The sprite names out of the game are the launch
  identifiers, so every remaining entry is confirmed. Covets Gleaming Shards
  of Earth, Hearth-Vigil and Spreading Rot Renews the Earth are hidden; the
  last one has no art in the game at all.
- **Aspect icons are as big as spirit icons** (26 px).
- **Adversary icons are centred properly.** The flag sits at
  (1277,158)-(1506,303) in a 1920x1080 game window; the square now takes the
  full flag height and is centred on the emblem, which is off-centre in the
  Swedish cross and the mining hammer.
- **Layout moved along your lines:** the second-adversary switch is gone – a
  second opponent simply happens when something is marked in the second
  column; "allow level 0" moved into ADVERSARIES; Events sits next to the
  difficulty range; Power Progression sits in the spirit pool. The VARIANTS
  section is therefore empty and gone, the box is now just EXPANSIONS.
- **"hide blocked" no longer shifts the picture.** The scroll bar used to
  disappear with short lists, which moved every column against its heading;
  it is now always shown.

## 2.10.0 – 2026-10-25

- **Real pictures for every spirit and aspect, straight from the game.**
  Spirit Island Digital is a Unity game; its card art sits in Addressables
  bundles under `SpiritIsland_Data`. Among the sprites there is one 512x512
  round portrait per spirit and per aspect – the very picture the game shows
  in the spirit picker, with transparency. 61 of them are now in
  `data/icons/`.
- **The sprite names are the launch identifiers.** A portrait is called
  `LightningsSwiftStrike`, an aspect `LightningsSwiftStrike_Wind`, so no
  mapping table is needed – and `KeeperOfTheForbiddenWilds_SpreadingHostility`
  confirms the one odd aspect identifier.
- **Aspects have their own picture now**, not their spirit's. Where the game
  has none, the spirit's portrait still stands in (`icons.has_image`).
- **`_dev\extract_unity.bat`** repeats the extraction after a game update.
  It finds the game in the usual Steam locations or takes the folder as an
  argument, reads only, and writes only the names that `content.json` knows.
- **Two spirits and seven aspects have no picture in the game at all**:
  Covets Gleaming Shards of Earth, Spreading Rot Renews the Earth, and the
  aspects Sparking, Nourishing, Warrior, Intensify, Lair, Transforming,
  Enticing. They are the same entries whose identifiers were never confirmed –
  evidence that they are not in the digital version yet.

## 2.9.1 – 2026-10-25

- **Real adversary icons.** All eight now come from the game itself: the flag
  on the adversary card, cropped square from Matt's screenshots
  (133 px, the full height of the flag). They live in `data/icons/<Id>.png`
  like any other image, so the drawn placeholder only appears where no file
  exists.

## 2.9.0 – 2026-10-25

- **Everything the app says is now English.** Labels, tooltips, notes, error
  messages, the sample configuration and the texts in `data/content.json`.
  Code comments below the surface are still German; they change nothing that
  is visible.
- **Mark all / unmark all.** Every block of marks has a small box above it.
  Spirit pool and adversaries get one over *allowed* and over *blocked* (per
  column, and per slot for adversaries); scenarios, each board group and the
  expansions get a single one. The box shows filled, empty or half filled,
  depending on what the rows below it say. The *required* column has no box on
  purpose – a game has a limited number of slots, so "required for all" could
  never be applied.
- **Uniform row height (30 px).** Aspect rows sat tighter than spirit rows
  because their icon is smaller.
- **Entries can be hidden.** `"hidden": true` in `data/content.json` takes an
  entry out of the app without deleting it. Set for Wounded Waters Bleeding
  and for the aspects Nourishing, Warrior, Intensify, Lair, Sparking,
  Transforming and Enticing. 38 spirits and 24 aspects remain.
- **macOS and Linux.** `Start.command` is the counterpart to `Start.bat`.
  "save as shortcut" now writes the file type of the running system: `.url` on
  Windows, `.webloc` on macOS, `.desktop` on Linux. The shortcut folder is
  called `userdata/shortcuts`; an old `verknuepfungen` folder is renamed.
- **Read-only install folders.** If `userdata` cannot be written next to the
  app – an app bundle in /Applications, a shared drive – the app falls back to
  the per-user location of the system instead of refusing to start.

## 2.8.0 – 2026-10-25

The first successful image fetch had two catches: all the spirit files were
exactly the same size (19,419,092 bytes) and the program started sluggishly.
Both for the same reason.

- **Sprite sheets are cut apart.** In the mod the spirit panels are not there
  as single images but as a grid inside one shared image; a card points at its
  cell through `CardID` and `NumWidth`/`NumHeight`. Until now every spirit got
  the whole sheet – the same picture for all of them and double-digit
  megabytes per file. The sheet is now loaded once, the cell cut out and saved
  at no more than 900 px.
- **Leftovers are replaced.** Files over 3 MB come from the old run; the next
  pass deletes them and fetches them again.
- **Image cache.** The first time an image is shown, a 256 px square per image
  is written to `userdata/iconcache`, and after that only that is loaded.
  Measured with twelve 8 MB panels: first start 1.96 s, after that 0.24 s.
  Before, every file was decoded again at every icon size.
- **Aspects have an icon now** – their spirit's, in small. The mod has no
  artwork of its own for aspects; an aspect is a version of the same spirit.

## 2.7.0 – 2026-10-24

- **The crop now fits the spirit panel.** A panel is wide: the illustration
  top left, growth, presence and rules text on the right. So the centred crop
  used so far showed tables. For wide images (ratio over 1.3) the app cuts a
  square out of the top left area – side length 60 % of the height, centre at
  20 % width and 32 % height. Square or portrait images are still cropped
  centrally, only shifted slightly upwards.

## 2.6.2 – 2026-10-24

- The archive fetch ran into `404`. The script now asks GitHub for the default
  branch first and then works through nine address forms
  (codeload, /archive/, API tarball; master and main), each with a status
  line. If all of them fail, it says what to check.
- Ambiguous names are resolved: "Habsburg" matches Habsburg Monarchy *and*
  Habsburg Mining Expedition. The name that overshoots least wins; on a tie
  nothing is guessed.
- Dry run against a rebuilt archive with all 47 entries plus decoy objects:
  47 out of 47 matched correctly, no markers or overlays.

## 2.6.1 – 2026-10-24

- `fetch_icons.py` now takes the images from a different source: the open
  Tabletop Simulator mod (github.com/spirit-island/spirit-island-mod). It
  lists the official name of every object together with its image address; the
  images themselves sit on Steam's content CDN and can be fetched without
  signing in. The wiki, which turns scripts away with 403, is no longer asked.
- One pass downloads the mod archive once (~a few MB) and then fetches only
  the missing images, instead of making a separate request per entry.
- Matching goes by the official name, with two precautions: adversary pieces
  are often nicknamed just "L", and the name is then in the description
  ("Habsburg-Mining Lv 4"); and side pieces such as "England Build Overlay",
  markers or card backs are sorted behind the actual panel.

## 2.6.0 – 2026-10-24

The wiki cannot be downloaded – its bot protection turns away even the front
page. So better drawn icons instead of original artwork.

- **Gradient, highlight edge and ring** instead of a flat circle. The colour
  comes from a matched palette (12 natural tones for spirits, 6 warmer ones
  for adversaries) instead of freely out of the hash value – which keeps
  neighbouring icons distinguishable.
- **Adversaries can be told at a glance**: warmer, darker tones and a second,
  inner ring.
- **Unique monograms.** Before, "Breath of Darkness" and "Bringer of Dreams"
  both came out as BD. Now it is the first plus the last meaningful part of
  the name, and if that collides it keeps stepping aside until all 47
  abbreviations differ.
- **Optional element dots**: if a spirit in `data/content.json` has a field
  `"elements": ["fire", "air"]`, the app draws its colours as small dots along
  the bottom edge. Without the field nothing happens – I have no confirmed
  data for it, but it can be filled in by hand.

Real pictures still take precedence: if `data/icons/<Id>.png` is there, it is
used.

## 2.5.2 – 2026-10-24

- `fetch_icons.py` ran into nothing but `403 Forbidden`. The cause was the
  wiki's bot protection, not the page name: requests without a browser
  identifier are turned away. Now with a complete set of headers, a longer
  pause between requests and a second route over the normal wiki page
  (`og:image`), in case only `api.php` is blocked.
- Pre-check: if the wiki does not answer at all, the script stops right away
  instead of trying the same thing 47 times.
- Missing entries end up in `_dev/icons-fehlend.txt`.

## 2.5.1 – 2026-10-24

- `_dev/fetch_icons.bat` to double-click – fetches the images without having
  to open a command prompt.
- `fetch_icons.py` gives up faster: it follows wiki redirects, searches for
  the page when the display name does not match exactly, and if need be takes
  the best-fitting picture on the page. At the end it says what is missing.

## 2.5.0 – 2026-10-20

- **An aspect is a spirit version of its own, not an extra option.** It now
  enters the draw independently of the base spirit: if Lightning's Swift
  Strike is blocked but its aspect Wind is allowed, Wind can still be drawn.
  Per game each spirit still appears in one version only.
- **What is counted is what can really be drawn.** The heading says
  "X selectable" and counts in spirits that are reachable only through an
  aspect.
- **A warning right in the spirit pool** when fewer spirits are selectable
  than there are players – with the number that is missing. It also appears as
  soon as the player count is raised beyond the supply.
- Two required aspects of the same spirit are caught; a spirit can only have
  one version.

## 2.4.0 – 2026-10-20

- **Aspects now sit in the spirit pool**, as expandable sub-entries of their
  spirit. The triangle at the left of the row opens them. The separate aspect
  box is gone.
- **Difficulty sits at the top centre**, above both columns, together with
  "second adversary" and "level 0".
- **Adversaries with the same three states as the spirits – separately for
  slot 1 and slot 2.** A required adversary pushes out the allowed ones in its
  column; a requirement in slot 2 forces there to be a second one at all. The
  box has shrunk to the height of its contents, the empty frame is gone.
- The board grid fits in the column again (D and H fell out of it), and the
  headings above the adversary boxes really do sit above them now: row and
  heading use the same block of fixed width.

## 2.3.0 – 2026-10-20

- **Aspects now work like spirits:** three states (required, allowed, blocked)
  instead of plain ticks, grouped by spirit in collapsible menus, with a count
  per section. A **required aspect pulls its spirit** into the game with it –
  there would be no other way to set it.
- **No more blocked aspects.** Towering Roots of the Jungle arrived in the
  game even though its identifier was only derived – so the naming scheme
  holds. Mentor, Haven, Regrowth, Sparking and the remaining six therefore get
  a derived identifier too and are allowed out of the box. An unknown
  identifier is silently ignored by the game, nothing more happens. For
  spirits it stays "blocked", because an ignored spirit would start the game
  with one player fewer.
- **Blocked entries are hidden** (the "hide blocked" switch above the spirit
  list, applies to both lists). Sections in which everything is blocked
  disappear along with them.
- **Scenarios: nothing ticked means no scenario.** The "No scenario" entry has
  gone from the list, an empty selection is no longer an error.
- Towering Roots of the Jungle counts as confirmed, the `*` is gone.
- Fixed: the rows were missing in the opened result field. The target height
  was computed from an outdated `sizeHint`, before the content was in place.
  The layout is now recalculated first and the height limit lifted entirely
  after the animation.

## 2.2.0 – 2026-10-20

- **All 31 aspects** instead of 5 so far, grouped by spirit. The launch URL
  API does not know 10 of them – they are in the tree, but blocked and marked
  "not via URL". `Hostility` is called `SpreadingHostility` in the URL; the
  app does that mapping itself now.
- **Two missing spirits added:** Spreading Rot Renews the Earth and
  Covets Gleaming Shards of Earth. That makes 39.
- **Required spirits are capped at the player count.** Once the number is
  reached, further required boxes cannot be ticked at all. If the player count
  is lowered, surplus required spirits are released.
- "Launch in Steam" looked clickable in the error case – `#launch` had no
  `:disabled` state in the stylesheet.
- "blocked" as a dark grey box was hard to tell apart from "empty", now in a
  warning colour.

## 2.1.0 – 2026-10-20

Interface rebuilt after feedback.

- **Roll button always visible.** The footer lies outside the scroll area. The
  result field sits directly above it and slides open upwards on a roll;
  "collapse" closes it again.
- **Three boxes per spirit** instead of a click cycle: required, allowed,
  blocked, with column headings.
- **Round icons** for spirits and adversaries. If there is a picture at
  `data/icons/<Id>.png`, it is clipped to a circle; otherwise the app draws a
  coloured stand-in icon with initials. `_dev/fetch_icons.py` fetches the
  pictures.
- **Boards tickable one by one** instead of fixed sets, grouped into Balanced
  and Thematic, with quick picks A–F / A–H / Thematic.
- **Aspects as a tree**, grouped by spirit and deselectable one by one.
- **A configuration loads when it is selected.** The load button is gone. New
  are "update" (overwrites the chosen configuration) and "reset" (as-shipped
  state). The first entry in the drop-down is "current settings", so that it
  never shows a name that is not loaded at all.
- **Scroll bars** had a light grid pattern: `add-page` and `sub-page` need an
  explicit `transparent`, otherwise Qt draws the default surface. Labels
  likewise got the window colour as their background and looked like dark bars
  – transparent now.
- Fixed: while the window was being built, widget signals fired and wrote the
  still empty interface back into the configuration. The lock now takes hold
  before the build.

## 2.0.1 – 2026-10-20

- `Start.bat` and `_dev\build.bat` had Unix line endings (LF). cmd.exe handles
  such files unreliably – CRLF now.
- `Start.bat` no longer closes without a word: if Python or PySide6 is
  missing, it says so in the window and the window stays open. PySide6 can be
  installed right there when asked.

## 2.0.0 – 2026-10-20

First version as a desktop app (PySide6). Replaces the HTML file.

**The reason for the switch:** Firefox blocks `steam://` on a click out of a
local HTML file. The app calls Steam through `os.startfile` directly on
Windows – no browser, no protocol dialog, no clipboard needed.

New compared with the HTML version:

- Content moved out into `data/content.json` – new spirits, adversaries or
  scenarios can be added without touching the code
- Profiles sit portably in `userdata/` next to the exe, as readable JSON
- Shortcuts (`.url`) are collected in `userdata/verknuepfungen/`
- Copying through the Qt clipboard – no browser restriction any more
- Test suite `_dev/test_engine.py` (46 tests, runnable without Qt)

Carried over from the HTML version:

- Spirits with three states: required / allowed / blocked
- Scenarios blockable one by one, "No scenario" as a regular option
- Difficulty as a number range instead of adversary level
- Optional second adversary, level 0, extra board, Events, Power Progression
- Live display of how many adversary combinations fall inside the range

---

## Prehistory: the HTML version

### 1.3.0

- Copying did nothing: on `file://`, `navigator.clipboard` is not a secure
  context and failed silently. Replaced by the chain `execCommand` →
  clipboard API → select the field, always with visible feedback
- New: `.url` shortcut to double-click

### 1.2.1

- A click on "Launch in Steam" turned the screen white: the `location.href`
  fallback navigated the page away to `steam://`

### 1.2.0

- "Launch in Steam" was a `<button>` inside an `<a>` – the button swallowed
  the click, the link never fired
- Named configurations, export/import as JSON

### 1.1.0

- Spirits with three states, scenarios blockable one by one
- Difficulty as a real number range instead of adversary level

### 1.0.0

- First version: spirit pool, boards, adversary level, launch URL
