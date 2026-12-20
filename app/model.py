"""Data, configuration and the random engine. Deliberately free of Qt, so
everything here can be tested without a UI."""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field, asdict
from typing import Any

from . import paths

# Spirit states
BLOCKED, ALLOWED, REQUIRED = 0, 1, 2


# --------------------------------------------------------------------------- #
# Content
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Spirit:
    name: str
    id: str
    verified: bool = True
    elements: tuple[str, ...] = ()      # optional, for the element dots


@dataclass(frozen=True)
class Adversary:
    name: str
    id: str
    difficulty: list[int]          # Index 0..6 = Level 0..6

    def diff(self, level: int) -> int:
        return self.difficulty[max(0, min(6, level))]


@dataclass(frozen=True)
class Scenario:
    name: str
    id: str | None
    difficulty: int


@dataclass(frozen=True)
class Expansion:
    name: str
    id: str


@dataclass(frozen=True)
class Board:
    id: str
    name: str
    group: str


@dataclass(frozen=True)
class BoardGroup:
    key: str
    name: str
    difficulty: int


@dataclass(frozen=True)
class Aspect:
    spirit: str
    name: str
    launch: str
    verified: bool = True          # False = identifier only guessed


class Content:
    """Content from data/content.json."""

    def __init__(self, raw: dict[str, Any]):
        # "hidden": true drops an entry without deleting it from the file,
        # so it can be brought back at any time.
        self.spirits = [Spirit(s["name"], s["id"], s.get("verified", True),
                               tuple(s.get("elements", ())))
                        for s in raw["spirits"] if not s.get("hidden")]
        self.adversaries = [Adversary(a["name"], a["id"], list(a["difficulty"]))
                            for a in raw["adversaries"]]
        self.scenarios = [Scenario(s["name"], s["id"], s["difficulty"])
                          for s in raw["scenarios"]]
        self.expansions = [Expansion(e["name"], e["id"]) for e in raw["expansions"]]
        self.boards = [Board(b["id"], b["name"], b["group"]) for b in raw["boards"]]
        self.board_groups = [BoardGroup(g["key"], g["name"], g["difficulty"])
                             for g in raw["board_groups"]]
        self.aspects = [Aspect(a["spirit"], a["name"], a["launch"],
                               a.get("verified", True))
                        for a in raw.get("aspects", [])
                        if not a.get("hidden")
                        and a["spirit"] in {s.id for s in self.spirits}]
        # Which expansion an entry comes with: (kind, key) -> any of these.
        # Nothing listed: the base game.
        self.needs: dict[tuple[str, str], tuple[str, ...]] = {}
        for kind, items, key in (("spirit", raw["spirits"], "id"),
                                 ("aspect", raw.get("aspects", []), "name"),
                                 ("adversary", raw["adversaries"], "id"),
                                 ("scenario", raw["scenarios"], "id"),
                                 ("board", raw["boards"], "id")):
            for it in items:
                exp = it.get("expansion")
                if exp and it.get(key) is not None:
                    self.needs[(kind, it[key])] = (exp,) if isinstance(exp, str) \
                        else tuple(exp)

    # Expansions
    def has(self, kind: str, key: str | None, expansions) -> bool:
        """Whether an entry can be played with these expansions. An aspect
        also needs its spirit."""
        need = self.needs.get((kind, key)) if key is not None else None
        if need and not any(e in expansions for e in need):
            return False
        if kind == "aspect":
            sid = self.spirit_of_aspect(key)
            return sid is None or self.has("spirit", sid, expansions)
        return True

    def needs_text(self, kind: str, key: str | None) -> str:
        """"Horizons" / "Jagged Earth or Horizons" - for a tooltip."""
        names = {e.id: e.name for e in self.expansions}
        need = list(self.needs.get((kind, key), ()))
        if kind == "aspect":
            sid = self.spirit_of_aspect(key)
            for e in self.needs.get(("spirit", sid), ()):
                if e not in need:
                    need.append(e)
            if len(need) > 1:
                return " and ".join(names.get(e, e) for e in need)
        return " or ".join(names.get(e, e) for e in need)

    # Lookups
    def spirit(self, sid: str) -> Spirit | None:
        return next((s for s in self.spirits if s.id == sid), None)

    def spirit_name(self, sid: str) -> str:
        s = self.spirit(sid)
        return s.name if s else sid

    def elements_for(self, sid: str) -> list[str]:
        s = self.spirit(sid)
        return list(s.elements) if s else []

    def adversary(self, aid: str) -> Adversary | None:
        return next((a for a in self.adversaries if a.id == aid), None)

    def adversary_name(self, aid: str) -> str:
        a = self.adversary(aid)
        return a.name if a else aid

    def scenario(self, sid: str | None) -> Scenario | None:
        return next((s for s in self.scenarios if s.id == sid), None)

    def scenario_name(self, sid: str | None) -> str:
        s = self.scenario(sid)
        return s.name if s else (sid or "No Scenario")

    def board(self, bid: str) -> Board | None:
        return next((b for b in self.boards if b.id == bid), None)

    def board_group(self, key: str) -> BoardGroup | None:
        return next((g for g in self.board_groups if g.key == key), None)

    def group_difficulty(self, board_ids: list[str]) -> int:
        """Highest map modifier among the chosen boards."""
        mods = [0]
        for bid in board_ids:
            b = self.board(bid)
            g = self.board_group(b.group) if b else None
            if g:
                mods.append(g.difficulty)
        return max(mods)

    def aspects_for(self, sid: str) -> list[str]:
        return [a.name for a in self.aspects if a.spirit == sid]

    def aspect(self, name: str) -> Aspect | None:
        return next((a for a in self.aspects if a.name == name), None)

    def aspect_launch(self, name: str) -> str | None:
        a = self.aspect(name)
        return a.launch if a else None

    def spirit_of_aspect(self, name: str) -> str | None:
        a = self.aspect(name)
        return a.spirit if a else None

    def spirits_with_aspects(self) -> list[str]:
        out: list[str] = []
        for a in self.aspects:
            if a.spirit not in out:
                out.append(a.spirit)
        return out

    @staticmethod
    def load() -> "Content":
        path = paths.content_file()
        with path.open(encoding="utf-8") as fh:
            return Content(json.load(fh))


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
MAX_PLAYERS = 6        # the game seats up to six spirits


