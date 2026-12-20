"""Tests for the engine, the launch URL and saving - without Qt.

Run:  python _dev/test_engine.py
"""
from __future__ import annotations

import json
import random
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import launcher, paths                               # noqa: E402
from app.model import (ALLOWED, BLOCKED, REQUIRED, Config,    # noqa: E402
                       Content, RollError, available_spirits,
                       candidates,
                       combine_adversaries, extra_board_cost,
                       roll, total_difficulty)

FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if cond else 'FAIL'}  {name}" + (f"   {detail}" if detail else ""))
    if not cond:
        FAILED.append(name)


def main() -> int:
    content = Content.load()
    print(f"\ncontent.json: {len(content.spirits)} Spirits, "
          f"{len(content.adversaries)} Adversaries, "
          f"{len(content.scenarios)} scenario entries\n")

    print("Content")
    check("all spirit identifiers unique",
          len({s.id for s in content.spirits}) == len(content.spirits))
    check("every adversary table has 7 values (level 0-6)",
          all(len(a.difficulty) == 7 for a in content.adversaries))
    check("exactly one 'no scenario' entry (id null)",
          sum(1 for s in content.scenarios if s.id is None) == 1)
    check("aspect assignments point to known spirits",
          all(content.spirit(a.spirit) is not None for a in content.aspects))
    check("boards have a known group",
          all(content.board_group(b.group) is not None for b in content.boards))
    check("default selection is the eight balanced boards A-H",
          Config.default(content).boards == list("ABCDEFGH"))
    check("thematic map adds +1",
          content.group_difficulty(["East"]) == 1
          and content.group_difficulty(["A"]) == 0)

    print("\nDifficulty formula")
    check("a single adversary stays unchanged", combine_adversaries(7, None) == 7)
    check("two adversaries: harder one in full, other at 60 %",
          combine_adversaries(7, 5) == 10, "7 + round(5*0.6) = 10")
    check("order does not matter", combine_adversaries(5, 7) == combine_adversaries(7, 5))
    check("extra board cost tiered 2/3/4",
          (extra_board_cost(0), extra_board_cost(3), extra_board_cost(9)) == (2, 3, 4))
    check("total with extra board",
          total_difficulty(6, 1, 2, True) == 13, "6+1+2=9, +4 = 13")
    check("total without extra board",
          total_difficulty(6, 1, 2, False) == 9)

    print("\nCandidates")
    cfg = Config.default(content)
    cfg.diff_min, cfg.diff_max = 4, 12
    pool = candidates(cfg, content)
    check("default (only 'no scenario') yields candidates", len(pool) > 0,
          f"{len(pool)} of them")
    check("all candidates inside the window",
          all(4 <= c.difficulty <= 12 for c in pool))
    check("without level 0 no level 0 appears", all(c.level >= 1 for c in pool))
    cfg.allow_level_0 = True
    check("with level 0 more candidates", len(candidates(cfg, content)) >= len(pool))
    cfg.allow_level_0 = False

    cfg.diff_min = cfg.diff_max = 99
    check("impossible window yields nothing", candidates(cfg, content) == [])

    print("\nForum case: Vengeance required, no hummingbird, two scenarios blocked")
    cfg = Config.default(content)
    cfg.spirit_states = {s.id: (ALLOWED if s.verified else BLOCKED)
                         for s in content.spirits}
    cfg.spirit_states["VengeanceAsABurningPlague"] = REQUIRED
    cfg.spirit_states["SunBrightWhirlwind"] = BLOCKED
    cfg.scenarios = [s.id for s in content.scenarios
                     if s.id not in ("DespicableTheft", "VariedTerrains")]
    cfg.players, cfg.diff_min, cfg.diff_max = 2, 4, 12

    pool = candidates(cfg, content)
    check("candidates present", len(pool) > 0, f"{len(pool)} of them")
    check("blocked scenarios never show up",
          all(c.scenario not in ("DespicableTheft", "VariedTerrains") for c in pool))

    rng = random.Random(1)
    setups = [roll(cfg, content, rng) for _ in range(400)]
    check("always exactly 2 spirits", all(len(s.spirits) == 2 for s in setups))
    check("Vengeance always included",
          all("VengeanceAsABurningPlague" in s.spirits for s in setups))
    check("hummingbird never included",
          all("SunBrightWhirlwind" not in s.spirits for s in setups))
    check("no duplicate spirit", all(len(set(s.spirits)) == 2 for s in setups))
    check("difficulty always inside the window",
          all(4 <= s.difficulty <= 12 for s in setups))
    check("no unverified ids in the roll",
          all(content.spirit(sid).verified for s in setups for sid in s.spirits))
    check("boards unique", all(len(set(s.boards)) == len(s.boards) for s in setups))
    check("spread present",
          len({tuple(sorted(s.spirits)) for s in setups}) > 10,
          f"{len({tuple(sorted(s.spirits)) for s in setups})} pairings")

    print("\nError cases")
    bad = Config.default(content)
    bad.spirit_states = {s.id: BLOCKED for s in content.spirits}
    # Aspects are on by default since 3.6.0 and would refill the pool.
    bad.aspect_states = {a.name: BLOCKED for a in content.aspects}
    try:
        roll(bad, content)
        check("empty pool is caught", False)
    except RollError as exc:
        check("empty pool is caught", True, str(exc)[:46])

    bad = Config.default(content)
    for sid in list(bad.spirit_states)[:3]:
        bad.spirit_states[sid] = REQUIRED
    bad.players = 2
    try:
        roll(bad, content)
        check("too many required spirits are caught", False)
    except RollError as exc:
        check("too many required spirits are caught", True, str(exc)[:46])

    bad = Config.default(content)
    bad.adversary_states = {k: BLOCKED for k in bad.adversary_states}
    try:
        roll(bad, content)
        check("no adversary available is caught", False)
    except RollError:
        check("no adversary available is caught", True)

    bad = Config.default(content)
    bad.scenarios = []
    try:
        s0 = roll(bad, content)
        check("empty scenario selection means 'no scenario'",
              s0.candidate.scenario is None)
    except RollError:
        check("empty scenario selection means 'no scenario'", False)

    print("\nLaunch URL")
    cfg2 = Config.default(content)
    cfg2.players, cfg2.diff_min, cfg2.diff_max = 3, 6, 10
    cfg2.extra_board = True
    cfg2.progression = True
    cfg2.boards = list("ABCDEF")
    s = roll(cfg2, content, random.Random(7))
    url = launcher.steam_url(s)
    check("steam://run with app id", url.startswith("steam://run/1236720/?url="))
    inner = urllib.parse.unquote(url.split("?url=", 1)[1])
    check("inner scheme is correct", inner.startswith("spiritisland://screen/NewGame?"))
    q = urllib.parse.parse_qs(inner.split("?", 1)[1])
    check("spirits parameter contains all three",
          len(q["spirits"][0].split(",")) == 3)
    check("boards parameter has one board more",
          len(q["boards"][0].split(",")) == 4)
    check("adversary set", bool(q.get("adversary")))
    check("useTokens=1 set", q.get("useTokens") == ["1"])
    check("progressionSpirits set", bool(q.get("progressionSpirits")))
    check("no scenario parameter for 'no scenario'", "scenario" not in q)
    check("no adversaryLevel at level 0",
          ("adversaryLevel" in q) == (s.candidate.level > 0))

    print("\nAspects with three states")
    acfg = Config.default(content)
    acfg.aspects, acfg.players = True, 2
    check("every aspect has a state",
          len(acfg.aspect_states) == len(content.aspects))
    check("unverified aspects are allowed out of the box too",
          all(acfg.aspect_states[a.name] == ALLOWED for a in content.aspects))
    check("unverified spirits stay blocked out of the box",
          all(Config.default(content).spirit_states[s.id] == BLOCKED
              for s in content.spirits if not s.verified))
    acfg.aspect_states["Mentor"] = REQUIRED
    setups = [roll(acfg, content, random.Random(i)) for i in range(60)]
    check("required aspect pulls in its spirit",
          all("ShiftingMemoryOfAges" in s.spirits for s in setups))
    check("required aspect is always set",
          all("Mentor" in s.aspects for s in setups))
    acfg.aspect_states["Sparking"] = BLOCKED
    setups = [roll(acfg, content, random.Random(i)) for i in range(60)]
    check("blocked aspect never shows up",
          all("Sparking" not in s.aspects for s in setups))
    one = setups[0]
    check("aspect identifier ends up in the URL",
          "aspects=Mentor" in launcher.steam_url(one).replace("%3D", "=")
          or "Mentor" in urllib.parse.unquote(launcher.steam_url(one)))
    acfg.aspect_states["Wind"] = REQUIRED
    acfg.players = 1
    try:
        roll(acfg, content)
        check("too many required aspects are caught", False)
    except RollError as exc:
        check("too many required aspects are caught", True, str(exc)[:46])

    cfg3 = Config.default(content)
    cfg3.scenarios = ["Blitz"]
    cfg3.supporting = True
    cfg3.diff_min, cfg3.diff_max = 10, 18
    s3 = roll(cfg3, content, random.Random(3))
    q3 = urllib.parse.parse_qs(
        urllib.parse.unquote(launcher.steam_url(s3).split("?url=", 1)[1]).split("?", 1)[1])
    check("scenario=Blitz is passed on", q3.get("scenario") == ["Blitz"])
    if s3.candidate.support:
        check("supportingAdversary is passed on", bool(q3.get("supportingAdversary")))

    print("\nSaving/loading the configuration")
    d = cfg.to_dict()
    back = Config.from_dict(d, content)
    check("round trip keeps the required spirit",
          back.spirit_states["VengeanceAsABurningPlague"] == REQUIRED)
    check("round trip keeps the blocked spirit",
          back.spirit_states["SunBrightWhirlwind"] == BLOCKED)
    check("aspects are on by default", Config.default(content).aspects)
    check("round trip keeps the scenario selection",
          back.scenarios == cfg.scenarios)
    with_none = Config.from_dict({"scenarios": [None, "Blitz"]}, content)
    check("'no scenario' survives as a choice of its own",
          with_none.scenarios == [None, "Blitz"])
    check("round trip keeps the difficulty window",
          (back.diff_min, back.diff_max) == (4, 12))
    junk = Config.from_dict({"adversaries": ["GibtsNicht"], "players": 99}, content)
    check("unknown adversaries are discarded", junk.lead_pool() == [])
    check("player count is clamped", junk.players == 6)

    _extra()

    print()
    if FAILED:
        print(f"{len(FAILED)} test(s) failed:")
        for name in FAILED:
            print("  -", name)
        return 1
    print("All tests passed.")
    return 0


