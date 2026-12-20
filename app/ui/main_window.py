"""Main window - band on top, pool and sections in the middle, result below.

Top: a band with everything that is set once per evening - configuration,
the difficulty window, players with the extra board, expansions, events.

Middle left, the spirit pool: every spirit is a row with portrait, name and
three boxes for required / allowed / blocked, its aspects indented below it
with boxes of their own - in the game an aspect is a separate version of the
spirit and is drawn on its own.

Middle right, three sections: the map with a small island symbol per board,
the adversaries with "as first" and "as second" on tinted stripes, and the
scenarios as compact tags that scroll.

Across the foot of the window, the result band: one heading line, then the
rolled spirits as overlapping portraits with their boards below, adversary,
scenario, the difficulty and the buttons - all on one centre line.
"""
from __future__ import annotations

import html
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QPointF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QFileDialog, QFrame,
    QBoxLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMenu, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy,
    QGraphicsOpacityEffect, QStyle, QToolButton, QVBoxLayout, QWidget,
)

from .. import launcher, paths, storage
from ..model import (ALLOWED, BASE_PLAYERS, BLOCKED, MAX_PLAYERS, REQUIRED, Config, Content,
                     RollError, SIDE_NAMES,
                     Setup, board_neighbours, available_spirits, candidates,
                     events_ok, jagged_earth_ok, roll)
from ..version import APP_NAME, VERSION
from . import icons, seal
from .config_menu import ConfigPicker
from .island import IslandButton, IslandOverlay, Seat, render as render_island
from .motion import DieRoller, FlipOverlay, GoldCard, Lift, ShineClock, SlotNumber, DIE_BOX
from .style import ACC2, DIM, FG, LINE, OFF, PANEL2, QSS, WARN
from .widgets import (NAME_W, BoardToggle, BoxPaint, ElideLabel, FitLabel, faded, Chip, DualStateHeader,
                      DualStateRow, MarkAllBox, RangeSlider, SLOT_BG, board_art,
                      StateHeaderBar, StateRow, fill_icons, glyph_icon,
                      icon_label, pending_icons, SEAM_NAMES)

BAND_HEAD_H = 20          # header band: heading line
BAND_LINE_H = 30          # header band: each control line
BAND_GAP = 6
POOL_PAD = 4              # inner margin of a pool column
POOL_COL_W = 236 + NAME_W + POOL_PAD   # one pool column: exactly its rows
POOL_GAP = 10
RIGHT_MIN = 790           # map, adversaries and scenarios
SCEN_ROWS = 3             # scenario tags visible at least
SCEN_COLS = 1
MAP_ART_W = 62            # board pictures in the map
FOOT_H = 200              # the result band, open
FOOT_FOLDED_H = 74
CARDS_MAX = 1100          # area of the spirit cards
CARD_MAX = 250
CARD_GAP = 8
ADV_FIELD_W = 380         # adversary card in two halves
DIFF_FIELD_W = 104
CTRL_MIN = 300
CTRL_FOLDED_W = 640       # buttons in the folded band
ADV_PIC = 36              # flag in a half of the adversary card
INFO_PIC = 50             # adversary and scenario picture
CHIP_H = 26


# The layout follows the window, live while it is resized: three sizes.
# Small (most laptops at 125 %) and large (QHD) windows get their own set.
TIER_COMPACT_BELOW = 1840     # narrower: one pool column, a tighter band
TIER_WIDE_FROM = 2300         # wider: three pool columns, written-out band
_NORMAL = dict(pool_cols=2, band=(286, 334, 530, 186), band_margin=16,
               tri_col=50, tri_name=130, tri_heads=("R", "allowed", "blocked"),
               foot_h=200, map_h=50, map_art=62, adv_name=236,
               adv_w=380, diff_w=104, ctrl_min=300, ctrl_max=16777215,
               cards_max=1100, card_max=250, card_min=120,
               exp_short=False, prog="Power Progression", wide_text=False)
TIERS = {
    "compact": {**_NORMAL, "pool_cols": 1, "band": (194, 184, 432, 118),
                "band_margin": 10, "tri_col": 28, "tri_name": 124,
                "tri_heads": ("R", "a", "b"), "foot_h": 176, "map_h": 38,
                "map_art": 44, "adv_name": 184, "adv_w": 300, "diff_w": 98,
                "ctrl_min": 250, "ctrl_max": 330, "card_min": 74,
                "exp_short": True, "prog": "Progression"},
    "normal": _NORMAL,
    "wide": {**_NORMAL, "pool_cols": 3, "foot_h": 210, "adv_w": 600,
             "diff_w": 110, "ctrl_max": 380, "cards_max": 1500,
             "card_max": 270, "wide_text": True},
}
MIN_WINDOW = (1360, 680)

NO_SCENARIO = "__no_scenario__"   # key of the tag that stands for "none"


def say(lbl: QLabel, text: str) -> None:
    """Text into a message line - empty, the line takes no room at all."""
    lbl.setText(text)
    lbl.setVisible(bool(text))


def amp(text: str) -> str:
    """Qt reads '&' as a keyboard shortcut - doubling it protects against that."""
    return text.replace("&", "&&")


def hline() -> QFrame:
    f = QFrame()
    f.setObjectName("sep")
    f.setFrameShape(QFrame.Shape.HLine)
    return f


def vline() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.VLine)
    f.setStyleSheet(f"color: {LINE};")
    return f


# Which sign stands in front of which heading.
TRI_COL = 50        # the players group's three boxes
TRI_NAME_W = 130

SECTION_SIGN = {"CONFIGURATION": "config", "DIFFICULTY": "difficulty",
                "PLAYERS": "players", "EVENTS": "events", "EXPANSIONS": "expansions",
                "MAP": "map", "ADVERSARIES": "adversaries", "SCENARIOS": "scenarios",
                "SPIRITS & BOARDS": "spiritsboards",
                "ADVERSARY · SCENARIO": "adversaries", "Spirit pool": "pool"}


class HeadingLabel(QLabel):
    """A heading with its sign in front; text colour and font from the
    stylesheet, alignment as set."""

    GAP = 6

    def __init__(self, text: str, size: int = 16):
        super().__init__(text)
        kind = SECTION_SIGN.get(text)
        self._pix = seal.section_pixmap(kind, size) if kind else None
        self._size = size

    def sizeHint(self):                             # noqa: N802 (Qt)
        h = super().sizeHint()
        if self._pix is None:
            return h
        return QSize(h.width() + self._size + self.GAP, max(h.height(), self._size + 2))

    def minimumSizeHint(self):                      # noqa: N802 (Qt)
        return self.sizeHint()

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        if self._pix is None:
            super().paintEvent(event)
            return
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        r = self.contentsRect()
        fm = self.fontMetrics()
        text = self.text().replace("&&", "&")
        tw = fm.horizontalAdvance(text)
        total = self._size + self.GAP + tw
        al = self.alignment()
        if al & Qt.AlignmentFlag.AlignHCenter:
            x = r.left() + (r.width() - total) // 2
        elif al & Qt.AlignmentFlag.AlignRight:
            x = r.right() - total
        else:
            x = r.left()
        # text on the label's own baseline; the sign centred on the capitals
        base = r.top() + (r.height() + fm.ascent() - fm.descent()) // 2
        p.setPen(self.palette().color(self.foregroundRole()))
        p.setFont(self.font())
        p.drawText(x + self._size + self.GAP, base, text)
        cap_mid = base - fm.capHeight() / 2
        p.drawPixmap(int(x), int(round(cap_mid - self._size / 2)), self._pix)
        p.end()


def group_header(text: str) -> QLabel:
    lbl = HeadingLabel(text)
    lbl.setObjectName("grphdr")
    return lbl


def group_header_row(text: str, box: MarkAllBox) -> QWidget:
    """Group heading with its own mark-all box to the right of it."""
    w = QWidget()
    w.setObjectName("hdrbar")
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(6)
    lay.addWidget(group_header(text))
    lay.addSpacing(8)
    lay.addWidget(box, 0, Qt.AlignmentFlag.AlignVCenter)
    lay.addStretch(1)
    return w


def flat(text: str, slot) -> QPushButton:
    b = QPushButton(text)
    b.setObjectName("flat")
    b.clicked.connect(slot)
    return b


def section(title: str) -> tuple[QFrame, QVBoxLayout, QHBoxLayout]:
    """A framed section on the right: heading line plus body."""
    frame = QFrame()
    frame.setObjectName("sect")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(12, 7, 12, 8)
    lay.setSpacing(5)
    head = QHBoxLayout()
    head.setSpacing(10)
    head.addWidget(group_header(title))
    lay.addLayout(head)
    return frame, lay, head


def band_group(width: int = 0) -> tuple[QWidget, QVBoxLayout]:
    """One group of the top band."""
    w = QWidget()
    w.setObjectName("hdrbar")
    if width:
        w.setFixedWidth(width)
    lay = QVBoxLayout(w)
    lay.setContentsMargins(16, 0, 16, 0)
    lay.setSpacing(5)
    return w, lay


def scroll_column(inner: QWidget, min_h: int = 0) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(inner)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
    if min_h:
        area.setMinimumHeight(min_h)
    return area