BASE_PLAYERS = 4       # without Jagged Earth


def jagged_earth_ok(expansions) -> bool:
    """Extra board, a board apart, two adversaries and 5-6 spirits come
    with Jagged Earth."""
    return "JaggedEarth" in expansions


def events_ok(expansions) -> bool:
    """Event cards come with Branch & Claw and with Jagged Earth."""
    return "BranchAndClaw" in expansions or "JaggedEarth" in expansions


@dataclass
class Config:
    spirit_states: dict[str, int] = field(default_factory=dict)   # id -> 0/1/2
    adversary_states: dict[str, int] = field(default_factory=dict)   # 1st adv.
    support_states: dict[str, int] = field(default_factory=dict)     # 2nd adv.
    scenarios: list[str | None] = field(default_factory=lambda: [None])
    expansions: list[str] = field(default_factory=list)
    players: int = 1
    boards: list[str] = field(default_factory=list)
    # extra board and one board apart: required (always), allowed (the dice
    # decide) or blocked (never) - like a spirit
    extra_state: int = BLOCKED
    apart_state: int = BLOCKED
    diff_min: int = 4
    diff_max: int = 12
    supporting: bool = False
    allow_level_0: bool = False
    hide_blocked: bool = True      # hide blocked entries
    events: bool = True
    aspects: bool = True           # aspects take part in the draw
    aspect_states: dict[str, int] = field(default_factory=dict)   # name -> 0/1/2
    progression: bool = False
    # Order in which spirits were marked required, oldest first. When the
    # player count drops, the newest ones fall back to allowed.
    required_order: list[str] = field(default_factory=list)

    @staticmethod
    def default(content: Content) -> "Config":
        return Config(
            spirit_states={s.id: (ALLOWED if s.verified else BLOCKED)
                           for s in content.spirits},
            adversary_states={a.id: ALLOWED for a in content.adversaries},
            support_states={a.id: BLOCKED for a in content.adversaries},
            scenarios=[],                 # nothing ticked: no scenario
            expansions=[e.id for e in content.expansions],
            boards=[b.id for b in content.boards if b.group == "balanced"],
            aspect_states={a.name: ALLOWED for a in content.aspects},
        )

    def normalised(self, content: Content) -> "Config":
        """Add missing spirits, drop entries the content does not know."""
        states = {s.id: self.spirit_states.get(s.id, BLOCKED) for s in content.spirits}
        valid_adv = {a.id for a in content.adversaries}
        valid_scen = {s.id for s in content.scenarios}
        valid_exp = {e.id for e in content.expansions}
        valid_board = {b.id for b in content.boards}
        valid_aspect = {a.name for a in content.aspects}
        self.spirit_states = states
        self.adversary_states = {a.id: self.adversary_states.get(a.id, BLOCKED)
                                 for a in content.adversaries}
        self.support_states = {a.id: self.support_states.get(a.id, BLOCKED)
                               for a in content.adversaries}
        # None is no longer a list entry - an empty selection means "no scenario"
        # None ist wieder ein eigener Eintrag: "ohne Szenario" kann mitgezogen
        # werden, statt nur die leere Liste zu bedeuten.
        self.scenarios = [s for s in self.scenarios
                          if s is None or s in valid_scen]
        self.expansions = [e for e in self.expansions if e in valid_exp]
        self.boards = [b for b in self.boards if b in valid_board]
        self.aspect_states = {a.name: self.aspect_states.get(a.name, BLOCKED)
                              for a in content.aspects}
        if not self.boards:
            self.boards = [b.id for b in content.boards
                           if b.group == "balanced"]
        self.players = max(1, min(MAX_PLAYERS, int(self.players)))
        self._sync_order()
        self.diff_min = max(1, int(self.diff_min))   # 1 is the easiest game
        if self.diff_max < self.diff_min:
            self.diff_max = self.diff_min
        return self

    def effective(self, content: Content) -> "Config":
        """The configuration as the dice see it: whatever needs an
        expansion that is switched off is out of the draw - without touching
        the states themselves, so it all comes back with the expansion."""
        exp = set(self.expansions)
        cfg = Config(**{k: (dict(v) if isinstance(v, dict) else
                            list(v) if isinstance(v, list) else v)
                        for k, v in asdict(self).items()})
        for sid in cfg.spirit_states:
            if not content.has("spirit", sid, exp):
                cfg.spirit_states[sid] = BLOCKED
        for name in cfg.aspect_states:
            if not content.has("aspect", name, exp):
                cfg.aspect_states[name] = BLOCKED
        for states in (cfg.adversary_states, cfg.support_states):
            for aid in states:
                if not content.has("adversary", aid, exp):
                    states[aid] = BLOCKED
        cfg.scenarios = [s for s in cfg.scenarios if content.has("scenario", s, exp)]
        cfg.boards = [b for b in cfg.boards if content.has("board", b, exp)]
        if not jagged_earth_ok(exp):
            # Jagged Earth brings the extra board, archipelagos (a board
            # apart), a second adversary and 5-6 spirits.
            cfg.extra_state = BLOCKED
            cfg.apart_state = BLOCKED
            cfg.support_states = {k: BLOCKED for k in cfg.support_states}
            cfg.players = min(cfg.players, BASE_PLAYERS)
        if not events_ok(exp):
            cfg.events = False
        cfg.supporting = bool(cfg.support_pool())
        cfg._sync_order()
        return cfg

    @property
    def extra_board(self) -> bool:
        """True when every roll has the extra board."""
        return self.extra_state == REQUIRED

    @extra_board.setter
    def extra_board(self, on: bool) -> None:
        self.extra_state = REQUIRED if on else BLOCKED

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict[str, Any], content: Content) -> "Config":
        base = Config.default(content)
        d = dict(d or {})
        legacy_adv = d.pop("adversaries", None)          # a list up to 2.3.0
        if legacy_adv is not None:
            if "adversary_states" not in d:
                d["adversary_states"] = {a: ALLOWED for a in legacy_adv}
            if "support_states" not in d:
                d["support_states"] = {a: ALLOWED for a in legacy_adv}
        legacy_aspects = d.pop("aspect_choices", None)   # up to 2.2.0
        if legacy_aspects is not None and "aspect_states" not in d:
            d["aspect_states"] = {name: ALLOWED for name in legacy_aspects}
        # Up to 2.10.0 a separate checkbox switched the second adversary on.
        # Now the second column itself says whether there is one - so clear
        # that column when the old checkbox was off.
        if d.get("supporting") is False and "support_states" in d:
            d["support_states"] = {k: BLOCKED for k in d["support_states"]}

        legacy_extra = d.pop("extra_board", None)        # a checkbox up to 3.15
        if legacy_extra is not None and "extra_state" not in d:
            d["extra_state"] = REQUIRED if legacy_extra else BLOCKED

        legacy = d.pop("board_set", None)          # v2.0.x had board sets only
        if legacy and "boards" not in d:
            d["boards"] = {
                "balanced_af": list("ABCDEF"),
                "balanced_ah": list("ABCDEFGH"),
                "thematic": ["East", "West", "NorthEast", "NorthWest",
                             "SouthEast", "SouthWest"],
            }.get(legacy, list("ABCDEF"))
        for key, value in d.items():
            if hasattr(base, key):
                setattr(base, key, value)
        return base.normalised(content)

    # Required order
    # required_order lists what was marked required, oldest first: spirit
    # ids, and required aspects as "aspect:<name>". It decides the seats in
    # the result and what goes back to allowed when the player count drops.
    ASPECT = "aspect:"

    def _sync_order(self) -> None:
        """Keep required_order to what is required now; entries without a
        place in it count as the oldest (marked before the order was kept)."""
        req = [k for k, v in self.spirit_states.items() if v == REQUIRED]
        req += [self.ASPECT + k for k, v in self.aspect_states.items() if v == REQUIRED]
        order = [k for k in dict.fromkeys(self.required_order) if k in req]
        self.required_order = [k for k in req if k not in order] + order

    def _mark(self, key: str, was: int | None, state: int) -> None:
        if state == REQUIRED and was != REQUIRED:
            self.required_order = [k for k in self.required_order if k != key]
            self.required_order.append(key)
        self._sync_order()

    def set_spirit(self, sid: str, state: int) -> None:
        """Change one spirit's state and remember when it became required."""
        was = self.spirit_states.get(sid)
        self.spirit_states[sid] = state
        self._mark(sid, was, state)

    def set_aspect(self, name: str, state: int) -> None:
        """Change one aspect's state and remember when it became required."""
        was = self.aspect_states.get(name)
        self.aspect_states[name] = state
        self._mark(self.ASPECT + name, was, state)

    def seat_order(self, content: "Content | None" = None) -> list[tuple[str, str | None]]:
        """Spirits with a fixed seat, in the order they were marked: a
        required spirit, or the spirit a required aspect pulls in (with that
        aspect). A spirit counts once, at its first mark."""
        self._sync_order()
        seats: dict[str, str | None] = {}
        for key in self.required_order:
            if key.startswith(self.ASPECT):
                if not self.aspects or content is None:
                    continue
                name = key[len(self.ASPECT):]
                sid = content.spirit_of_aspect(name)
                if sid is None:
                    continue
                if sid not in seats or seats[sid] is None:
                    seats[sid] = name if sid not in seats else seats[sid] or name
            elif key not in seats:
                seats[key] = None
        # a required spirit with a required aspect plays in that aspect
        if self.aspects and content is not None:
            for key in self.required_order:
                if key.startswith(self.ASPECT):
                    name = key[len(self.ASPECT):]
                    sid = content.spirit_of_aspect(name)
                    if sid in seats and seats[sid] is None:
                        seats[sid] = name
        return list(seats.items())

    def trim_required(self, content: "Content | None" = None) -> list[str]:
        """More fixed seats than players: what was marked last goes back to
        allowed until it fits. Returns the released entries (spirit ids, or
        "aspect:<name>")."""
        cut: list[str] = []
        # Only marks in play count and go: one of an expansion that is off
        # takes no seat and stays as it is.
        def in_play() -> list[str]:
            return (self.effective(content).required_order
                    if content is not None else list(self.required_order))
        while content is not None and \
                len(self.effective(content).seat_order(content)) > self.players \
                or content is None and len(self.seat_order()) > self.players:
            keys = in_play()
            if not keys:
                break
            key = keys[-1]
            if key.startswith(self.ASPECT):
                self.aspect_states[key[len(self.ASPECT):]] = ALLOWED
            else:
                self.spirit_states[key] = ALLOWED
            self.required_order = [k for k in self.required_order if k != key]
            cut.append(key)
            self._sync_order()
        return cut

    # Helper queries
    def required(self) -> list[str]:
        """Required spirits in the order they were marked (no aspects)."""
        self._sync_order()
        return [k for k in self.required_order if not k.startswith(self.ASPECT)]

    def allowed(self) -> list[str]:
        return [k for k, v in self.spirit_states.items() if v == ALLOWED]

    def lead_pool(self) -> list[str]:
        """Required adversaries win; otherwise the allowed ones count."""
        req = [k for k, v in self.adversary_states.items() if v == REQUIRED]
        return req or [k for k, v in self.adversary_states.items() if v == ALLOWED]

    def support_pool(self) -> list[str]:
        req = [k for k, v in self.support_states.items() if v == REQUIRED]
        return req or [k for k, v in self.support_states.items() if v == ALLOWED]

    def support_forced(self) -> bool:
        return any(v == REQUIRED for v in self.support_states.values())

    def required_aspects(self) -> list[str]:
        return [k for k, v in self.aspect_states.items() if v == REQUIRED]

    def allowed_aspects(self) -> list[str]:
        return [k for k, v in self.aspect_states.items() if v == ALLOWED]