def _extra() -> None:
    """Extra tests for the board scheme from 2.1.0."""
    import random as _r
    content = Content.load()
    print("\nBoards selectable individually")
    cfg = Config.default(content)
    cfg.players, cfg.boards = 2, ["A", "C"]
    s = roll(cfg, content, _r.Random(2))
    check("only selected boards appear", set(s.boards) <= {"A", "C"})
    cfg.boards = ["A"]
    try:
        roll(cfg, content)
        check("too few boards are caught", False)
    except RollError as exc:
        check("too few boards are caught", True, str(exc)[:40])
    cfg.boards = ["East", "West", "NorthEast"]
    cfg.diff_min, cfg.diff_max = 0, 40
    pool = candidates(cfg, content)
    base = Config.default(content)
    base.diff_min, base.diff_max = 0, 40
    check("thematic boards raise the difficulty",
          min(c.difficulty for c in pool) > min(c.difficulty
                                                for c in candidates(base, content)) - 1)
    print("\nAspects are their own spirit versions")
    ac = Config.default(content)
    ac.aspects, ac.players = True, 2
    ac.spirit_states = {k: BLOCKED for k in ac.spirit_states}
    ac.aspect_states = {k: BLOCKED for k in ac.aspect_states}
    ac.aspect_states["Wind"] = ALLOWED          # Lightning itself is blocked
    ac.aspect_states["Deeps"] = ALLOWED         # Ocean itself is blocked
    check("aspect counts even when the base spirit is blocked",
          sorted(available_spirits(ac, content))
          == ["LightningsSwiftStrike", "OceansHungryGrasp"])
    setups = [roll(ac, content, random.Random(i)) for i in range(40)]
    check("the aspect version gets rolled",
          all(sorted(s.aspects) == ["Deeps", "Wind"] for s in setups))
    check("the base spirit never comes up plain",
          all(len(s.aspects) == len(s.spirits) for s in setups))

    ac.aspect_states["Pandemonium"] = ALLOWED   # second aspect of the same spirit
    setups = [roll(ac, content, random.Random(i)) for i in range(60)]
    check("a spirit appears only once per game",
          all(len(set(s.spirits)) == len(s.spirits) for s in setups))
    check("sometimes Wind, sometimes Pandemonium",
          {a for s in setups for a in s.aspects} >= {"Wind", "Pandemonium"})

    ac.aspect_states["Deeps"] = BLOCKED
    ac.aspect_states["Pandemonium"] = BLOCKED
    try:
        roll(ac, content)
        check("too few spirits are caught", False)
    except RollError as exc:
        check("too few spirits are caught", True, str(exc)[:46])

    ac.aspect_states["Wind"] = REQUIRED
    ac.aspect_states["Immense"] = REQUIRED      # same spirit
    ac.players = 2
    try:
        roll(ac, content)
        check("two required aspects of the same spirit are caught", False)
    except RollError as exc:
        check("two required aspects of the same spirit are caught", True,
              str(exc)[:46])

    print("\nFirst and second adversary kept separate")
    two = Config.default(content)
    two.supporting = True
    two.diff_min, two.diff_max = 0, 40
    two.adversary_states = {k: (REQUIRED if k == "TheKingdomOfEngland" else ALLOWED)
                            for k in two.adversary_states}
    pool = candidates(two, content)
    check("required in slot 1 allows only that adversary",
          {c.adversary for c in pool} == {"TheKingdomOfEngland"})
    two.support_states = {k: (REQUIRED if k == "TheKingdomOfSweden" else BLOCKED)
                          for k in two.support_states}
    pool = candidates(two, content)
    check("required in slot 2 forces a second adversary",
          pool and all(c.support == "TheKingdomOfSweden" for c in pool))
    two.supporting = False
    check("without the checkbox slot 2 stays empty",
          all(c.support is None for c in candidates(two, content)))

    print("\nLegacy format")
    old = Config.from_dict({"board_set": "balanced_ah"}, content)
    check("board_set from 2.0.x is adopted", old.boards == list("ABCDEFGH"))
    old2 = Config.from_dict({"adversaries": ["TheKingdomOfEngland"]}, content)
    check("adversary list from 2.3.0 is adopted",
          old2.lead_pool() == ["TheKingdomOfEngland"]
          and old2.support_pool() == ["TheKingdomOfEngland"])

    print("Required order")
    ids = [x.id for x in content.spirits[:4]]
    c = Config.default(content)
    c.players = 3
    for sid in (ids[2], ids[0], ids[1]):
        c.set_spirit(sid, REQUIRED)
    check("required() follows the marking order", c.required() == [ids[2], ids[0], ids[1]])
    c.players = 2
    cut = c.trim_required()
    check("fewer players release the spirit marked last",
          cut == [ids[1]] and c.spirit_states[ids[1]] == ALLOWED
          and c.required() == [ids[2], ids[0]])
    c.set_spirit(ids[2], ALLOWED)
    c.set_spirit(ids[2], REQUIRED)
    c.players = 1
    c.trim_required()
    check("marking again moves a spirit to the end", c.required() == [ids[0]])
    back = Config.from_dict(c.to_dict(), content)
    check("the order survives saving", back.required_order == [ids[0]])
    old = Config.from_dict({"spirit_states": {ids[3]: REQUIRED}}, content)
    check("old settings without an order still work", old.required() == [ids[3]])

    seats = Config.default(content)
    seats.players = 4
    for sid in (ids[3], ids[1]):
        seats.set_spirit(sid, REQUIRED)
    rolls = [roll(seats, content, random.Random(i)) for i in range(30)]
    check("required spirits take the first seats in marking order",
          all(r.spirits[:2] == [ids[3], ids[1]] for r in rolls))
    check("the drawn spirits still vary in their seats",
          len({tuple(r.spirits[2:]) for r in rolls}) > 5)

    six = Config.default(content)
    six.players, six.extra_board = 6, True
    six.boards = list("ABCDEFGH")
    r6 = roll(six, content, random.Random(1))
    check("six players with an extra board get seven boards",
          len(r6.spirits) == 6 and len(r6.boards) == 7)

    print("Required aspects in the marking order")
    mix = Config.default(content)
    mix.players = 3
    mix.aspects = True
    asp, seen = [], {ids[0]}
    for a in content.aspects:
        if a.spirit not in seen:
            asp.append(a)
            seen.add(a.spirit)
    asp = asp[:2]
    mix.set_spirit(ids[0], REQUIRED)
    mix.set_aspect(asp[0].name, REQUIRED)
    mix.set_aspect(asp[1].name, REQUIRED)
    seats = mix.seat_order(content)
    check("aspects take seats in marking order",
          [s for s, _ in seats][:1] == [ids[0]] and seats[1] == (asp[0].spirit, asp[0].name))
    mix.players = 2
    cut = mix.trim_required(content)
    check("fewer players release the aspect marked last",
          cut == ["aspect:" + asp[1].name] and mix.aspect_states[asp[1].name] == ALLOWED
          and len(mix.seat_order(content)) <= 2)
    r = roll(mix, content, random.Random(3))
    check("the roll seats spirit and aspect in that order",
          r.spirits[0] == ids[0] and (asp[0].spirit == ids[0] or r.spirits[1] == asp[0].spirit))

    print("Island layout")
    from app.model import island_layout, board_neighbours
    ok = True
    for n in range(1, 8):
        pairs = island_layout(n)
        used = [(a, sa) for a, sa, _, _ in pairs] + [(b, sb) for _, _, b, sb in pairs]
        seen, todo = {0}, [0]
        while todo:
            x = todo.pop()
            for a, _, b, _ in pairs:
                for u, v in ((a, b), (b, a)):
                    if u == x and v not in seen:
                        seen.add(v); todo.append(v)
        ok &= len(used) == len(set(used)) and len(seen) == n \
            and all(0 <= s < 3 for _, s in used)
    check("default layouts join every board, each side once", ok)
    check("two boards meet bottom to bottom", board_neighbours(2) == [[(2, 1, 0)], [(2, 0, 0)]])
    check("the Great River is a chain", island_layout(3, True) == [(0, 0, 1, 2), (1, 0, 2, 2)])

    print("Extra board and one board apart")
    from app.model import layout_pairs, layout_param, apart_possible
    from app import launcher as _l
    ap = Config.default(content)
    ap.players, ap.diff_min, ap.diff_max = 2, 0, 40
    check("both blocked by default", (ap.extra_state, ap.apart_state) == (BLOCKED, BLOCKED))
    ap.extra_state, ap.apart_state = REQUIRED, REQUIRED
    r = roll(ap, content, random.Random(4))
    check("required: extra board and a board apart", len(r.boards) == 3 and r.apart in r.boards)
    q = _l.query(r)
    check("URL carries the whole layout with one ocean pair",
          "layout=" in q and q.split("layout=")[1].split("&")[0].count("3:") == 1)
    pairs = layout_pairs(3, False, 2)
    check("the board apart only faces the sea", [p for p in pairs if 2 in (p[0], p[2])] == [(2, 3, pairs[-1][2], 3)])
    check("layout text", layout_param(["C", "D", "F"], [(0, 2, 1, 2), (2, 3, 1, 3)]) == "C2:D2,F3:D3")
    ap.players, ap.extra_state = 1, BLOCKED
    check("one board alone cannot lie apart", not apart_possible(ap, content, False))
    try:
        roll(ap, content, random.Random(1)); ok = False
    except RollError:
        ok = True
    check("required apart with one board is an error", ok)
    ap.players, ap.apart_state, ap.extra_state = 3, ALLOWED, ALLOWED
    got = {(len(x.boards), x.apart is not None) for x in (roll(ap, content, random.Random(i)) for i in range(40))}
    check("allowed: the dice decide both", got == {(3, False), (3, True), (4, False), (4, True)})
    check("old checkbox migrates", Config.from_dict({"extra_board": True}, content).extra_state == REQUIRED)
    base = total_difficulty(5, 0, 0, False)
    check("a board apart adds 1 to the difficulty", total_difficulty(5, 0, 0, False, True) == base + 1)

    print("Expansions")
    raw_c = json.loads(Path(paths.content_file()).read_text(encoding="utf-8"))
    tags = {s["id"]: s.get("expansion") for s in raw_c["spirits"] if not s.get("hidden")}
    check("8 base spirits", sum(1 for v in tags.values() if not v) == 8)
    check("Horizons: 5 spirits", sum(1 for v in tags.values() if v == "Horizons") == 5)
    check("Jagged Earth: 10 spirits", sum(1 for v in tags.values() if v == "JaggedEarth") == 10)
    ex = Config.default(content)
    ex.expansions = [e for e in ex.expansions if e != "Horizons"]
    ex.players = 4
    eff = ex.effective(content)
    hz = [k for k, v in tags.items() if v == "Horizons"]
    check("without Horizons its spirits are out of the draw",
          all(eff.spirit_states[k] == BLOCKED for k in hz))
    check("... but their own states stay", all(ex.spirit_states[k] == ALLOWED for k in hz))
    check("without Horizons boards G and H are out, F stays (Jagged Earth)",
          "G" not in eff.boards and "H" not in eff.boards and "F" in eff.boards)
    rolled = [roll(eff, content, random.Random(i)) for i in range(60)]
    check("no roll without Horizons has a Horizons spirit or board",
          not any(set(r.spirits) & set(hz) or {"G", "H"} & set(r.boards) for r in rolled))
    bare = Config.default(content)
    bare.expansions = []
    bare.extra_state = REQUIRED
    beff = bare.effective(content)
    check("base game only: 8 spirits drawable",
          len(available_spirits(beff, content)) == 8, str(len(available_spirits(beff, content))))
    check("base game only: no aspects", not any(v != BLOCKED for v in beff.aspect_states.values()))
    check("base game only: three adversaries",
          sorted(k for k, v in beff.adversary_states.items() if v != BLOCKED)
          == sorted(["TheKingdomOfBrandenburgPrussia", "TheKingdomOfEngland",
                     "TheKingdomOfSweden"]))
    check("base game only: boards A-D", sorted(beff.boards) == list("ABCD"))
    check("base game only: no extra board, no events",
          beff.extra_state == BLOCKED and not beff.events)
    bare.support_states = {k: ALLOWED for k in bare.support_states}
    bare.players = 6
    beff = bare.effective(content)
    check("base game only: no second adversary, at most 4 spirits",
          not beff.support_pool() and beff.players == 4)
    asp = Config.default(content)
    asp.expansions = ["NatureIncarnate"]
    aeff = asp.effective(content)
    check("an aspect needs its spirit's expansion too (Hostility needs Branch & Claw)",
          aeff.aspect_states["Hostility"] == BLOCKED and aeff.aspect_states["Regrowth"] == ALLOWED)
    rq = Config.default(content)
    rq.players = 2
    rq.set_spirit("SunBrightWhirlwind", REQUIRED)
    rq.set_spirit("Thunderspeaker", REQUIRED)
    rq.set_spirit("VitalStrengthOfTheEarth", REQUIRED)
    rq.expansions = [e for e in rq.expansions if e != "Horizons"]
    check("a required spirit of an expansion that is off takes no seat",
          [s for s, _ in rq.effective(content).seat_order(content)] == ["Thunderspeaker", "VitalStrengthOfTheEarth"])

    print("Game folder")
    import tempfile
    from app import gamedir
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)
        game = lib / "steamapps" / "common" / "Spirit Island"
        (game / "SpiritIsland_Data").mkdir(parents=True)
        check("game folder itself", gamedir.game_root(game) == game)
        check("SpiritIsland_Data picked", gamedir.game_root(game / "SpiritIsland_Data") == game)
        check("Steam library picked", gamedir.game_root(lib) == game)
        check("wrong folder refused", gamedir.game_root(lib / "steamapps") is None)
        (lib / "steamapps" / "libraryfolders.vdf").write_text(
            '"libraryfolders"\n{\n "0"\n {\n  "path"  "D:\\\\SteamLibrary"\n }\n}\n')
        check("libraryfolders.vdf is read",
              gamedir._libraries(lib) == [Path("D:\\SteamLibrary")])


if __name__ == "__main__":
    raise SystemExit(main())