class MainWindow(QMainWindow):

    def showEvent(self, event) -> None:          # noqa: N802 (Qt)
        """Show the window first, fill in the icons afterwards."""
        super().showEvent(event)
        if not self._icons_started:
            self._icons_started = True
            QTimer.singleShot(0, self._fill_icons)

    def _fill_icons(self) -> None:
        if fill_icons(12):
            QTimer.singleShot(0, self._fill_icons)

    def __init__(self, content: Content):
        super().__init__()
        self._icons_started = False
        self.content = content
        self.cfg: Config = storage.load_settings(content)
        self.setup: Setup | None = None
        self._shown: Setup | None = None    # the roll as the band shows it
        # Die letzten Wuerfe, neuester zuerst - ueberleben den Neustart.
        self.history: list[Setup] = storage.load_history()
        self.hist_pos = 0
        # The lock MUST come before the build-up: creating the widgets already
        # fires their signals, and read_widgets would then write the still
        # empty interface back into the configuration.
        self._loading = True
        self._refreshing = False
        self._players = 2
        self._folded = False

        # hold the button and sweep over state boxes: each one is ticked
        self._painter = BoxPaint(self)
        QApplication.instance().installEventFilter(self._painter)

        self.setWindowTitle(f"{APP_NAME} {VERSION}")
        self.setWindowIcon(seal.window_icon("app"))
        self.resize(1880, 1000)
        self.setMinimumSize(*MIN_WINDOW)     # smaller windows get the compact layout
        self._tier: str | None = None
        self._tt = TIERS["normal"]          # what the widgets are built with
        self.setStyleSheet(QSS)

        icons.assign_monograms(
            [(s.id, s.name) for s in content.spirits]
            + [(a.id, a.name) for a in content.adversaries]
            + [(s.id, s.name) for s in content.scenarios if s.id])

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._band())

        body = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(14, 8, 14, 8)
        body_lay.setSpacing(12)
        # The pool is as wide as its rows and no wider - every pixel beyond
        # that would only be empty paper; the sections on the right take it.
        gallery = self.gallery = self._gallery()
        body_lay.addWidget(gallery)
        body_lay.addWidget(self._right_column(), 1)
        outer.addWidget(body, 1)
        # The result is a band across the whole width - the widest thing in
        # the window, and the last thing before Steam.
        outer.addWidget(self._footer())

        # The island: a small button on the band's top edge, and the island
        # itself unfolding over everything above the band.
        self.island_ov = IslandOverlay(central)
        self.island_ov.on_closed = self._island_closed
        self._fold_for_island = False
        self.island_btn = IslandButton(central)
        self.island_btn.clicked.connect(self.on_island)
        self.island_btn.set_island(None)          # greyed out until a roll
        # The button follows its anchors too: they shift when the band's
        # layout settles (icons filled in, cards fitted) without the window
        # itself changing size.
        for w in (central, self.frm_result, self.blk_adv, self.ctl):
            w.installEventFilter(self)

        self._apply_tier(self._tier_for(self.width()))

        status = QLabel(self._status_text())
        status.setObjectName("mini")
        self.statusBar().addWidget(status, 1)

        # The configuration picked last time is the one shown again; the
        # settings themselves are the last state, so changes are not lost.
        self.current_profile: str | None = None
        self._profile_snapshot: dict | None = None
        last = storage.load_app_settings().get("last_profile")
        self.refresh_profiles(last)
        self.apply_config()
        if self.history:
            self._show_history(0)
        else:
            self._refresh_cards(force=True)
            self._update_history_buttons()

    # ---- three sizes of the layout, switched live
    @staticmethod
    def _tier_for(width: int) -> str:
        if width < TIER_COMPACT_BELOW:
            return "compact"
        return "wide" if width >= TIER_WIDE_FROM else "normal"

    def _layout_pool(self, n: int) -> None:
        """Deal the spirit blocks (a spirit with its aspects) out over n
        columns, each as near an equal share as whole blocks allow."""
        sizes = [1 + (len(self.content.aspects_for(row.key))
                      if body is not None else 0)
                 for row, body in self._pool_blocks]
        total, run = sum(sizes), 0
        for cl in self._pool_lays:
            while cl.count():
                cl.takeAt(0)
        for (row, body), size in zip(self._pool_blocks, sizes):
            col = min(n - 1, int((run + size / 2) * n / total))
            run += size
            self._pool_lays[col].addWidget(row)
            if body is not None:
                self._pool_lays[col].addWidget(body)
        for i, cl in enumerate(self._pool_lays):
            cl.addStretch(1)
            self._pool_cols[i].setVisible(i < n)
            self._pool_holders[i].setVisible(i < n)

    def _apply_tier(self, name: str) -> None:
        """Bring every size that depends on the window in line with it."""
        if name == self._tier:
            return
        first = self._tier is None
        self._tier = name
        tt = self._tt = TIERS[name]
        self.setUpdatesEnabled(False)
        try:
            # the band
            for g, width in zip(self._band_groups, tt["band"]):
                g.setFixedWidth(width)
            m = tt["band_margin"]
            for g in self._band_groups:
                g.layout().setContentsMargins(m, 0, m, 0)
            col = tt["tri_col"]
            for t, text in zip(self._tri_heads, tt["tri_heads"]):
                t.setText(text)
                t.setFixedWidth(col)
            for lbl, boxes in self._tri_parts:
                lbl.setFixedWidth(tt["tri_name"])
                for box in boxes:
                    box.setFixedWidth(col)
                    box.setStyleSheet("QCheckBox { margin-left: %dpx; }" % (col // 2 - 7))
            for e in self.content.expansions:
                c = self.chk_exp.get(e.id)
                if c is not None:
                    c.setText(amp(e.name.split(" (")[0] if tt["exp_short"] else e.name))
            self.chk_prog.setText(tt["prog"])

            # the pool
            n = tt["pool_cols"]
            self._layout_pool(n)
            self.gallery.setFixedWidth(
                n * POOL_COL_W + (n - 1) * POOL_GAP + 2
                + self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent))

            # map and adversaries
            for t in self.board_rows.values():
                t.set_height(tt["map_h"], tt["map_art"])
            for r in self.adv_rows.values():
                r.set_name_width(tt["adv_name"])
            self.adv_hdr.set_name_width(tt["adv_name"])
            self._adv_inner.layout().activate()
            self._adv_area.setMinimumWidth(
                self._adv_inner.sizeHint().width() + 4
                + self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent))
            wide = name == "wide"
            self._right_lay.setStretchFactor(self._right_below, 0 if wide else 1)
            self._right_lay.setStretch(self._right_lay.count() - 1, 1 if wide else 0)

            # the result band
            self.blk_spirits.setMaximumWidth(tt["cards_max"])
            self.blk_adv.setFixedWidth(tt["adv_w"])
            self.blk_diff.setFixedWidth(tt["diff_w"])
            self.ctl.setMinimumWidth(tt["ctrl_min"])
            written = tt["wide_text"]
            for half, tag in zip(self.adv_halves, ("1ST", "2ND")):
                half["tag"].setText(tag + (" ADVERSARY" if written else ""))
                half["sub"].setVisible(written)
            self.lbl_adv_none.setText("no second adversary" if written else "no 2nd")
            self.adv_none.setFixedWidth(150 if written else 78)
            self._set_folded(self._folded)
        finally:
            self.setUpdatesEnabled(True)
        if not first and self.setup is not None and not self._roll_failed:
            self._render_setup(self.setup)
        elif not first:
            self._refresh_cards(force=True)
        QTimer.singleShot(0, self._place_island)

    def _status_text(self) -> str:
        n = icons.have_real_images()
        b = icons.have_board_images()
        art = (f"{n} images and {b} boards from the game" if n or b
               else "drawn icons - the game's pictures: gear › fetch pictures")
        return f"User data: {paths.userdata_dir()}   ·   {art}"

    # ================================================== left: the gallery
    def _gallery(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        header = QHBoxLayout()
        header.setSpacing(12)
        title = HeadingLabel("Spirit pool", 22)
        title.setObjectName("title")
        header.addWidget(title)
        self.lbl_pool = QLabel("")
        self.lbl_pool.setObjectName("mini")
        header.addWidget(self.lbl_pool)
        header.addStretch(1)
        lay.addLayout(header)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        for text, slot in (("allow all", self.on_allow_all),
                           ("block all", self.on_block_all),
                           ("clear required", self.on_clear_required)):
            bar.addWidget(flat(text, slot))
        bar.addWidget(vline())
        self.chk_aspects = QCheckBox("Aspects")
        self.chk_aspects.toggled.connect(self.on_aspects_toggled)
        bar.addWidget(self.chk_aspects)
        self.chk_prog = QCheckBox("Power Progression")
        self.chk_prog.setToolTip("Power Progression")
        self.chk_prog.setToolTip(
            "A fixed card sequence instead of a choice: every spirit gets\n"
            "its predefined row of power cards. Takes decisions away and\n"
            "helps while learning an unfamiliar spirit.")
        self.chk_prog.toggled.connect(self.on_widget_changed)
        bar.addWidget(self.chk_prog)
        bar.addStretch(1)
        lay.addLayout(bar)

        self.lbl_spirit_warn = QLabel("")
        self.lbl_spirit_warn.setObjectName("warn")
        self.lbl_spirit_warn.setWordWrap(True)
        self.lbl_spirit_warn.setVisible(False)
        lay.addWidget(self.lbl_spirit_warn)

        # One heading per column, each exactly over its own column.
        heads = QHBoxLayout()
        heads.setContentsMargins(0, 0, 0, 0)
        heads.setSpacing(POOL_GAP)
        self.spirit_hdrs: list[StateHeaderBar] = []
        self._pool_holders: list[QWidget] = []
        for _ in range(3):
            holder = QWidget()
            holder.setObjectName("hdrbar")
            holder.setFixedWidth(POOL_COL_W)
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(POOL_PAD - 1, 0, 0, 0)
            hdr = StateHeaderBar(labels=("req", "allowed", "blocked"))
            hdr.apply_all.connect(self.on_spirits_mark_all)
            hl.addWidget(hdr)
            self.spirit_hdrs.append(hdr)
            self._pool_holders.append(holder)
            heads.addWidget(holder)
        heads.addStretch(1)
        lay.addLayout(heads)

        lay.addWidget(self._pool_list(), 1)
        return w

    def _pool_list(self) -> QScrollArea:
        """One row per spirit, its aspects indented underneath - set in two
        columns that scroll together. A spirit never parts from its aspects:
        the split falls between two spirits, as near the middle as it gets.

        An aspect is a version of the same spirit, so it belongs under it -
        but it is drawn on its own, which is why it carries its own three
        boxes instead of a single tick.
        """
        inner = QWidget()
        inner.setObjectName("hdrbar")
        cols_lay = QHBoxLayout(inner)
        cols_lay.setContentsMargins(0, 0, 0, 0)
        cols_lay.setSpacing(POOL_GAP)
        columns = []
        self._pool_cols: list[QWidget] = []
        for _ in range(3):
            col = QWidget()
            col.setObjectName("poolcol")
            col.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            col.setFixedWidth(POOL_COL_W)
            cl = QVBoxLayout(col)
            cl.setContentsMargins(POOL_PAD - 1, 2, 0, 2)
            cl.setSpacing(0)
            columns.append(cl)
            self._pool_cols.append(col)
            cols_lay.addWidget(col, 0, Qt.AlignmentFlag.AlignTop)
        cols_lay.addStretch(1)

        self.spirit_rows: dict[str, StateRow] = {}
        self.aspect_rows: dict[str, StateRow] = {}
        self.aspect_bodies: dict[str, QWidget] = {}

        # Each spirit with its aspects is one block; the blocks are dealt
        # out over the columns by _layout_pool, as many as the window takes.
        self._pool_lays = columns
        self._pool_blocks: list[tuple[QWidget, QWidget | None]] = []
        holder = QWidget()                   # parent until the first dealing
        holder.setObjectName("hdrbar")
        rows = QVBoxLayout(holder)
        for i, s in enumerate(self.content.spirits):
            names = self.content.aspects_for(s.id)
            row = StateRow(s.id, s.name, expandable=bool(names),
                           elements=self.content.elements_for(s.id))
            row.changed.connect(self.on_spirit_state)
            self.spirit_rows[s.id] = row
            rows.addWidget(row)

            if not names:
                self._pool_blocks.append((row, None))
                continue

            body = QWidget()
            body.setObjectName("hdrbar")
            body_lay = QVBoxLayout(body)
            body_lay.setContentsMargins(0, 0, 0, 2)
            body_lay.setSpacing(0)
            for name in names:
                asp = self.content.aspect(name)
                key = f"{s.id}_{asp.launch}" if asp else s.id
                arow = StateRow(f"aspect:{name}", name,
                                icon_size=26, indent=22,
                                icon_key=key if icons.has_image(key) else s.id)
                arow.changed.connect(self.on_aspect_state)
                self.aspect_rows[name] = arow
                body_lay.addWidget(arow)
            # Always open: folding them away only hid half the pool.
            # (Into the layout first: shown without a parent, the body would
            # flash up as a little window of its own.)
            rows.addWidget(body)
            body.setVisible(True)
            row.set_open(True)
            self.aspect_bodies[s.id] = body
            self._pool_blocks.append((row, body))
            row.toggled_open.connect(self.on_spirit_expand)

        self._layout_pool(2)
        holder.deleteLater()
        area = scroll_column(inner, 200)
        area.setFrameShape(QFrame.Shape.NoFrame)
        return area

    def on_spirit_expand(self, sid: str, on: bool) -> None:
        body = self.aspect_bodies.get(sid)
        if body is not None:
            body.setVisible(on)

    # ================================================== top: the band
    def _band(self) -> QWidget:
        """Everything that is set once per evening, side by side.

        Every group follows one grid: a heading line, then two control lines
        of the same height - so headings, first and second lines run straight
        across the whole band.
        """
        band = QFrame()
        band.setObjectName("band")
        lay = QHBoxLayout(band)
        lay.setContentsMargins(4, 6, 4, 8)
        lay.setSpacing(0)

        self._band_groups: list[QWidget] = []
        for builder, width in ((self._config_row, 286),
                               (self._difficulty, 334),
                               (self._players_group, 530),
                               (self._events_group, 186)):
            g, gl = band_group(width)
            gl.addWidget(builder())
            lay.addWidget(g)
            lay.addWidget(vline())
            self._band_groups.append(g)

        g, gl = band_group()
        gl.addWidget(self._expansions())
        lay.addWidget(g, 1)
        self._band_groups.append(g)
        return band

    @staticmethod
    def _band_lines(head: QWidget) -> tuple[QWidget, QVBoxLayout]:
        """A band group: heading line plus room for two control lines."""
        w = QWidget()
        w.setObjectName("hdrbar")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(BAND_GAP)
        head.setFixedHeight(BAND_HEAD_H)
        lay.addWidget(head)
        return w, lay

    @staticmethod
    def _band_line(*widgets, spacing: int = 4, stretch_last: bool = False) -> QWidget:
        line = QWidget()
        line.setObjectName("hdrbar")
        line.setFixedHeight(BAND_LINE_H)
        hl = QHBoxLayout(line)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(spacing)
        for i, wdg in enumerate(widgets):
            if isinstance(wdg, int):
                hl.addStretch(wdg)
            else:
                hl.addWidget(wdg)
        return line

    def _config_row(self) -> QWidget:
        w, lay = self._band_lines(group_header("CONFIGURATION"))

        # Saved configurations, their order and the field for a new one all
        # live in one drop-down panel.
        self.cfg_pick = ConfigPicker()
        self.cfg_pick.setMinimumWidth(130)
        self.cfg_pick.setFixedHeight(BAND_LINE_H)
        self.cfg_pick.selected.connect(self.on_profile_selected)
        self.cfg_pick.save_requested.connect(self.on_profile_save)
        self.cfg_pick.reordered.connect(self.on_profiles_reordered)

        # Everything that acts on configurations sits behind one button, so
        # the band stays two lines high and the list keeps its width.
        self.btn_more = QToolButton()
        self.btn_more.setText("⋯")
        self.btn_more.setToolTip("update, delete, reset, export, import")
        self.btn_more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.btn_more)
        self.act_update = menu.addAction("update the loaded configuration",
                                         self.on_profile_update)
        self.act_delete = menu.addAction("delete the loaded configuration",
                                         self.on_profile_delete)
        menu.addSeparator()
        menu.addAction("reset to the shipping state", self.on_reset)
        menu.addSeparator()
        menu.addAction("export…", self.on_export)
        menu.addAction("import…", self.on_import)
        self.btn_more.setMenu(menu)

        self.btn_settings = QToolButton()
        self.btn_settings.setText("⚙")
        self.btn_settings.setToolTip("settings - game folder")
        self.btn_settings.clicked.connect(self.on_settings)
        for b in (self.btn_more, self.btn_settings):
            b.setObjectName("bandtool")
            b.setFixedSize(BAND_LINE_H, BAND_LINE_H)
        lay.addWidget(self._band_line(self.cfg_pick, self.btn_more,
                                      self.btn_settings))

        # Second line: empty - until the settings differ from the loaded
        # configuration; then a dot and "update".
        self.dot_changed = QLabel()
        self.dot_changed.setFixedSize(8, 8)
        self.dot_changed.setStyleSheet("background: #c8952e; border-radius: 4px;")
        self.lbl_changed = QLabel("changed")
        self.lbl_changed.setObjectName("mini")
        self.btn_update = QPushButton("update")
        self.btn_update.setObjectName("updsmall")
        self.btn_update.setFixedHeight(26)
        self.btn_update.clicked.connect(self.on_profile_update)
        self.row_changed = self._band_line(self.dot_changed, self.lbl_changed, 1,
                                           self.btn_update, spacing=8)
        lay.addWidget(self.row_changed)
        return w

    def _difficulty(self) -> QWidget:
        head = QWidget()
        head.setObjectName("hdrbar")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(10)
        hl.addWidget(group_header("DIFFICULTY"))
        self.lbl_range = QLabel("")
        self.lbl_range.setObjectName("bandrange")
        hl.addWidget(self.lbl_range)
        hl.addStretch(1)
        w, lay = self._band_lines(head)

        self.sld_diff = RangeSlider(1, 28)      # easiest game 1, hardest 28
        self.sld_diff.changed.connect(self.on_range_changed)
        lay.addWidget(self._band_line(self.sld_diff))

        # One line: a long hint ends in "…" and stays whole in the tooltip.
        self.lbl_hint = ElideLabel("")
        self.lbl_hint.setObjectName("hint")
        self.lbl_hint.setSizePolicy(QSizePolicy.Policy.Ignored,
                                    QSizePolicy.Policy.Preferred)
        lay.addWidget(self._band_line(self.lbl_hint))
        lay.addStretch(1)
        return w

    def _tri_row(self, name: str, tip: str) -> tuple[QWidget, QButtonGroup]:
        """A name and the three boxes of the pool: required / allowed / blocked."""
        row = QWidget()
        row.setObjectName("hdrbar")
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(0)
        lbl = QLabel(name)
        lbl.setToolTip(tip)
        lbl.setFixedWidth(TRI_NAME_W)
        boxes = []
        self._tri_parts.append((lbl, boxes))
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setContentsMargins(0, 0, 10, 0)
        hl.addWidget(lbl)
        grp = QButtonGroup(self)
        grp.setExclusive(True)
        for state, obj, t in ((REQUIRED, "req", "Required - in every roll"),
                              (ALLOWED, "alw", "Allowed - the dice decide"),
                              (BLOCKED, "blk", "Blocked - never")):
            box = QCheckBox()
            box.setObjectName(obj)
            box.setToolTip(f"{name}: {t}")
            box.setFixedWidth(TRI_COL)
            box.setStyleSheet("QCheckBox { margin-left: %dpx; }" % (TRI_COL // 2 - 7))
            boxes.append(box)
            grp.addButton(box, state)
            hl.addWidget(box)
        grp.idToggled.connect(lambda _id, on: on and self.on_widget_changed())
        return row, grp

    def _players_group(self) -> QWidget:
        # heading line: PLAYERS, then the column titles over the boxes
        head = QWidget()
        head.setObjectName("hdrbar")
        hh = QHBoxLayout(head)
        hh.setContentsMargins(0, 0, 0, 0)
        hh.setSpacing(0)
        hh.addWidget(group_header("PLAYERS"))
        hh.addStretch(1)
        self._tri_parts: list[tuple[QLabel, list[QCheckBox]]] = []
        self._tri_heads: list[QLabel] = []
        for text in ("R", "allowed", "blocked"):
            t = QLabel(text)
            self._tri_heads.append(t)
            t.setObjectName("colhdr")
            t.setFixedWidth(TRI_COL)
            t.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
            hh.addWidget(t)
        w, lay = self._band_lines(head)
        self.grp_players = QButtonGroup(self)
        self.grp_players.setExclusive(True)
        buttons = []
        for n in range(1, MAX_PLAYERS + 1):
            b = QPushButton(str(n))
            b.setCheckable(True)
            b.setFixedSize(BAND_LINE_H - 2, BAND_LINE_H)
            b.setStyleSheet("QPushButton { padding: 0; }")
            self.grp_players.addButton(b, n)
            buttons.append(b)
        row_extra, self.grp_extra = self._tri_row(
            "extra board", "One board more than players - raises the difficulty")
        row_apart, self.grp_apart = self._tri_row(
            "one board apart",
            "One board lies apart as its own island, across the sea - a\n"
            "spirit's board or the extra board. The game calls it an\n"
            "archipelago (needs Jagged Earth); difficulty +1.")
        # the player buttons, then the two rows in a column of their own
        gap = QWidget()
        gap.setObjectName("hdrbar")
        gap.setFixedWidth(12)              # the buttons sit a little to the right
        lay.addWidget(self._band_line(gap, *buttons, 1, row_extra, spacing=5))
        lay.addWidget(self._band_line(1, row_apart))
        self.grp_players.idToggled.connect(self.on_players_changed)
        return w

    def _events_group(self) -> QWidget:
        """Events get a little group of their own."""
        w, lay = self._band_lines(group_header("EVENTS"))
        self.chk_events = QCheckBox("event cards")
        self.chk_events.setToolTip(
            "Event cards from Branch & Claw / Jagged Earth")
        self.chk_events.toggled.connect(self.on_widget_changed)
        lay.addWidget(self._band_line(self.chk_events, 1))
        note = ElideLabel("Branch & Claw, Jagged Earth")
        note.setObjectName("mini")
        note.setToolTip("Branch & Claw, Jagged Earth")
        note.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lay.addWidget(self._band_line(note, 1))
        return w

    def _expansions(self) -> QWidget:
        """Expansions set in columns; the all/none box sits right of the
        heading, captioned "all"."""
        self.exp_all = MarkAllBox("all", "all expansions on/off")
        self.exp_all.apply_all.connect(self.on_exp_all)
        w, lay = self._band_lines(group_header_row("EXPANSIONS", self.exp_all))

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(BAND_GAP)
        self.chk_exp: dict[str, QCheckBox] = {}
        # Two lines, filled down the columns, each as high as the control
        # lines of the other groups.
        rows = 2
        for i, e in enumerate(self.content.expansions):
            c = QCheckBox(amp(e.name))
            c.setToolTip(e.name)
            c.setFixedHeight(BAND_LINE_H)
            c.toggled.connect(self.on_widget_changed)
            self.chk_exp[e.id] = c
            grid.addWidget(c, i % rows, i // rows)
        grid.setColumnStretch((len(self.content.expansions) + rows - 1) // rows, 1)
        lay.addLayout(grid)
        return w

    # ================================================== right: three sections
    def _right_column(self) -> QWidget:
        w = QWidget()
        w.setMinimumWidth(RIGHT_MIN)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(self._map())
        # Adversaries and scenarios side by side: the adversaries as wide as
        # their rows, the scenarios in one column taking the rest.
        below = QHBoxLayout()
        below.setSpacing(8)
        below.addWidget(self._adversaries(), 0, Qt.AlignmentFlag.AlignTop)
        below.addWidget(self._scenarios(), 1)
        lay.addLayout(below, 1)
        # Wide window: everything at the top, the room below stays empty
        # instead of opening a gap between map and adversaries.
        self._right_lay, self._right_below = lay, below
        lay.addStretch(0)
        return w

    def _map(self) -> QWidget:
        frame, lay, header = section("MAP")
        self.lbl_boards = QLabel("")
        self.lbl_boards.setObjectName("mini")
        header.addWidget(self.lbl_boards)
        header.addStretch(1)
        for text, keys in (("A–F", list("ABCDEF")),
                           ("A–H", list("ABCDEFGH")),
                           ("thematic", [b.id for b in self.content.boards
                                         if b.group == "thematic"])):
            header.addWidget(flat(text, lambda _=False, k=keys: self.set_boards(k)))

        # One grid for every group: equal columns, so the boards of both
        # rows stand one above the other and the last one meets the edge.
        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(6)
        self.board_rows: dict[str, BoardToggle] = {}
        self.board_group_boxes: dict[str, MarkAllBox] = {}
        short = {"NorthEast": "NE", "NorthWest": "NW", "SouthEast": "SE",
                 "SouthWest": "SW", "East": "E", "West": "W"}
        cols = max(sum(1 for b in self.content.boards if b.group == g.key)
                   for g in self.content.board_groups)
        r = 0
        for grp in self.content.board_groups:
            members = [b for b in self.content.boards if b.group == grp.key]
            if not members:
                continue
            all_box = MarkAllBox("", f"all {grp.name} boards on/off")
            all_box.apply_all.connect(
                lambda on, k=grp.key: self.on_board_group_all(k, on))
            self.board_group_boxes[grp.key] = all_box

            lead = QWidget()
            lead.setObjectName("hdrbar")
            lead.setFixedWidth(84)
            ll = QHBoxLayout(lead)
            ll.setContentsMargins(0, 0, 0, 0)
            ll.setSpacing(6)
            ll.addWidget(all_box)
            label = QLabel(grp.name.lower())
            label.setObjectName("mini")
            ll.addWidget(label)
            ll.addStretch(1)
            grid.addWidget(lead, r, 0)
            for c, b in enumerate(members, start=1):
                t = BoardToggle(b.id, short.get(b.id, b.name.replace("Board ", "")),
                                MAP_ART_W)
                t.setToolTip(b.name)
                t.toggled.connect(lambda k, v: self.read_widgets())
                self.board_rows[b.id] = t
                grid.addWidget(t, r, c)
            if grp.difficulty and len(members) < cols:
                extra = QLabel(f"+{grp.difficulty} difficulty")
                extra.setObjectName("mini")
                grid.addWidget(extra, r, len(members) + 1)
            r += 1
        for c in range(1, cols + 1):
            grid.setColumnStretch(c, 1)
        lay.addLayout(grid)
        frame.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        return frame

    def _adversaries(self) -> QWidget:
        frame, lay, header = section("ADVERSARIES")
        self.lbl_adv_count = QLabel("")
        self.lbl_adv_count.setObjectName("mini")
        self.lbl_adv_count.setToolTip(
            "Second slot empty = one adversary only.\n"
            "R = required, a = allowed, b = blocked.")
        header.addWidget(self.lbl_adv_count)
        header.addStretch(1)
        # In the heading line, so the list below keeps every pixel of height.
        self.chk_lvl0 = QCheckBox("allow level 0")
        self.chk_lvl0.setToolTip(
            "Only the adversary's base rules, without a level")
        self.chk_lvl0.toggled.connect(self.on_widget_changed)
        header.addWidget(self.chk_lvl0)

        self.adv_hdr = DualStateHeader(("as first", "as second"))
        self.adv_hdr.apply_all.connect(self.on_adv_mark_all)
        lay.addWidget(self.adv_hdr)

        inner = QWidget()
        inner.setObjectName("hdrbar")
        rows = QVBoxLayout(inner)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(0)
        self.adv_rows: dict[str, DualStateRow] = {}
        for a in self.content.adversaries:
            r = DualStateRow(a.id, a.name, f"{a.diff(1)}–{a.diff(6)}")
            r.changed.connect(self.on_adversary_state)
            self.adv_rows[a.id] = r
            rows.addWidget(r)
        rows.addStretch(1)
        area = scroll_column(inner, 110)
        self._adv_area, self._adv_inner = area, inner
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setMaximumHeight(inner.sizeHint().height() + 2)
        # Room for the rows and for a scroll bar when the window is low.
        area.setMinimumWidth(inner.sizeHint().width() + 4 + self.style().pixelMetric(
            QStyle.PixelMetric.PM_ScrollBarExtent))
        lay.addWidget(area, 1)
        # Never narrower than its rows - the scenarios beside it give way.
        frame.setSizePolicy(QSizePolicy.Policy.Fixed,
                            QSizePolicy.Policy.Maximum)
        return frame

    def _scenarios(self) -> QWidget:
        frame, lay, header = section("SCENARIOS")
        self.lbl_scen = QLabel("")
        self.lbl_scen.setObjectName("mini")
        header.addWidget(self.lbl_scen)
        header.addStretch(1)
        header.addWidget(flat("all", self.on_scen_all))
        header.addWidget(flat("none", self.on_scen_none))

        inner = QWidget()
        inner.setObjectName("hdrbar")
        grid = QGridLayout(inner)
        grid.setContentsMargins(0, 0, 4, 0)
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        self.scen_rows: dict[str, Chip] = {}
        # "no scenario" is a choice of its own: ticked, it joins the draw like
        # any other, so a game may well come out without a scenario.
        entries = [(NO_SCENARIO, "no scenario", "+0", None)]
        entries += [(sc.id, sc.name, f"+{sc.difficulty}",
                     sc.id if icons.has_image(sc.id) else None)
                    for sc in self.content.scenarios if sc.id is not None]
        for i, (key, name, suffix, icon_key) in enumerate(entries):
            chip = Chip(key, name, suffix, icon_key=icon_key, compact=True)
            chip.toggled.connect(lambda k, v: self.read_widgets())
            self.scen_rows[key] = chip
            grid.addWidget(chip, i // SCEN_COLS, i % SCEN_COLS)
        for c in range(SCEN_COLS):
            grid.setColumnStretch(c, 1)

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(inner)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        # At least three rows on show; with room to spare, all of them.
        area.setMinimumHeight(SCEN_ROWS * CHIP_H + (SCEN_ROWS - 1) * 4 + 2)
        area.setMaximumHeight(inner.sizeHint().height() + 2)
        lay.addWidget(area, 1)
        # Grows with the window, but never taller than all its tags.
        m = lay.contentsMargins()
        frame.setMaximumHeight(area.maximumHeight() + m.top() + m.bottom()
                               + lay.spacing() + header.sizeHint().height() + 2)
        return frame

    # ------------------------------------------------------- the result band
    def _footer(self) -> QWidget:
        """The result as a band of cards across the window.

        One upright card per spirit - portrait and board side by side, the
        name below - then adversary and scenario, the difficulty, and the
        buttons on the right. The triangle folds the band to one line.
        """
        self.frm_result = QFrame()
        self.frm_result.setObjectName("footbar")
        out = QHBoxLayout(self.frm_result)
        out.setContentsMargins(20, 10, 20, 12)
        out.setSpacing(14)

        self.btn_fold = flat("▾", self.on_fold)
        self.btn_fold.setToolTip("fold the band away")
        self.btn_fold.setFixedSize(18, 22)
        self.btn_fold.setStyleSheet("padding: 0;")
        out.addWidget(self.btn_fold, 0, Qt.AlignmentFlag.AlignVCenter)

        # What the folded band shows instead of the cards.
        self.lbl_fold_sum = QLabel("")
        self.lbl_fold_sum.setObjectName("foldsum")
        self.lbl_fold_sum.setVisible(False)
        self.lbl_fold_sum.setSizePolicy(QSizePolicy.Policy.Ignored,
                                        QSizePolicy.Policy.Preferred)
        out.addWidget(self.lbl_fold_sum, 1)

        # ---- spirits and their boards
        self.blk_spirits = QWidget()
        self.blk_spirits.setObjectName("hdrbar")
        self.blk_spirits.setMaximumWidth(CARDS_MAX)
        sl = QVBoxLayout(self.blk_spirits)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(6)
        head = QHBoxLayout()
        head.setSpacing(10)
        head.addWidget(group_header("SPIRITS & BOARDS"))
        self.lbl_result_title = QLabel("")
        self.lbl_result_title.setObjectName("mini")
        head.addWidget(self.lbl_result_title)
        head.addStretch(1)
        sl.addLayout(head)
        self.cards_box = QWidget()
        self.cards_box.setObjectName("hdrbar")
        self.cards_lay = QHBoxLayout(self.cards_box)
        self.cards_lay.setContentsMargins(0, 0, 0, 0)
        self.cards_lay.setSpacing(CARD_GAP)
        sl.addWidget(self.cards_box, 1)
        out.addWidget(self.blk_spirits, 3)

        # ---- adversary and scenario: two cards on top of each other
        self.blk_adv = QWidget()
        self.blk_adv.setObjectName("hdrbar")
        self.blk_adv.setFixedWidth(ADV_FIELD_W)
        al = QVBoxLayout(self.blk_adv)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(6)
        al.addWidget(group_header("ADVERSARY · SCENARIO"))
        card = self._adversary_card()
        al.addWidget(card, 1)
        self.pic_scen, self.cap_scen, self.sub_scen, card = self._info_card()
        al.addWidget(card, 1)
        out.addWidget(self.blk_adv)

        # ---- the difficulty, large
        self.blk_diff = QWidget()
        self.blk_diff.setObjectName("hdrbar")
        self.blk_diff.setFixedWidth(DIFF_FIELD_W)
        dl = QVBoxLayout(self.blk_diff)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(6)
        h = group_header("DIFFICULTY")
        h.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        dl.addWidget(h)
        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(0, 0, 0, 0)
        # The number rolls in like the reels of a slot machine.
        self.lbl_diff = SlotNumber()
        cl.addWidget(self.lbl_diff)
        dl.addWidget(card, 1)
        out.addWidget(self.blk_diff)

        # ---- the buttons: Launch large, history and Roll below it
        ctl = self.ctl = QWidget()
        ctl.setObjectName("hdrbar")
        ctl.setMinimumWidth(CTRL_MIN)
        self.ctl_lay = QBoxLayout(QBoxLayout.Direction.TopToBottom, ctl)
        self.ctl_lay.setContentsMargins(0, 0, 0, 0)
        self.ctl_lay.setSpacing(8)

        small = QWidget()
        small.setObjectName("hdrbar")
        sml = QHBoxLayout(small)
        sml.setContentsMargins(0, 0, 0, 0)
        sml.setSpacing(2)
        sml.addStretch(1)
        self.btn_copy = QPushButton()
        self.btn_copy.setIcon(glyph_icon("link", 15, "#8c8068"))
        self.btn_copy.setToolTip("steam:// URL to the clipboard")
        self.btn_copy.clicked.connect(self.on_copy)
        self.btn_shortcut = QPushButton()
        self.btn_shortcut.setIcon(glyph_icon("out", 15, "#8c8068"))
        self.btn_shortcut.setToolTip(
            "Writes a clickable file to userdata/shortcuts "
            f"({launcher.shortcut_suffix()} on this system).")
        self.btn_shortcut.clicked.connect(self.on_shortcut)
        for b in (self.btn_copy, self.btn_shortcut):
            b.setObjectName("icon")
            b.setFixedSize(26, 22)
            sml.addWidget(b)
        self.ctl_lay.addWidget(small)

        grow = (QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.btn_launch = QPushButton("Launch in Steam")
        self.btn_launch.setObjectName("launch")
        self.btn_launch.setProperty("big", True)
        self.btn_launch.setIcon(glyph_icon("play", 32, "#f7f1e3"))
        self.btn_launch.setIconSize(QSize(32, 32))
        self.btn_launch.clicked.connect(self.on_launch)
        self.btn_launch.setSizePolicy(*grow)
        self.btn_launch.setMinimumHeight(40)
        self.ctl_lay.addWidget(self.btn_launch, 3)

        lower = QWidget()
        lower.setObjectName("hdrbar")
        lower.setSizePolicy(*grow)
        ll = QHBoxLayout(lower)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(8)
        seg = QFrame()
        seg.setObjectName("seg")
        segl = QHBoxLayout(seg)
        segl.setContentsMargins(4, 1, 4, 1)
        segl.setSpacing(0)
        self.btn_back = flat("◀", self.on_history_back)
        self.btn_back.setToolTip("one roll back")
        self.btn_back.setFixedWidth(26)
        segl.addWidget(self.btn_back)
        self.lbl_hist = QLabel("")
        self.lbl_hist.setObjectName("mini")
        self.lbl_hist.setMinimumWidth(30)
        self.lbl_hist.setAlignment(Qt.AlignmentFlag.AlignCenter)
        segl.addWidget(self.lbl_hist)
        self.btn_fwd = flat("▶", self.on_history_forward)
        self.btn_fwd.setToolTip("one roll forward")
        self.btn_fwd.setFixedWidth(26)
        segl.addWidget(self.btn_fwd)
        seg.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        ll.addWidget(seg)
        self.btn_roll = QPushButton("Roll a setup")
        self.btn_roll.setObjectName("secondary")
        self.btn_roll.setProperty("big", True)
        self.btn_roll.setIconSize(QSize(DIE_BOX, DIE_BOX))
        self.die = DieRoller(self.btn_roll)
        self.btn_roll.setDefault(True)
        self.btn_roll.clicked.connect(self.on_roll)
        self.btn_roll.setSizePolicy(*grow)
        self.btn_roll.setMinimumHeight(36)
        ll.addWidget(self.btn_roll, 1)
        self.ctl_lay.addWidget(lower, 2)
        out.addWidget(ctl, 1)
        for b in (self.btn_launch, self.btn_roll):
            Lift(b)

        # Stays invisible, but is still needed for copying. Messages go to
        # the status line - nothing ever adds a line to the band.
        self.txt_url = QPlainTextEdit(self.frm_result)
        self.txt_url.setReadOnly(True)
        self.txt_url.setVisible(False)

        self._card_sig = None
        self._card_w = 0
        self._band_msg: str | None = None     # a text instead of the cards
        self._roll_failed = False
        self._sum_tail: list[str] = []
        self.frm_result.setFixedHeight(FOOT_H)
        return self.frm_result

    def _info_card(self) -> tuple[QLabel, QLabel, QLabel, QFrame]:
        """Card with a round picture, a name and a line below it."""
        card = QFrame()
        card.setObjectName("card")
        lay = QHBoxLayout(card)
        lay.setContentsMargins(12, 4, 10, 4)
        lay.setSpacing(12)
        pic = QLabel()
        pic.setFixedSize(INFO_PIC, INFO_PIC)
        lay.addWidget(pic)
        text = QVBoxLayout()
        text.setSpacing(1)
        cap = QLabel("")
        cap.setObjectName("cardtitle")
        cap.setWordWrap(True)
        text.addStretch(1)
        text.addWidget(cap)
        sub = QLabel("")
        sub.setObjectName("mini")
        sub.setWordWrap(True)
        text.addWidget(sub)
        text.addStretch(1)
        lay.addLayout(text, 1)
        return pic, cap, sub, card

    def _adversary_card(self) -> QFrame:
        """The adversary card in two halves, 1st and 2nd: each with flag,
        name and its own level, so no level can be read against the wrong
        adversary. Without a second one the right half stays dashed."""
        card = QFrame()
        card.setObjectName("card")
        lay = QHBoxLayout(card)
        lay.setContentsMargins(5, 5, 5, 5)
        lay.setSpacing(6)
        self.adv_halves = []
        tags = []
        for slot, tag in (("lead", "1ST"), ("support", "2ND")):
            half = QFrame()
            half.setObjectName("advhalf")
            half.setStyleSheet("QFrame#advhalf { background: %s; border: 0;"
                               " border-radius: 7px; }" % SLOT_BG[slot])
            hl = QHBoxLayout(half)
            hl.setContentsMargins(8, 0, 8, 0)
            hl.setSpacing(8)
            pic = QLabel()
            pic.setFixedSize(ADV_PIC, ADV_PIC)
            hl.addWidget(pic)
            text = QVBoxLayout()
            text.setSpacing(0)
            text.addStretch(1)
            t = QLabel(tag)
            t.setObjectName("advtag")
            text.addWidget(t)
            tags.append(t)
            # Long names break at a word onto a second line instead of
            # being cut off ("Habsburg / Monarchy").
            name = FitLabel("")
            name.setObjectName("advname")
            name.setSizePolicy(QSizePolicy.Policy.Ignored,
                               QSizePolicy.Policy.Preferred)
            text.addWidget(name)
            # large window: the level written out under the name
            sub = QLabel("")
            sub.setObjectName("mini")
            sub.setVisible(False)
            text.addWidget(sub)
            text.addStretch(1)
            hl.addLayout(text, 1)
            lv = QVBoxLayout()
            lv.setSpacing(0)
            lv.addStretch(1)
            num = QLabel("")
            num.setObjectName("advlvl")
            num.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            lv.addWidget(num)
            cap = QLabel("level")
            cap.setObjectName("mini")
            cap.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            lv.addWidget(cap)
            lv.addStretch(1)
            hl.addLayout(lv)
            lay.addWidget(half, 1)
            self.adv_halves.append({"frame": half, "pic": pic, "name": name,
                                    "lvl": num, "cap": cap, "sub": sub, "tag": t})
        self.adv_none = QFrame()
        self.adv_none.setObjectName("advnone")
        self.adv_none.setStyleSheet("QFrame#advnone { background: transparent;"
                                    " border: 1.5px dashed #d6c9ab;"
                                    " border-radius: 7px; }")
        nl = QHBoxLayout(self.adv_none)
        none = self.lbl_adv_none = QLabel("no 2nd")
        none.setObjectName("mini")
        none.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nl.addWidget(none)
        # narrow, so a single adversary gets most of the width
        self.adv_none.setFixedWidth(78)
        lay.addWidget(self.adv_none)
        self._set_adversaries(None, None)
        return card

    def _set_adversaries(self, lead, support) -> None:
        """Fill the halves: each argument is (id, level) or None."""
        for half, entry in zip(self.adv_halves, (lead, support)):
            if entry is None:
                half["pic"].clear()
                half["name"].setText("")
                half["lvl"].setText("")
                half["sub"].setText("")
                half["cap"].setVisible(False)
                half["frame"].setToolTip("")
                continue
            aid, level = entry
            name = self.content.adversary_name(aid)
            half["pic"].setPixmap(icons.round_icon(aid, name, ADV_PIC,
                                                   kind="adversary"))
            half["name"].setText(amp(name))
            half["lvl"].setText(str(level))
            adv = next((a for a in self.content.adversaries if a.id == aid), None)
            half["sub"].setText(f"level {level} of 6 · difficulty {adv.diff(level)}"
                                if adv else "")
            half["cap"].setVisible(True)
            half["frame"].setToolTip(f"{name}, level {level}")
        has_second = support is not None
        self.adv_halves[1]["frame"].setVisible(has_second)
        self.adv_none.setVisible(not has_second)

    def _note(self, text: str) -> None:
        """A message after launching or copying - in the status line, for a
        while, so the result band never grows a line."""
        self.statusBar().showMessage(text, 12000)

    def _show_empty(self, text: str) -> None:
        """The band before the first roll, or after one that failed."""
        self._clear_slots()
        self._band_msg = text
        self._card_sig = "msg"
        self._shown = None
        lbl = QLabel(text)
        lbl.setObjectName("hint")
        lbl.setWordWrap(True)
        self.cards_lay.addWidget(lbl, 1)
        self.lbl_fold_sum.setText(text)

    def on_fold(self) -> None:
        self._set_folded(not self._folded)

    def _set_folded(self, folded: bool) -> None:
        self._folded = folded
        for w in (self.blk_spirits, self.blk_adv, self.blk_diff):
            w.setVisible(not folded)
        self.lbl_fold_sum.setVisible(folded)
        self.btn_fold.setText("▸" if folded else "▾")
        self.btn_fold.setToolTip("open the band" if folded
                                 else "fold the band away")
        # Folded, the buttons stand in one row - Roll, Launch, the icons.
        self.ctl_lay.setDirection(QBoxLayout.Direction.RightToLeft if folded
                                  else QBoxLayout.Direction.TopToBottom)
        self.ctl.setMaximumWidth(CTRL_FOLDED_W if folded else self._tt["ctrl_max"])
        self.frm_result.setFixedHeight(FOOT_FOLDED_H if folded else self._tt["foot_h"])

    def _animate_result(self, show: bool) -> None:
        """Used to be a drawer - now the band simply sits there."""
        self.frm_result.setVisible(True)

    def resizeEvent(self, event) -> None:           # noqa: N802 (Qt)
        super().resizeEvent(event)
        if hasattr(self, "frm_result") and self._tier_for(self.width()) != self._tier:
            QTimer.singleShot(0, lambda: self._apply_tier(self._tier_for(self.width())))
        QTimer.singleShot(0, self._fit_cards)
        QTimer.singleShot(0, self._place_island)

    def eventFilter(self, obj, event) -> bool:      # noqa: N802 (Qt)
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Move, QEvent.Type.Show) \
                and hasattr(self, "island_btn"):
            QTimer.singleShot(0, self._place_island)
        return super().eventFilter(obj, event)

    # ---- the island (mockup 43)
    def _place_island(self) -> None:
        """Button on the band's top edge, at the right end of the cards; the
        overlay covers everything above the band."""
        central = self.centralWidget()
        if central is None or not hasattr(self, "island_btn"):
            return
        top = self.frm_result.mapTo(central, QPoint(0, 0)).y()
        self.island_ov.setGeometry(0, 0, central.width(), max(0, top))
        anchor = self.ctl if self._folded else self.blk_adv
        x = anchor.mapTo(central, QPoint(0, 0)).x() - IslandButton.W - 12
        self.island_btn.move(x, top - IslandButton.H // 2)
        self.island_btn.raise_()

    def _update_island(self, items, extra) -> None:
        """Island data from the band as it stands; no button without a
        complete roll or with thematic boards (their map is printed)."""
        ok = bool(items) and all(i[0] == "real" for i in items)
        boards = [i[2] for i in items] + ([extra] if extra else [])
        river = bool(self.setup and self.setup.candidate.scenario == "TheGreatRiver")
        apart = self._apart_index(boards)
        mini = render_island(boards, 52, 42, river, pad=1, apart=apart) if ok else None
        if mini is None:
            self.island_btn.set_island(None)
            self.island_ov.close_island()
            self._place_island()
            return
        marked = [sid for sid, _ in self._required_seats()]
        seats = []
        for n, (_, sid, board, aspect) in enumerate(items, start=1):
            key, name, asp, elements = self._seat_info(sid, aspect)
            seats.append(Seat(board, self._board_short(board),
                              icons.round_icon(key, name, 96, elements=elements),
                              f"{name} ({asp})" if asp else name, sid in marked, n))
        if extra:
            seats.append(Seat(extra, self._board_short(extra), None, "extra board",
                              False, None))
        # the invaders: one fleet per adversary, its flag and its level
        fleet = []
        c = self.setup.candidate if self.setup else None
        if c and c.adversary:
            fleet.append((icons.picture(c.adversary), c.level))
            if c.support:
                fleet.append((icons.picture(c.support), c.support_level or 0))
        self.island_btn.set_island(mini[0])
        self.island_ov.set_island(boards, seats, river, fleet, apart)
        self._place_island()

    def _island_closed(self) -> None:
        self.island_btn.setChecked(False)
        if self._fold_for_island:
            self._fold_for_island = False
            self._set_folded(False)

    def on_island(self) -> None:
        if self.island_ov.isVisible() and self.island_ov.anim.endValue() == 1.0:
            self.island_ov.close_island()
            self.island_btn.setChecked(False)
            return
        # Small window: the band folds to one line while the island is open,
        # so the island gets the height - Roll and Launch stay in reach.
        self._fold_for_island = self._tier == "compact" and not self._folded
        if self._fold_for_island:
            self._set_folded(True)
        self._place_island()
        c = self.island_btn.geometry().center()
        self.island_btn.setChecked(True)
        self.island_ov.open_from(QPointF(c.x(), c.y()))
        self.island_btn.raise_()          # the button stays on top, it closes too

    def _fit_cards(self) -> None:
        """Cards follow the width of their area; rebuilt only on a change."""
        if self._card_width() != self._card_w:
            self._refresh_cards(force=True)

    # ---- what the band shows: rolled seats, required spirits, empty seats
    def _seat_info(self, sid: str, aspect: str | None) -> tuple:
        """Picture key, name, aspect and elements of one spirit."""
        key = sid
        if aspect:
            a = self.content.aspect(aspect)
            launch = f"{sid}_{a.launch}" if a else ""
            if launch and icons.has_image(launch):
                key = launch
        return (key, self.content.spirit_name(sid), aspect,
                self.content.elements_for(sid))

    def _required_seats(self) -> list[tuple[str, str | None]]:
        """Spirits with a fixed seat, in marking order (see Config.seat_order);
        what an expansion that is off brings along has no seat."""
        return self._eff().seat_order(self.content)

    def _eff(self) -> Config:
        """The configuration as the dice see it (expansions applied)."""
        return self.cfg.effective(self.content)

    def _show_availability(self) -> None:
        """Entries of an expansion that is off fade out and cannot be
        changed; their states stay as they are for when it comes back."""
        exp = set(self.cfg.expansions)
        sig = tuple(sorted(exp))
        if sig == getattr(self, "_avail_sig", None):
            return
        self._avail_sig = sig
        has = self.content.has

        def mark(w: QWidget, ok: bool, need: str) -> None:
            w.setEnabled(ok)
            if ok:
                w.setGraphicsEffect(None)
                if w.property("needtip"):
                    w.setToolTip("")
                    w.setProperty("needtip", False)
            else:
                fade = QGraphicsOpacityEffect(w)
                fade.setOpacity(0.35)
                w.setGraphicsEffect(fade)
                w.setToolTip(f"needs {need}")
                w.setProperty("needtip", True)

        for sid, row in self.spirit_rows.items():
            mark(row, has("spirit", sid, exp), self.content.needs_text("spirit", sid))
        for name, row in self.aspect_rows.items():
            mark(row, has("aspect", name, exp), self.content.needs_text("aspect", name))
        for aid, row in self.adv_rows.items():
            mark(row, has("adversary", aid, exp),
                 self.content.needs_text("adversary", aid))
        for key, chip in self.scen_rows.items():
            sid = None if key == NO_SCENARIO else key
            mark(chip, has("scenario", sid, exp), self.content.needs_text("scenario", sid))
        for bid, tile in self.board_rows.items():
            mark(tile, has("board", bid, exp), self.content.needs_text("board", bid))
        je = jagged_earth_ok(exp)
        for lbl, _boxes in self._tri_parts:
            mark(lbl.parentWidget(), je, "Jagged Earth")
        # a second adversary and 5-6 spirits come with Jagged Earth, too
        for row in self.adv_rows.values():
            stripe = next(iter(row.boxes["support"].values())).parentWidget()
            if row.isEnabled() or je:
                mark(stripe, je, "Jagged Earth")
        hdr_stripe = next(iter(self.adv_hdr.boxes["support"].values())).parentWidget()
        mark(hdr_stripe, je, "Jagged Earth")
        for n in range(BASE_PLAYERS + 1, MAX_PLAYERS + 1):
            mark(self.grp_players.button(n), je, "Jagged Earth")
        if not je and self._players > BASE_PLAYERS:
            QTimer.singleShot(0, lambda: self.grp_players.button(BASE_PLAYERS).click())
        mark(self.chk_events, events_ok(exp), "Branch & Claw or Jagged Earth")

    def _compose(self) -> tuple[list[tuple], str | None, bool]:
        """The seats as the band shows them, the extra board, and whether an
        empty extra-board card belongs at the end.

        Required spirits take the first seats in the order they were marked:
        rolled ones as normal cards, ones not in the roll yet as pale cards
        with a question mark. The rest of the roll fills the seats after
        them, and seats nobody has rolled for stay empty.
        """
        s = self.setup
        rolled = []
        n = len(s.spirits) if s else 0
        if s:
            for sid, board in zip(s.spirits, s.boards):
                aspect = next((a for a in s.aspects
                               if a in self.content.aspects_for(sid)), None)
                rolled.append((sid, board, aspect))
        seats_req = self._required_seats()
        marked = [sid for sid, _ in seats_req]
        by_id = {r[0]: r for r in rolled}
        items: list[tuple] = []
        for sid, asp in seats_req[:self.cfg.players]:
            items.append(("real", *by_id[sid]) if sid in by_id
                         else ("pending", sid, None, asp))
        for r in rolled:
            if r[0] not in marked and len(items) < self.cfg.players:
                items.append(("real", *r))
        while len(items) < self.cfg.players:
            items.append(("empty", None, None, None))
        extra = s.boards[n] if s and len(s.boards) > n else None
        open_extra = self._eff().extra_board and not extra
        return items, extra, open_extra

    def _card_count(self) -> int:
        items, extra, open_extra = self._compose()
        return len(items) + (1 if extra or open_extra else 0)

    def _card_width(self) -> int:
        n = self._card_count()
        if not n:
            return 0
        tt = self._tt
        avail = self.cards_box.width() if self.cards_box.width() > 50 else tt["cards_max"]
        return max(tt["card_min"], min(tt["card_max"], (avail - CARD_GAP * (n - 1)) // n))

    def _refresh_cards(self, force: bool = False) -> None:
        """Bring the cards in line with roll, player count and required
        spirits. Launch works only when every card is a rolled spirit."""
        if self.setup is None and (self._roll_failed or not self._required_seats()):
            # Nothing to show but a sentence: before the first roll, or the
            # reason a roll failed.
            if self._card_sig != "msg":
                self._show_empty(self._band_msg or "Nothing rolled yet")
            self._shown = None
            if hasattr(self, "island_btn"):
                self._update_island([], None)
            self._set_result_enabled(False)
            return
        items, extra, open_extra = self._compose()
        sig = (tuple(i[:3] for i in items), extra, open_extra,
               self._card_width())
        if sig == self._card_sig and not force:
            return
        self._card_sig = sig
        self._build_cards(items, extra, open_extra)
        self._real_seats = {(i[1], i[3]) for i in items if i[0] == "real"}
        if hasattr(self, "island_btn"):
            self._update_island(items, extra)

        # The roll as the band shows it - the only thing Launch may start.
        s = self.setup
        ready = s is not None and all(i[0] == "real" for i in items)
        if ready:
            spirits = [i[1] for i in items]
            aspects = [i[3] for i in items if i[3]]
            self._shown = replace(
                s, spirits=spirits,
                boards=[i[2] for i in items] + ([extra] if extra else []),
                required=[x for x, _ in self._required_seats() if x in spirits],
                aspects=aspects,
                aspect_ids={a: v for a, v in s.aspect_ids.items() if a in aspects},
                progression=list(spirits) if s.progression else [])
            self.txt_url.setPlainText(launcher.steam_url(self._shown))
        else:
            self._shown = None
            self.txt_url.setPlainText("")
        self._set_result_enabled(ready)
        tip = ("" if ready else
               "Roll again first - the band has seats without a rolled spirit.")
        self.btn_launch.setToolTip(tip)

        # What the folded band shows in place of the cards.
        parts = []
        for kind, sid, board, aspect in items:
            if kind == "real":
                name = self.content.spirit_name(sid)
                parts.append(f"{name} ({aspect}) · {self._board_short(board)}"
                             if aspect else f"{name} · {self._board_short(board)}")
            elif kind == "pending":
                parts.append(f"{self.content.spirit_name(sid)} · ?")
        summary = "   ·   ".join(parts + self._sum_tail
                                 + ([f"extra board {extra}"] if extra else []))
        self.lbl_fold_sum.setText(amp(summary))
        self.lbl_fold_sum.setToolTip(summary)

    def _build_cards(self, items, extra, open_extra) -> None:
        """One upright card per seat, then the extra board.

        Every card follows the same grid - picture line, two name lines, one
        line below - all of fixed height and from the top, so portraits and
        boards stand at the same place whatever the names or aspects say.
        """
        self._clear_cards()
        cw = self._card_w = self._card_width()
        # narrow cards (many players in a small window): the portrait alone,
        # the board as a letter underneath - the island shows its shape
        tiny = cw < 116
        pz, bz, fz = ((72, 92, 14) if cw >= 230 else
                      (64, 80, 13.5) if cw >= 190 else
                      (48, 52, 11) if tiny else (54, 62, 12.5))
        # a spirit a required aspect pulls in counts as required, too
        marked = [sid for sid, _ in self._required_seats()]
        sides = self._board_sides(items, extra)
        for seat, (kind, sid, board, aspect) in enumerate(items, start=1):
            if kind == "empty":
                ring = QLabel()
                ring.setFixedSize(pz, pz)
                ring.setStyleSheet("border: 1.5px dashed #c9b996;"
                                   f" border-radius: {pz // 2}px;")
                card = self._card(cw, pz, fz, "cardx", [ring],
                                  f'<span style="color: {OFF}">player {seat}</span>',
                                  "not rolled yet")
                card.setToolTip("not rolled yet - roll again to fill this seat")
                self.cards_lay.addWidget(card)
                continue
            key, name, aspect, elements = self._seat_info(sid, aspect)
            pending = kind == "pending"
            pic = QLabel()
            px = icons.round_icon(key, name, pz, elements=elements)
            pic.setPixmap(faded(px) if pending else px)
            art = QLabel()
            if pending:
                art.setPixmap(board_art("?", bz, faded=True, letter="?",
                                        height=pz))
                art.setToolTip("board comes with the next roll")
            else:
                art.setPixmap(board_art(board, bz, letter=self._board_short(board),
                                        height=pz,
                                        edges=tuple((sd, k) for sd, _, k in sides[seat - 1])))
                art.setToolTip(self._board_tip(board, sides[seat - 1], items, extra))
            required = sid in marked
            colour = OFF if pending else (ACC2 if required else FG)
            tail = (f' <span style="font-weight: 500; color: {DIM}">'
                    f'({html.escape(aspect)})</span>') if aspect else ""
            card = self._card(cw, pz, fz, "cardpale" if pending
                              else "gold" if required else "card",
                              [pic] if tiny else [pic, art],
                              f'<span style="color: {colour}">{html.escape(name)}'
                              f'</span>{"" if tiny else tail}',
                              ("required" if tiny else "required · not rolled yet")
                              if pending else
                              (f"board {self._board_short(board)}" if tiny else ""))
            full = f"{name} ({aspect})" if aspect else name
            card.setToolTip(full + ("  ·  required" if required else "")
                            + ("  ·  roll again to place it" if pending else ""))
            # who sits here - a required spirit that was already on a
            # rolled card stays still on the next roll
            card.seat_key = None if pending else (sid, items[seat - 1][3])
            card.fixed = required and not pending
            if not pending and self.setup and board == self.setup.apart:
                self._mark_apart(card)
            self.cards_lay.addWidget(card)
        if open_extra:
            ring = QLabel()
            ring.setPixmap(board_art("?", bz, faded=True, height=pz))
            card = self._card(cw, pz, fz, "cardx", [ring],
                              f'<span style="color: {OFF}">extra board</span>',
                              "not rolled yet")
            self.cards_lay.addWidget(card)
        if extra:
            art = QLabel()
            art.setPixmap(board_art(extra, bz, letter=self._board_short(extra),
                                    height=pz,
                                    edges=tuple((sd, k) for sd, _, k in sides[len(items)])))
            art.setToolTip(self._board_tip(extra, sides[len(items)], items, extra))
            card = self._card(cw, pz, fz, "cardx", [art],
                              f'<span style="color: {DIM}">extra board</span>', "")
            if self.setup and extra == self.setup.apart:
                self._mark_apart(card)
            self.cards_lay.addWidget(card)
        self.cards_lay.addStretch(1)

    @staticmethod
    def _mark_apart(card: QWidget) -> None:
        """A small mark in the card's corner: this board lies apart."""
        tag = QLabel("APART", card)
        tag.setStyleSheet("QLabel { background: #1d5b8a; color: #f7f1e3; border-radius: 7px;"
                          " padding: 0 6px; font-size: 7.5pt; font-weight: 700; }")
        tag.setToolTip("This board lies apart as its own island, across the sea")
        tag.adjustSize()
        tag.move(card.width() - tag.width() - 6, 6)
        tag.raise_()

    def _board_sides(self, items, extra) -> list[list[tuple[int, int]]]:
        """Per card: the edges where the next board lies, as the game joins
        the boards in URL order (no layout parameter). Thematic boards keep
        their printed map, so they get no edges."""
        boards = [i[2] for i in items] + ([extra] if extra else [])
        n = len(boards)
        if any(b and (self.content.board(b) is None
                      or self.content.board(b).group != "balanced")
               for b in boards):
            return [[] for _ in range(n)]
        river = bool(self.setup and self.setup.candidate.scenario == "TheGreatRiver")
        return board_neighbours(n, river, self._apart_index(boards))

    def _apart_index(self, boards: list[str]) -> int | None:
        """Where in the band's boards the one apart sits, if any."""
        a = self.setup.apart if self.setup else None
        return boards.index(a) if a and a in boards else None

    def _board_tip(self, board, sides, items, extra) -> str:
        b = self.content.board(board)
        lines = [b.name if b else board]
        names = [i[2] for i in items] + ([extra] if extra else [])
        for side, other, seam in sorted(sides):
            nb = names[other] if other < len(names) else None
            who = (self._board_short(nb) if nb else "?") + (
                "  (extra board)" if extra and other == len(items) else
                f"  (player {other + 1})")
            colour = SEAM_NAMES[seam % len(SEAM_NAMES)]
            lines.append(f"{SIDE_NAMES[side]} edge ({colour})  →  {who}")
        return "\n".join(lines)

    @staticmethod
    def _card(cw: int, pz: int, fz: float, obj: str, pictures: list,
              name_html: str, below: str) -> QFrame:
        """The common card: the picture line has a fixed height and sits at
        the top, so portraits and boards never move; the text below takes
        as many lines as it needs."""
        # A required spirit's card is golden and catches a passing shine.
        card = GoldCard() if obj == "gold" else QFrame()
        if obj != "gold":
            card.setObjectName(obj)
        card.setFixedWidth(cw)
        v = QVBoxLayout(card)
        v.setContentsMargins(6, 9, 6, 6)
        v.setSpacing(5)
        top = QWidget()
        top.setObjectName("hdrbar")
        top.setFixedHeight(pz)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(8)
        tl.addStretch(1)
        for p in pictures:
            tl.addWidget(p, 0, Qt.AlignmentFlag.AlignVCenter)
        tl.addStretch(1)
        v.addWidget(top)
        name = QLabel(name_html)
        name.setObjectName("cardname")
        name.setTextFormat(Qt.TextFormat.RichText)
        name.setStyleSheet(f"font-size: {fz}px;")
        name.setWordWrap(True)
        name.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        v.addWidget(name)
        if below:
            sub = QLabel(below)
            sub.setObjectName("mini")
            sub.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            v.addWidget(sub)
        v.addStretch(1)
        return card

    @staticmethod
    def _board_short(bid: str) -> str:
        return {"NorthEast": "NE", "NorthWest": "NW", "SouthEast": "SE",
                "SouthWest": "SW", "East": "E", "West": "W"}.get(bid, bid)

    def _clear_cards(self) -> None:
        while self.cards_lay.count():
            item = self.cards_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                # Out of the band at once, not only at the next turn of the
                # event loop: two quick rolls would otherwise overlap.
                w.setParent(None)
                w.deleteLater()


    # --------------------------------------------------- config <-> interface
    def apply_config(self) -> None:
        self._loading = True
        cfg = self.cfg
        for sid, row in self.spirit_rows.items():
            row.set_state(cfg.spirit_states.get(sid, BLOCKED))
        for name, row in self.aspect_rows.items():
            row.set_state(cfg.aspect_states.get(name, BLOCKED))
            row.setEnabled(cfg.aspects)
        for key, row in self.scen_rows.items():
            row.set_checked(self._scen_value(key) in cfg.scenarios)
        for aid, row in self.adv_rows.items():
            row.set_state("lead", cfg.adversary_states.get(aid, BLOCKED))
            row.set_state("support", cfg.support_states.get(aid, BLOCKED))
        for bid, row in self.board_rows.items():
            row.set_checked(bid in cfg.boards)
        self._players = cfg.players
        b = self.grp_players.button(cfg.players)
        if b is not None:
            b.setChecked(True)
        self.grp_extra.button(cfg.extra_state).setChecked(True)
        self.grp_apart.button(cfg.apart_state).setChecked(True)
        self.sld_diff.set_values(cfg.diff_min, cfg.diff_max)
        self.chk_lvl0.setChecked(cfg.allow_level_0)
        for eid, box in self.chk_exp.items():
            box.setChecked(eid in cfg.expansions)
        self.chk_events.setChecked(cfg.events)
        self.chk_prog.setChecked(cfg.progression)
        self.chk_aspects.setChecked(cfg.aspects)
        self._sync_supporting()
        self._loading = False
        self._refresh_required_limit()
        self._refresh_visibility()
        self.update_hint()

    def read_widgets(self) -> None:
        if self._loading:
            return
        cfg = self.cfg
        cfg.scenarios = [self._scen_value(k)
                         for k, r in self.scen_rows.items() if r.is_checked()]
        cfg.boards = [b.id for b in self.content.boards
                      if self.board_rows[b.id].is_checked()]
        cfg.players = self._players
        if len(cfg.effective(self.content).seat_order(self.content)) > cfg.players:
            # spirits and required aspects alike: the ones marked last go
            cut = cfg.trim_required(self.content)
            self._show_states()
            names = ", ".join(self._entry_name(k) for k in cut)
            self._note(f"{cfg.players} player(s): {names} back to allowed "
                       "(marked last).")
        # More players free the locked "required" boxes again, fewer lock
        # them - every time, not only after a cut.
        self._refresh_required_limit()
        cfg.extra_state = self.grp_extra.checkedId() if self.grp_extra.checkedId() >= 0 else BLOCKED
        cfg.apart_state = self.grp_apart.checkedId() if self.grp_apart.checkedId() >= 0 else BLOCKED
        cfg.diff_min, cfg.diff_max = self.sld_diff.values()
        cfg.allow_level_0 = self.chk_lvl0.isChecked()
        self._sync_supporting()
        cfg.expansions = [eid for eid, box in self.chk_exp.items() if box.isChecked()]
        cfg.events = self.chk_events.isChecked()
        cfg.progression = self.chk_prog.isChecked()
        cfg.aspects = self.chk_aspects.isChecked()
        storage.save_settings(cfg)
        self.update_hint()


    def on_widget_changed(self, *_: object) -> None:
        self.read_widgets()

    def on_range_changed(self, lo: int, hi: int) -> None:
        self.cfg.diff_min, self.cfg.diff_max = lo, hi
        self.read_widgets()

    def on_players_changed(self, n: int, checked: bool) -> None:
        if not checked:
            return
        self._players = n
        self.read_widgets()

    def _reflect_mark_all(self) -> None:
        """Let every header box show what its rows currently say."""
        cfg = self.cfg
        states = [cfg.spirit_states.get(s.id, BLOCKED)
                  for s in self.content.spirits]
        states += [cfg.aspect_states.get(a.name, BLOCKED)
                   for a in self.content.aspects]
        for hdr in self.spirit_hdrs:
            hdr.reflect(sum(1 for st in states if st == BLOCKED), len(states))

        n_adv = len(self.content.adversaries)
        for slot, states in (("lead", cfg.adversary_states),
                             ("support", cfg.support_states)):
            blocked = sum(1 for a in self.content.adversaries
                          if states.get(a.id, BLOCKED) == BLOCKED)
            self.adv_hdr.reflect(slot, blocked, n_adv)

        for grp in self.content.board_groups:
            box = self.board_group_boxes.get(grp.key)
            if box is None:
                continue
            members = [b.id for b in self.content.boards if b.group == grp.key]
            box.reflect(sum(1 for b in members if b in cfg.boards), len(members))
        self.exp_all.reflect(len(cfg.expansions), len(self.content.expansions))

    def update_hint(self) -> None:
        self._show_availability()
        self._reflect_mark_all()
        cfg = self._eff()           # counted as the dice see it
        n = len(candidates(cfg, self.content))
        req = len(cfg.seat_order(self.content))
        # An aspect is a spirit version of its own: it counts even when the
        # base spirit is blocked.
        drawable = len(available_spirits(cfg, self.content))
        need = cfg.players + (1 if cfg.extra_board else 0)
        if n:
            text = f"{n} adversary combination{'' if n == 1 else 's'} fit in"
        else:
            text = ("No combination in this window - widen the range, allow "
                    "more adversaries or open up scenarios.")
        if req > cfg.players:
            text += f"   ·   {req} required spirits for {cfg.players} players"
        if len(cfg.boards) < need:
            text += f"   ·   only {len(cfg.boards)} board(s) for {need}"
        self.lbl_hint.setText(text)
        self.lbl_range.setText(f"{cfg.diff_min}–{cfg.diff_max}")

        missing = cfg.players - drawable
        if missing > 0:
            what = ("one spirit or aspect more" if missing == 1
                    else f"{missing} spirits or aspects more")
            self.lbl_spirit_warn.setText(
                f"Too few spirits: {drawable} selectable, but {cfg.players} "
                f"players. Please allow {what} - otherwise nothing can be "
                "rolled.")
            self.lbl_spirit_warn.setVisible(True)
        else:
            self.lbl_spirit_warn.setVisible(False)

        pool_text = f"{drawable} drawable"
        if req:
            pool_text += f" · {req} required"
        if cfg.aspects:
            pool_text += f" · {len(cfg.allowed_aspects())} aspects allowed"
        self.lbl_pool.setText(pool_text)
        self.lbl_scen.setText(f"{len(cfg.scenarios)} ticked"
                              if cfg.scenarios else "none ticked - no scenario")
        self.lbl_boards.setText(f"{len(cfg.boards)} selected")
        adv = f"{len(cfg.lead_pool())} for slot 1"
        adv += (f" · {len(cfg.support_pool())} for slot 2" if cfg.supporting
                else " · no second one")
        self.lbl_adv_count.setText(adv)
        # Player count, extra board and required spirits show in the band
        # straight away.
        self._refresh_cards()
        self._refresh_changed()

    # -------------------------------------------------------- spirit actions
    def _entry_name(self, key: str) -> str:
        """Readable name of a required_order entry."""
        if key.startswith(Config.ASPECT):
            return key[len(Config.ASPECT):]
        return self.content.spirit_name(key)

    def _show_states(self) -> None:
        """Rows follow the configuration again (after a release)."""
        self._loading = True
        for sid, row in self.spirit_rows.items():
            row.set_state(self.cfg.spirit_states.get(sid, BLOCKED))
        for name, row in self.aspect_rows.items():
            row.set_state(self.cfg.aspect_states.get(name, BLOCKED))
        self._loading = False

    def _make_room(self, spirit: str | None, new_name: str) -> None:
        """A newly required spirit or aspect needs a seat: with every seat
        taken, one entry goes back to allowed - the one marked last on a
        click, the oldest one during a sweep."""
        eff = self._eff()           # a mark out of play takes no seat
        seats = [sid for sid, _ in eff.seat_order(self.content)]
        if spirit in seats or len(seats) < self.cfg.players \
                or not eff.required_order:
            return
        # A click swaps out the entry marked last; a sweep down the column
        # pushes out the oldest, so the golden boxes follow the hand.
        last = eff.required_order[0 if getattr(self, "_sweeping", False)
                                  else -1]
        if last.startswith(Config.ASPECT):
            self.cfg.set_aspect(last[len(Config.ASPECT):], ALLOWED)
        else:
            self.cfg.set_spirit(last, ALLOWED)
        self._show_states()
        self._note(f"{self.cfg.players} player(s): {self._entry_name(last)} back "
                   f"to allowed, {new_name} is required now.")

    def _one_mark_per_spirit(self, sid: str | None, keep: str) -> bool:
        """A spirit takes one seat and shows one golden box: the spirit
        itself or one of its aspects. Marking one sets the others of the
        same spirit back to allowed. keep: the entry being marked ("" for
        the spirit, else the aspect's name). Returns whether anything moved."""
        moved = False
        if sid is None:
            return False
        if keep and self.cfg.spirit_states.get(sid) == REQUIRED:
            self.cfg.set_spirit(sid, ALLOWED)
            moved = True
        for other in self.content.aspects_for(sid):
            if other != keep and self.cfg.aspect_states.get(other) == REQUIRED:
                self.cfg.set_aspect(other, ALLOWED)
                moved = True
        return moved

    def on_spirit_state(self, sid: str, state: int) -> None:
        fresh = state == REQUIRED and self.cfg.spirit_states.get(sid) != REQUIRED
        if fresh:
            self._one_mark_per_spirit(sid, "")
            self._make_room(sid, self.content.spirit_name(sid))
        self.cfg.set_spirit(sid, state)
        if fresh:
            self._show_states()          # the boxes follow, this one included
        storage.save_settings(self.cfg)
        self._refresh_required_limit()
        self._refresh_visibility()
        self.update_hint()

    def _refresh_required_limit(self) -> None:
        """The required boxes stay clickable - a click on a full set swaps
        out the spirit marked last (see on_spirit_state)."""
        for row in self.spirit_rows.values():
            row.boxes[REQUIRED].setEnabled(True)

    def _trim_required(self) -> list[str]:
        return self.cfg.trim_required(self.content)

    def _refresh_visibility(self) -> None:
        """Every row stays in place - a blocked spirit is struck through, not
        hidden, so the list never jumps around under the cursor."""
        for row in self.spirit_rows.values():
            row.setVisible(True)
        for row in self.aspect_rows.values():
            row.setVisible(True)

    def _set_all_spirits(self, fn) -> None:
        for s in self.content.spirits:
            self.cfg.spirit_states[s.id] = fn(s, self.cfg.spirit_states.get(s.id,
                                                                            BLOCKED))
        self.apply_config()
        storage.save_settings(self.cfg)

    def on_allow_all(self) -> None:
        self._set_all_spirits(lambda s, cur: cur if cur == REQUIRED else ALLOWED)

    def on_block_all(self) -> None:
        """Everything off - the aspects too while aspects are switched on."""
        if self.cfg.aspects:
            self._set_all_aspects(lambda a, cur: BLOCKED)
        self._set_all_spirits(lambda s, cur: BLOCKED)

    def on_spirits_mark_all(self, state: int) -> None:
        """Column box above the spirit pool: set every row at once.

        Allowed keeps the required entries - they are allowed anyway and would
        otherwise be lost with one click. Aspects follow along, they sit in
        the same column.
        """
        if state == ALLOWED:
            self._set_all_spirits(lambda s, cur: cur if cur == REQUIRED else ALLOWED)
            self._set_all_aspects(lambda a, cur: cur if cur == REQUIRED else ALLOWED)
        else:
            self._set_all_spirits(lambda s, cur: BLOCKED)
            self._set_all_aspects(lambda a, cur: BLOCKED)

    def on_adv_mark_all(self, slot: str, state: int) -> None:
        """Column box above one adversary column."""
        target = (self.cfg.adversary_states if slot == "lead"
                  else self.cfg.support_states)
        for a in self.content.adversaries:
            target[a.id] = state
        self._loading = True
        for aid, row in self.adv_rows.items():
            row.set_state(slot, target.get(aid, BLOCKED))
        self._loading = False
        self._sync_supporting()
        storage.save_settings(self.cfg)
        self.update_hint()

    def on_board_group_all(self, key: str, on: bool) -> None:
        members = [b.id for b in self.content.boards if b.group == key]
        keep = [b for b in self.cfg.boards if b not in members]
        self.cfg.boards = keep + (members if on else [])
        self.apply_config()
        storage.save_settings(self.cfg)

    def on_exp_all(self, on: bool) -> None:
        self.cfg.expansions = [e.id for e in self.content.expansions] if on else []
        self.apply_config()
        storage.save_settings(self.cfg)

    def on_only_verified(self) -> None:
        self._set_all_spirits(lambda s, cur: ALLOWED if s.verified else BLOCKED)

    def on_clear_required(self) -> None:
        """Every required entry goes back to allowed - aspects too, they
        hold a seat just like a spirit."""
        self._set_all_aspects(lambda a, cur: ALLOWED if cur == REQUIRED else cur)
        self._set_all_spirits(lambda s, cur: ALLOWED if cur == REQUIRED else cur)

    # -------------------------------------------------------- aspect actions
    def on_aspects_toggled(self, on: bool) -> None:
        self.cfg.aspects = on
        for row in self.aspect_rows.values():
            row.setEnabled(on)
        storage.save_settings(self.cfg)
        self._refresh_visibility()
        self.update_hint()

    def on_aspect_state(self, key: str, state: int) -> None:
        name = key.split(":", 1)[1]
        fresh = state == REQUIRED and self.cfg.aspect_states.get(name) != REQUIRED
        if fresh:
            sid = self.content.spirit_of_aspect(name)
            # one golden box per spirit: neither the plain spirit nor another
            # of its aspects stays required beside this one
            self._one_mark_per_spirit(sid, name)
            if self.cfg.aspects:
                self._make_room(sid, name)
        self.cfg.set_aspect(name, state)
        if fresh:
            self._show_states()
        storage.save_settings(self.cfg)
        self._refresh_visibility()
        self.update_hint()

    def _set_all_aspects(self, fn) -> None:
        for a in self.content.aspects:
            self.cfg.aspect_states[a.name] = fn(a,
                                                self.cfg.aspect_states.get(a.name,
                                                                           BLOCKED))
        self._loading = True
        for name, row in self.aspect_rows.items():
            row.set_state(self.cfg.aspect_states.get(name, BLOCKED))
        self._loading = False
        storage.save_settings(self.cfg)
        self._refresh_visibility()
        self.update_hint()

    def on_aspects_all(self) -> None:
        self._set_all_aspects(lambda a, cur: cur if cur == REQUIRED else ALLOWED)

    def on_aspects_none(self) -> None:
        self._set_all_aspects(lambda a, cur: BLOCKED)

    # ----------------------------------------------------- adversary actions
    def _sync_supporting(self) -> None:
        """No separate switch: a second adversary happens when one is marked."""
        self.cfg.supporting = bool(self.cfg.support_pool())

    def on_adversary_state(self, aid: str, slot: str, state: int) -> None:
        if slot == "lead":
            self.cfg.adversary_states[aid] = state
        else:
            self.cfg.support_states[aid] = state
        self._sync_supporting()
        storage.save_settings(self.cfg)
        self.update_hint()

    @staticmethod
    def _scen_value(key: str) -> str | None:
        """The tag's key as the configuration stores it - None for 'none'."""
        return None if key == NO_SCENARIO else key

    def on_scen_none(self) -> None:
        self.cfg.scenarios = []
        self.apply_config()
        storage.save_settings(self.cfg)

    def on_scen_all(self) -> None:
        self.cfg.scenarios = [None] + [s.id for s in self.content.scenarios
                                       if s.id]
        self.apply_config()
        storage.save_settings(self.cfg)

    def set_boards(self, keys: list[str]) -> None:
        self.cfg.boards = list(keys)
        self.apply_config()
        storage.save_settings(self.cfg)

    # --------------------------------------------------------------- profiles
    def refresh_profiles(self, select: str | None = None) -> None:
        """Fill the picker; select names the loaded configuration."""
        profiles = storage.load_profiles()
        if select is not None and select not in profiles:
            select = None
        self.current_profile = select
        raw = profiles.get(select) if select else None
        self._profile_snapshot = (Config.from_dict(raw, self.content).to_dict()
                                  if raw else None)
        self.cfg_pick.set_names(list(profiles), select)
        app = storage.load_app_settings()
        if app.get("last_profile") != select:
            app["last_profile"] = select
            storage.save_app_settings(app)
        self._update_profile_buttons()

    def _update_profile_buttons(self) -> None:
        real = self.current_profile is not None
        self.act_update.setEnabled(real)
        self.act_delete.setEnabled(real)
        self._refresh_changed()

    def _refresh_changed(self) -> None:
        """Dot and "update" while the settings differ from the loaded one."""
        if not hasattr(self, "row_changed"):
            return
        snap = getattr(self, "_profile_snapshot", None)
        changed = snap is not None and self.cfg.to_dict() != snap
        for wdg in (self.dot_changed, self.lbl_changed, self.btn_update):
            wdg.setVisible(changed)
        if changed:
            name = self.btn_update.fontMetrics().elidedText(
                self.current_profile, Qt.TextElideMode.ElideRight, 140)
            self.btn_update.setText(f"update ‘{name}’")
            self.btn_update.setToolTip(
                f"save the current settings into ‘{self.current_profile}’")
            self.btn_update.setFixedWidth(self.btn_update.sizeHint().width())

    def on_profiles_reordered(self, names: list) -> None:
        profiles = storage.load_profiles()
        ordered = {n: profiles[n] for n in names if n in profiles}
        ordered.update({n: v for n, v in profiles.items() if n not in ordered})
        storage.save_profiles(ordered)
        self.cfg_pick.set_names(list(ordered), self.current_profile)

    def on_settings(self) -> None:
        from .settings_dialog import SettingsDialog
        SettingsDialog(self).exec()

    def _pmsg(self, text: str) -> None:
        """Messages about configurations go to the status line - the band
        keeps its height."""
        self._note(text)

    def on_profile_selected(self, name: str) -> None:
        """Picking a configuration loads it at once."""
        cfg = storage.get_profile(name, self.content)
        if cfg is None:
            return
        self.cfg = cfg
        self.refresh_profiles(name)
        self.apply_config()
        storage.save_settings(self.cfg)
        self._pmsg(f"'{name}' loaded.")

    def on_profile_save(self, name: str = "") -> None:
        self.read_widgets()
        name = (name or "").strip()
        if not name:
            self._pmsg("Enter a name first.")
            return
        if storage.put_profile(name, self.cfg):
            self.refresh_profiles(name)
            self._pmsg(f"'{name}' saved.")
        else:
            self._pmsg("Saving did not work.")

    def on_profile_update(self) -> None:
        self.read_widgets()
        name = self.current_profile
        if not name or not storage.load_profiles().get(name):
            self._pmsg("No configuration loaded.")
            return
        if storage.put_profile(name, self.cfg):
            self.refresh_profiles(name)
            self._pmsg(f"'{name}' updated.")
        else:
            self._pmsg("Updating did not work.")

    def on_profile_delete(self) -> None:
        name = self.current_profile
        if not name or not storage.load_profiles().get(name):
            self._pmsg("Nothing to delete.")
            return
        if not seal.ask(self, "Delete", f"Delete configuration '{name}'?", "trash"):
            return
        storage.delete_profile(name)
        self.refresh_profiles(None)
        self._pmsg(f"'{name}' deleted.")

    def on_reset(self) -> None:
        if not seal.ask(self, "Reset", "Reset all settings to the shipping state?"
                        "\n\nSaved configurations are kept.", "reset"):
            return
        self.cfg = Config.default(self.content)
        self.apply_config()
        storage.save_settings(self.cfg)
        # the band starts empty too: no roll, no history
        if self.island_btn.isChecked():
            self.on_island()
        self.setup = None
        self.history = []
        self.hist_pos = 0
        storage.save_history(self.history)
        self._band_msg = None
        self._roll_failed = False
        self._update_history_buttons()
        self._refresh_cards(force=True)
        self._pmsg("Shipping state restored.")

    def on_export(self) -> None:
        self.read_widgets()
        start = str(paths.userdata_dir() / "si-randomizer-config.json")
        path = seal.file_dialog(self, "Export configurations", start, "export",
                                "save", "JSON (*.json)")
        if not path:
            return
        ok = storage.export_all(Path(path), self.cfg)
        self._pmsg("Exported." if ok else "Export did not work.")

    def on_import(self) -> None:
        path = seal.file_dialog(self, "Import configurations",
                                str(paths.userdata_dir()), "import", "open",
                                "JSON (*.json)")
        if not path:
            return
        count, current = storage.import_all(Path(path), self.content)
        if current is not None:
            self.cfg = current
            self.apply_config()
            storage.save_settings(self.cfg)
        self.refresh_profiles(self.current_profile)
        self._pmsg(f"{count} configuration(s) imported.")

    # ---------------------------------------------------------------- rolling
    def on_roll(self) -> None:
        self.read_widgets()
        self.statusBar().clearMessage()
        try:
            self.setup = roll(self._eff(), self.content)
        except RollError as exc:
            self.setup = None
            self._roll_failed = True
            self._show_empty(str(exc))
            self.lbl_result_title.setText("not possible")
            self.lbl_result_title.setStyleSheet(f"color: {WARN};")
            self.lbl_diff.setText("")
            self.txt_url.setPlainText("")
            self._set_result_enabled(False)
            self._update_history_buttons()
            self._animate_result(True)
            return

        self.history.insert(0, self.setup)
        del self.history[storage.HISTORY_MAX:]
        self.hist_pos = 0
        storage.save_history(self.history)
        self.die.roll()
        # required spirits already rolled before keep still this time
        self._stay = set(getattr(self, "_real_seats", set()))
        self._render_setup(self.setup, animate=True)
        self.island_ov.sail_again()

    # ------------------------------------------------------------- History
    def _show_history(self, pos: int) -> None:
        """Put an earlier roll back on screen - nothing is rolled again."""
        if not 0 <= pos < len(self.history):
            return
        self.hist_pos = pos
        self.setup = self.history[pos]
        self.statusBar().clearMessage()
        self._render_setup(self.setup)

    def on_history_back(self) -> None:
        self._show_history(self.hist_pos + 1)

    def on_history_forward(self) -> None:
        self._show_history(self.hist_pos - 1)

    def _update_history_buttons(self) -> None:
        n = len(self.history)
        self.btn_back.setEnabled(self.hist_pos + 1 < n)
        self.btn_fwd.setEnabled(self.hist_pos > 0)
        self.lbl_hist.setText(f"{self.hist_pos + 1}/{n}" if n else "")

    def _render_setup(self, s: Setup, animate: bool = False) -> None:
        """Adversary, scenario and difficulty of a roll; the cards follow
        from roll, player count and required spirits (_refresh_cards)."""
        self._band_msg = None
        self._roll_failed = False
        self.lbl_result_title.setText("" if self.hist_pos == 0
                                      else "earlier roll")
        self.lbl_result_title.setStyleSheet("")
        if animate:
            self.lbl_diff.roll_to(s.difficulty)
        else:
            self.lbl_diff.setText(str(s.difficulty))

        self._clear_slots()
        tail = []
        c = s.candidate
        adv = self.content.adversary_name(c.adversary)
        self._set_adversaries((c.adversary, c.level),
                              (c.support, c.support_level) if c.support else None)
        tail.append(f"{adv} {c.level}" + (
            f" + {self.content.adversary_name(c.support)} {c.support_level}"
            if c.support else ""))

        name = self.content.scenario_name(c.scenario)
        events = "events on" if s.events else "events off"
        if c.scenario:
            sc = next((x for x in self.content.scenarios if x.id == c.scenario),
                      None)
            self.pic_scen.setPixmap(icons.round_icon(c.scenario, name, INFO_PIC))
            self.pic_scen.setStyleSheet("")
            self.cap_scen.setText(amp(name))
            more = " difficulty" if self._tt["wide_text"] else ""
            self.sub_scen.setText(f"+{sc.difficulty}{more} · {events}" if sc else events)
            tail.append(name)
        else:
            self.pic_scen.clear()
            self.pic_scen.setStyleSheet(
                f"border: 1.5px dashed #b5a37d; border-radius: {INFO_PIC // 2}px;")
            self.cap_scen.setText("no scenario")
            self.sub_scen.setText(events)
        self.pic_scen.setToolTip(name)
        self._sum_tail = tail

        self._refresh_cards(force=True)
        self._update_history_buttons()
        self._animate_result(True)
        if animate:
            self._flip_cards()

    def _flip_cards(self) -> None:
        """After a roll the cards lie face down and turn over one by one."""
        if self._folded or not self.isVisible():
            return
        old = getattr(self, "_flip", None)
        if old is not None:
            try:
                old.deleteLater()
            except RuntimeError:
                pass
        self.cards_lay.activate()
        cards = [self.cards_lay.itemAt(i).widget() for i in range(self.cards_lay.count())]
        cards = [c for c in cards if isinstance(c, QFrame)]
        stay = getattr(self, "_stay", set())
        still = {i for i, c in enumerate(cards)
                 if getattr(c, "fixed", False) and getattr(c, "seat_key", None) in stay}
        for i, c in enumerate(cards):
            if isinstance(c, GoldCard):
                c.quiet = i in still        # no shine on a card that stays
        turning = len(cards) - len(still)
        if turning:
            self._flip = FlipOverlay(self.cards_box, cards, QColor(PANEL2), still)
            # Once the cards lie face up, the light passes over the golden ones.
            ShineClock.get().flash(FlipOverlay.FLIP_MS
                                   + FlipOverlay.STAGGER_MS * max(0, turning - 1) + 60)

    def _set_result_enabled(self, on: bool) -> None:
        for b in (self.btn_launch, self.btn_shortcut, self.btn_copy):
            b.setEnabled(on)
        self.lbl_diff.setVisible(self.setup is not None
                                 and bool(self.lbl_diff.text()))

    def _clear_slots(self) -> None:
        """Empty the band - cards out, pictures blank, captions gone."""
        self._card_sig = None
        self._clear_cards()
        self._set_adversaries(None, None)
        self.pic_scen.clear()
        self.pic_scen.setStyleSheet("")
        self.pic_scen.setToolTip("")
        for lbl in (self.cap_scen, self.sub_scen):
            lbl.setText("")
        self.lbl_fold_sum.setText("")

    # --------------------------------------------------------------- launching
    def on_launch(self) -> None:
        if not self._shown:
            return
        ok, msg = launcher.launch(self._shown)
        if ok:
            msg += "  Steam should be closed - if the game is already " \
                   "running it discards the URL."
        self._note(msg)

    def on_shortcut(self) -> None:
        if not self._shown:
            return
        try:
            path = launcher.write_shortcut(self._shown, paths.shortcuts_dir(),
                                           self.content)
        except OSError as exc:
            self._note(f"Writing did not work: {exc}")
            return
        self._note(f"Saved: {path}")
        launcher.reveal(path)

    def on_copy(self) -> None:
        if not self._shown:
            return
        QApplication.clipboard().setText(launcher.steam_url(self._shown))
        self._note("steam:// URL is in the clipboard.")