# --------------------------------------------------------------------------- #
# Difficulty-Engine
# --------------------------------------------------------------------------- #
def combine_adversaries(lead: int, support: int | None) -> int:
    """Two adversaries: the harder one counts in full, the other at 60 %.

    Matches Data/GameSetup.cs in Steve Ballantine's randomizer. That is his
    implementation, not a documented official rule.
    """
    if support is None:
        return lead
    hi, lo = max(lead, support), min(lead, support)
    return hi + round(lo * 0.6)


def extra_board_cost(base: int) -> int:
    if base <= 1:
        return 2
    if base <= 4:
        return 3
    return 4


ARCHIPELAGO_DIFFICULTY = 1      # the game's Constants.ArchipelagoDifficultyAdjustment


def total_difficulty(adv_mod: int, map_mod: int, scen_mod: int, extra_board: bool,
                     apart: bool = False) -> int:
    base = adv_mod + map_mod + scen_mod
    return base + (extra_board_cost(base) if extra_board else 0) \
        + (ARCHIPELAGO_DIFFICULTY if apart else 0)


@dataclass(frozen=True)
class PoolEntry:
    """One pickable variant: a plain spirit, or a spirit with an aspect.

    In the game an aspect is its own version of a spirit, not an add-on
    option. It can therefore be drawn whether or not the plain spirit is
    allowed. Per game each spirit may still appear only once.
    """
    spirit: str
    aspect: str | None = None


@dataclass(frozen=True)
class Candidate:
    adversary: str
    level: int
    support: str | None
    support_level: int | None
    scenario: str | None
    difficulty: int


def apart_possible(cfg: "Config", content: "Content", extra: bool) -> bool:
    """A board can lie apart only with two boards or more, all balanced
    (thematic boards keep their printed map)."""
    if cfg.players + (1 if extra else 0) < 2:
        return False
    return all((content.board(b) is not None and content.board(b).group == "balanced")
               for b in cfg.boards)


def candidates(cfg: Config, content: Content, extra: bool | None = None,
               apart: bool | None = None) -> list[Candidate]:
    """All adversary/scenario combinations inside the difficulty window.
    extra / apart: whether this roll has the extra board / a board apart;
    by default as when they are required."""
    out: list[Candidate] = []
    extra = cfg.extra_state == REQUIRED if extra is None else extra
    apart = cfg.apart_state == REQUIRED if apart is None else apart
    map_mod = content.group_difficulty(cfg.boards)
    levels = list(range(0 if cfg.allow_level_0 else 1, 7))

    leads = cfg.lead_pool()
    supports = cfg.support_pool() if cfg.supporting else []
    # A required adversary in the second slot means there is always a second.
    solo_ok = not (cfg.supporting and cfg.support_forced())

    for scen_id in (cfg.scenarios or [None]):
        if apart and scen_id == "TheGreatRiver":
            continue                  # the river joins its boards in a chain
        scen = content.scenario(scen_id)
        scen_mod = scen.difficulty if scen else 0
        for a_id in leads:
            a = content.adversary(a_id)
            if a is None:
                continue
            for la in levels:
                am = a.diff(la)
                if solo_ok:
                    d = total_difficulty(combine_adversaries(am, None), map_mod,
                                         scen_mod, extra, apart)
                    if cfg.diff_min <= d <= cfg.diff_max:
                        out.append(Candidate(a_id, la, None, None, scen_id, d))
                for b_id in supports:
                    if b_id == a_id:
                        continue
                    b = content.adversary(b_id)
                    if b is None:
                        continue
                    for lb in levels:
                        d2 = total_difficulty(combine_adversaries(am, b.diff(lb)),
                                              map_mod, scen_mod, extra, apart)
                        if cfg.diff_min <= d2 <= cfg.diff_max:
                            out.append(Candidate(a_id, la, b_id, lb, scen_id, d2))
    return out


# --------------------------------------------------------------------------- #
# Rolling
# --------------------------------------------------------------------------- #
def pool_entries(cfg: "Config", content: "Content",
                 state: int) -> dict[str, list[PoolEntry]]:
    """Variants in the wanted state, grouped by spirit."""
    out: dict[str, list[PoolEntry]] = {}
    for sid, st in cfg.spirit_states.items():
        if st == state:
            out.setdefault(sid, []).append(PoolEntry(sid, None))
    if cfg.aspects:
        for a in content.aspects:
            if cfg.aspect_states.get(a.name) == state:
                out.setdefault(a.spirit, []).append(PoolEntry(a.spirit, a.name))
    return out


def available_spirits(cfg: "Config", content: "Content") -> list[str]:
    """Spirits that can be drawn at all - plain or as an aspect."""
    ids: list[str] = []
    for sid, st in cfg.spirit_states.items():
        if st in (ALLOWED, REQUIRED):
            ids.append(sid)
    if cfg.aspects:
        for a in content.aspects:
            if cfg.aspect_states.get(a.name) in (ALLOWED, REQUIRED) \
                    and a.spirit not in ids:
                ids.append(a.spirit)
    return ids


@dataclass
class Setup:
    spirits: list[str]
    required: list[str]
    boards: list[str]
    candidate: Candidate
    aspects: list[str] = field(default_factory=list)
    aspect_ids: dict[str, str] = field(default_factory=dict)
    progression: list[str] = field(default_factory=list)
    expansions: list[str] = field(default_factory=list)
    hide_blocked: bool = True      # hide blocked entries
    events: bool = True
    apart: str | None = None       # the board that lies apart (its id)

    @property
    def difficulty(self) -> int:
        return self.candidate.difficulty


# --------------------------------------------------------------------------- #
# Island layout
# --------------------------------------------------------------------------- #
# Board sides as the launch URL counts them: 0 top, 1 right, 2 bottom,
# 3 the ocean (left). Without a layout parameter the game joins the boards
# in URL order like this (MainAssembly, NewGameDataContainer.
# GetDefaultBoardLayout); each entry is (board, side, board, side).
DEFAULT_LAYOUTS: dict[int, list[tuple[int, int, int, int]]] = {
    1: [],
    2: [(0, 2, 1, 2)],
    3: [(0, 1, 1, 2), (1, 1, 2, 2), (2, 1, 0, 2)],
    4: [(0, 1, 1, 1), (1, 2, 2, 0), (2, 1, 3, 1), (3, 2, 0, 0)],
    5: [(0, 1, 1, 2), (1, 1, 2, 2), (2, 1, 0, 2), (2, 0, 4, 1), (1, 0, 3, 2)],
    6: [(0, 1, 1, 2), (1, 1, 2, 2), (2, 1, 0, 2), (2, 0, 3, 0),
        (3, 1, 4, 2), (4, 1, 5, 2), (5, 1, 3, 2)],
    7: [(0, 1, 1, 2), (1, 1, 2, 2), (2, 1, 0, 2), (2, 0, 3, 0),
        (3, 1, 5, 2), (3, 2, 4, 0), (4, 1, 6, 0), (5, 1, 6, 1)],
}
SIDE_NAMES = ("top", "right", "bottom", "ocean")


def island_layout(n: int, great_river: bool = False) -> list[tuple[int, int, int, int]]:
    """How the game joins n boards when the URL gives no layout. The Great
    River lays them in a chain instead."""
    if great_river:
        return [(i, 0, i + 1, 2) for i in range(n - 1)]
    return list(DEFAULT_LAYOUTS.get(n, []))


# A balanced board as an ideal 60-degree rhombus: top-left, top-right,
# bottom-right, bottom-left; side k runs from corner k to corner k+1.
_RHOMB = ((133.0, 0.0), (399.0, 0.0), (266.0, 230.4), (0.0, 230.4))


def _place(n: int, pairs: list[tuple[int, int, int, int]]) -> dict[int, tuple[float, float, float]]:
    """Rigid placement (angle, dx, dy) per board, board 0 as it is."""
    import math
    def apply(t, p):
        a, dx, dy = t
        c, s = math.cos(a), math.sin(a)
        return (c * p[0] - s * p[1] + dx, s * p[0] + c * p[1] + dy)
    tf = {0: (0.0, 0.0, 0.0)} if n else {}
    both = pairs + [(b, sb, a, sa) for a, sa, b, sb in pairs]
    changed = True
    while changed:
        changed = False
        for a, sa, b, sb in both:
            if a in tf and b not in tf:
                p, q = apply(tf[a], _RHOMB[sa]), apply(tf[a], _RHOMB[(sa + 1) % 4])
                r, s = _RHOMB[sb], _RHOMB[(sb + 1) % 4]
                ang = math.atan2(p[1] - q[1], p[0] - q[0]) - math.atan2(s[1] - r[1], s[0] - r[0])
                rr = apply((ang, 0.0, 0.0), r)
                tf[b] = (ang, q[0] - rr[0], q[1] - rr[1])
                changed = True
    return tf


def layout_pairs(n: int, great_river: bool = False,
                 apart: int | None = None) -> list[tuple[int, int, int, int]]:
    """Joined sides of n boards. With a board apart, the others are joined
    as the game would join them, and the one apart faces, across the sea,
    the coast that looks furthest out (ocean side to ocean side, "X3:Y3" -
    the game's archipelago)."""
    import math
    if apart is None or n < 2:
        return island_layout(n, great_river)
    joined = [i for i in range(n) if i != apart]
    base = [(joined[a], sa, joined[b], sb)
            for a, sa, b, sb in island_layout(len(joined), great_river)]
    local = [(joined.index(a), sa, joined.index(b), sb) for a, sa, b, sb in base]
    tf = _place(len(joined), local)
    def apply(t, p):
        a, dx, dy = t
        c, s = math.cos(a), math.sin(a)
        return (c * p[0] - s * p[1] + dx, s * p[0] + c * p[1] + dy)
    pts = [apply(tf[k], c) for k in tf for c in _RHOMB]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    best, target = None, 0
    for k in tf:
        p, q = apply(tf[k], _RHOMB[3]), apply(tf[k], _RHOMB[0])
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dy) or 1.0
        ox, oy = dy / ln, -dx / ln
        score = ox * ((p[0] + q[0]) / 2 - cx) + oy * ((p[1] + q[1]) / 2 - cy)
        if best is None or score > best:
            best, target = score, k
    return base + [(apart, 3, joined[target], 3)]


def layout_param(boards: list[str], pairs: list[tuple[int, int, int, int]]) -> str:
    """The launch URL's layout value, e.g. "C2:D2,F3:D3"."""
    return ",".join(f"{boards[a]}{sa}:{boards[b]}{sb}" for a, sa, b, sb in pairs)


def board_neighbours(n: int, great_river: bool = False,
                     apart: int | None = None) -> list[list[tuple[int, int, int]]]:
    """Per board: (own side, neighbouring board, seam) for every joined
    edge. Both boards of a seam carry the same seam number. The sea between
    a board apart and its island is no seam."""
    out: list[list[tuple[int, int, int]]] = [[] for _ in range(n)]
    pairs = [q for q in layout_pairs(n, great_river, apart) if q[1] != 3]
    for k, (a, sa, b, sb) in enumerate(pairs):
        out[a].append((sa, b, k))
        out[b].append((sb, a, k))
    return out


class RollError(Exception):
    """The configuration allows no setup; the text is meant for the UI."""


def roll(cfg: Config, content: Content, rng: random.Random | None = None) -> Setup:
    rng = rng or random.Random()
    n = cfg.players

    # --- Required variants ---------------------------------------------------
    forced: dict[str, list[PoolEntry]] = {}
    if cfg.aspects:
        for name in cfg.required_aspects():
            sid = content.spirit_of_aspect(name)
            if sid is None:
                continue
            if sid in forced:
                raise RollError(
                    f"Two required aspects for {content.spirit_name(sid)} - "
                    "a spirit can only appear in one version.")
            forced[sid] = [PoolEntry(sid, name)]
    for sid in cfg.required():
        if sid in forced:             # already pinned down by an aspect
            continue
        variants = [PoolEntry(sid, None)]
        if cfg.aspects:
            variants += [PoolEntry(sid, a.name) for a in content.aspects
                         if a.spirit == sid
                         and cfg.aspect_states.get(a.name) == ALLOWED]
        forced[sid] = variants

    free = pool_entries(cfg, content, ALLOWED)
    for sid in forced:
        free.pop(sid, None)           # spirit is already taken

    available = len(forced) + len(free)
    if len(forced) > n:
        extra = (" (required aspects pull in their spirit)"
                 if cfg.aspects and cfg.required_aspects() else "")
        raise RollError(
            f"{len(forced)} required spirits, but only {n} slot(s){extra}.")
    if available < n:
        raise RollError(
            f"Only {available} spirit(s) to choose from, {n} needed - "
            "allow more spirits or aspects.")
    if not cfg.lead_pool():
        raise RollError("No adversary allowed in the first slot.")
    if cfg.supporting and cfg.support_forced() and not cfg.support_pool():
        raise RollError("No adversary allowed in the second slot.")

    # extra board and a board apart: required, by the dice, or never. A
    # choice the dice made that leaves nothing in the window gives way to
    # the other one.
    def ways(state: int) -> list[bool]:
        if state == REQUIRED:
            return [True]
        if state == BLOCKED:
            return [False]
        first = rng.random() < 0.5
        return [first, not first]
    options: list[Candidate] = []
    extra = apart = False
    for extra in ways(cfg.extra_state):
        aparts = [a for a in ways(cfg.apart_state)
                  if not a or apart_possible(cfg, content, extra)]
        if cfg.apart_state == REQUIRED and not aparts:
            raise RollError("One board apart needs two boards or more, all balanced.")
        for apart in aparts:
            options = candidates(cfg, content, extra, apart)
            if options:
                break
        if options:
            break
    if not options:
        raise RollError(
            f"No adversary combination with difficulty {cfg.diff_min}-{cfg.diff_max}. "
            "Widen the range, allow more adversaries, open up scenarios "
            "or allow a supporting adversary.")

    cand = rng.choice(options)

    # --- Draw variants: at most one per spirit -------------------------------
    # Required spirits keep fixed seats, filled from the left in the order
    # they were marked; spirits pulled in only by a required aspect follow.
    # The drawn ones take the seats after them in random order.
    marked = [sid for sid, _ in cfg.seat_order(content)]
    order = [sid for sid in marked if sid in forced] \
        + [sid for sid in forced if sid not in marked]
    picked: list[PoolEntry] = [rng.choice(forced[sid]) for sid in order]
    fillers = rng.sample(sorted(free), n - len(picked))
    rng.shuffle(fillers)
    picked += [rng.choice(free[sid]) for sid in fillers]

    want = n + (1 if extra else 0)
    if len(cfg.boards) < want:
        raise RollError(
            f"Only {len(cfg.boards)} board(s) selected, {want} needed.")
    boards = rng.sample(cfg.boards, want)

    spirits = [e.spirit for e in picked]
    aspects = [e.aspect for e in picked if e.aspect]

    return Setup(
        spirits=spirits,
        required=order,
        boards=boards,
        candidate=cand,
        aspects=aspects,
        aspect_ids={a: (content.aspect_launch(a) or a) for a in aspects},
        progression=list(spirits) if cfg.progression else [],
        expansions=list(cfg.expansions),
        events=cfg.events,
        # which board lies apart - a spirit's or the extra board, by chance
        apart=boards[rng.randrange(want)] if apart else None,
    )
