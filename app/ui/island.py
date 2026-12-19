"""The rolled boards put together as the game joins them (mockup 43).

A small button sits on the top edge of the result band and shows the island
in miniature. Pressed, the island unfolds in the middle of the window, with
each spirit on its board and a sea around it; everything above the band
fades back. A click anywhere or Esc folds it away again.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from PySide6.QtCore import (QElapsedTimer, QPointF, QRectF, Qt, QTimer,
                            QVariantAnimation, QEasingCurve)
from PySide6.QtGui import (QColor, QFont, QImage, QPainter, QPainterPath, QPen,
                           QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import QAbstractButton, QWidget

from ..model import island_layout, layout_pairs
from .. import paths
from . import icons
from .style import ACC2, DIM, FG, OFF

_CORNERS: dict = {}
_HULL: dict = {}             # silhouette extremes, for the true bounds


_GEOM_FILE = "board-geometry.json"
_geom: dict | None = None        # bid -> {"stamp", "corners", "hull"}


def _geom_cache() -> dict:
    """Corners and outline of each board, kept on disk: the pictures do not
    change, so they are measured once, not on every start."""
    global _geom
    if _geom is None:
        import json
        try:
            _geom = json.loads((paths.art_dir() / _GEOM_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _geom = {}
    return _geom


def _save_geom() -> None:
    import json
    try:
        paths.art_dir().mkdir(parents=True, exist_ok=True)
        (paths.art_dir() / _GEOM_FILE).write_text(json.dumps(_geom), encoding="utf-8")
    except OSError:
        pass


def _board_stamp(bid: str) -> str | None:
    """Which picture file a board comes from, with size and date: a new
    picture (after fetching again) is measured afresh."""
    for suffix in icons.SUFFIXES:
        f = icons.boards_dir() / f"{bid}{suffix}"
        if f.is_file():
            st = f.stat()
            return f"{f}:{st.st_size}:{int(st.st_mtime)}"
    return None


def board_corners(bid: str) -> list[QPointF] | None:
    """Top-left, top-right, bottom-right, bottom-left of a balanced board
    picture. The boards are 60-degree rhombi with the ocean on the left; the
    corners come from the silhouette (top-left follows from the other three)."""
    if bid in _CORNERS:
        return _CORNERS[bid]
    stamp = _board_stamp(bid)
    known = _geom_cache().get(bid)
    if stamp and known and known.get("stamp") == stamp:
        _CORNERS[bid] = [QPointF(*p) for p in known["corners"]]
        _HULL[bid] = [QPointF(*p) for p in known["hull"]]
        return _CORNERS[bid]
    src = icons.board_image(bid)
    if src is None:
        _CORNERS[bid] = None
        return None
    a = src.toImage().convertToFormat(QImage.Format.Format_Alpha8)
    w, h = a.width(), a.height()
    # Only the outline can hold an extreme point: per row the leftmost and
    # the rightmost solid pixel are enough.
    pts = []
    for y in range(0, h, 2):
        row = [x for x in range(0, w, 2) if a.pixelColor(x, y).alpha() > 128]
        if row:
            pts.append((row[0], y))
            if row[-1] != row[0]:
                pts.append((row[-1], y))
    if not pts:
        _CORNERS[bid] = None
        return None

    def ext(dx, dy):
        return max(pts, key=lambda q: q[0] * dx + q[1] * dy)
    tr, br, bl = ext(1, -0.15), ext(1, 1), ext(-1, 1)
    tl = (tr[0] + bl[0] - br[0], tr[1] + bl[1] - br[1])
    corners = [tl, tr, br, bl]
    # The painted rim reaches past the rhombus; these points keep the art
    # inside its box whatever way the board is turned.
    hull = [ext(math.cos(a), math.sin(a))
            for a in (i * math.pi / 32 for i in range(64))]
    _CORNERS[bid] = [QPointF(*p) for p in corners]
    _HULL[bid] = [QPointF(*p) for p in hull]
    if stamp:
        _geom_cache()[bid] = {"stamp": stamp, "corners": corners, "hull": hull}
        _save_geom()
    return _CORNERS[bid]


def _side(c: list[QPointF], s: int) -> tuple[QPointF, QPointF]:
    return c[s], c[(s + 1) % 4]


APART_GAP = 0.45            # sea between a board apart and its island, in board sides
APART_CLEAR = 0.3           # and at least this much to any other board


def placements(boards: list[str], great_river: bool = False,
               apart: int | None = None) -> list[QTransform] | None:
    """Board picture -> island coordinates, board 0 left as it is. None when
    a board has no picture (thematic or missing). A board apart faces its
    island ocean side to ocean side, with a strait between them."""
    corners = [board_corners(b) for b in boards]
    if any(c is None for c in corners):
        return None
    pairs = layout_pairs(len(boards), great_river, apart)
    tf: dict[int, QTransform] = {0: QTransform()}
    both = pairs + [(b, sb, a, sa) for a, sa, b, sb in pairs]
    changed = True
    while changed:
        changed = False
        for a, sa, b, sb in both:
            if a in tf and b not in tf:
                p, q = (tf[a].map(x) for x in _side(corners[a], sa))
                r, s = _side(corners[b], sb)
                ang = math.atan2(p.y() - q.y(), p.x() - q.x()) \
                    - math.atan2(s.y() - r.y(), s.x() - r.x())
                rot = QTransform().rotateRadians(ang)
                rr = rot.map(r)
                t = QTransform()
                t.translate(q.x() - rr.x(), q.y() - rr.y())
                if sa == 3 and sb == 3:
                    # ocean to ocean: out across the sea
                    dx, dy = q.x() - p.x(), q.y() - p.y()
                    ln = math.hypot(dx, dy) or 1.0
                    t.translate(dy / ln * ln * APART_GAP, -dx / ln * ln * APART_GAP)
                tf[b] = rot * t
                changed = True
    if len(tf) != len(boards):
        return None
    if apart is not None and len(boards) > 1:
        _clear_apart(tf, boards, apart, corners)
    # Turn the whole island the way the game's new-game screen shows it:
    # one board lies upright (ocean to the left), see _root.
    if pairs:
        m = tf[_root(pairs, apart, len(boards))]
        turn = QTransform().rotateRadians(-math.atan2(m.m12(), m.m11()))
        tf = {i: t * turn for i, t in tf.items()}
    return [tf[i] for i in range(len(boards))]


def _strait(pairs, apart: int | None) -> int | None:
    """The board the board apart faces across the sea."""
    if apart is None:
        return None
    return next((b for a, sa, b, sb in pairs if a == apart and sa == 3), None)


def _root(pairs, apart: int | None, n: int) -> int:
    """The board the game leaves upright: the first board; with a board
    apart, that board, unless it faces the first board of an island of two
    or more boards (fits the game's screen in all twelve screenshots)."""
    other = _strait(pairs, apart)
    if other is None or (other == 0 and n > 2):
        return 0
    return apart


def _clear_apart(tf: dict, boards: list[str], apart: int, corners) -> None:
    """The board apart touches nothing: push it out to sea, away from the
    rest, until a strait lies between it and every other board."""
    side = math.hypot(corners[apart][1].x() - corners[apart][0].x(),
                      corners[apart][1].y() - corners[apart][0].y())
    clearance = APART_CLEAR * side
    others = [tf[i].map(p) for i, b in enumerate(boards) if i != apart for p in _HULL[b]]
    own = [p for p in _HULL[boards[apart]]]
    def centre(ps):
        return QPointF(sum(p.x() for p in ps) / len(ps), sum(p.y() for p in ps) / len(ps))
    away = centre([tf[apart].map(p) for p in own]) - centre(others)
    ln = math.hypot(away.x(), away.y()) or 1.0
    step = QPointF(away.x() / ln, away.y() / ln) * (0.05 * side)
    for _ in range(60):
        mine = [tf[apart].map(p) for p in own]
        gap = min(math.hypot(m.x() - o.x(), m.y() - o.y()) for m in mine for o in others)
        if gap >= clearance:
            break
        tf[apart] = tf[apart] * QTransform().translate(step.x(), step.y())


def render(boards: list[str], w: float, h: float, great_river: bool = False,
           pad: float = 4, ratio: float = 2, apart: int | None = None):
    """The island fitted into w x h. Also, per board, its centre, and the
    open coasts: the middle of an ocean side and the way out to sea (not the
    two that face each other across the strait to a board apart)."""
    tfs = placements(boards, great_river, apart)
    if tfs is None:
        return None
    pts = [tf.map(c) for tf, b in zip(tfs, boards) for c in _HULL[b]]
    xs, ys = [p.x() for p in pts], [p.y() for p in pts]
    bw, bh = max(xs) - min(xs), max(ys) - min(ys)
    sc = min((w - 2 * pad) / bw, (h - 2 * pad) / bh)
    ox = (w - bw * sc) / 2 - min(xs) * sc
    oy = (h - bh * sc) / 2 - min(ys) * sc
    px = QPixmap(int(w * ratio), int(h * ratio))
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    fit = QTransform().scale(sc, sc) * QTransform().translate(ox, oy) \
        * QTransform().scale(ratio, ratio)
    # no ship anchors in the strait: the two coasts there face each other
    strait = {apart, _strait(layout_pairs(len(boards), great_river, apart), apart)}
    centres, coasts, back = [], [], []
    for i, (tf, b) in enumerate(zip(tfs, boards)):
        p.setTransform(tf * fit)
        p.drawPixmap(0, 0, icons.board_image(b))
        c = board_corners(b)
        mid = QPointF(sum(q.x() for q in c) / 4, sum(q.y() for q in c) / 4)
        m = tf * fit
        centres.append(m.map(mid) / ratio)
        # ocean side: bottom-left -> top-left; outward is to its left
        a, z = m.map(c[3]) / ratio, m.map(c[0]) / ratio
        d = z - a
        ln = math.hypot(d.x(), d.y()) or 1.0
        if i not in strait:
            coasts.append(((a + z) / 2, QPointF(d.y() / ln, -d.x() / ln)))
        else:
            # the far side of a lone board is sea too
            a, z = m.map(c[1]) / ratio, m.map(c[2]) / ratio
            d = z - a
            ln = math.hypot(d.x(), d.y()) or 1.0
            back.append(((a + z) / 2, QPointF(d.y() / ln, -d.x() / ln)))
    p.end()
    px.setDevicePixelRatio(ratio)
    return px, centres, coasts or back


@dataclass
class Seat:
    """One board on the island: who stands on it."""
    board: str
    letter: str
    portrait: QPixmap | None     # None for the extra board
    name: str
    required: bool
    player: int | None           # None for the extra board


# --------------------------------------------------------------------------- #
# The button on the band
# --------------------------------------------------------------------------- #
class IslandButton(QAbstractButton):
    """A small tile with the island in miniature and an "unfold" mark."""

    W, H = 60, 50

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("show the island")
        self.setCheckable(True)
        self._mini: QPixmap | None = None
        self._hover = False

    def set_island(self, mini: QPixmap | None) -> None:
        """The island in miniature; None greys the button out."""
        self._mini = mini
        self.setEnabled(mini is not None)
        self.setCursor(Qt.CursorShape.PointingHandCursor if mini is not None
                       else Qt.CursorShape.ArrowCursor)
        self.setToolTip("show the island" if mini is not None
                        else "roll first - then the island can be shown")
        self.update()

    def enterEvent(self, e) -> None:                  # noqa: N802 (Qt)
        self._hover = True
        self.update()

    def leaveEvent(self, e) -> None:                  # noqa: N802 (Qt)
        self._hover = False
        self.update()

    def paintEvent(self, event) -> None:              # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        if not self.isEnabled():
            # nothing rolled yet: a pale tile with an empty board outline
            p.setPen(QPen(QColor(OFF), 1.2))
            p.setBrush(QColor(247, 241, 227, 170))
            p.drawRoundedRect(r, 9, 9)
            c = r.center()
            pen = QPen(QColor(OFF), 1.4, Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            path = QPainterPath()
            w, h = 15.0, 12.0
            path.moveTo(c.x() - w + 7, c.y() - h)
            path.lineTo(c.x() + w + 3, c.y() - h)
            path.lineTo(c.x() + w - 7, c.y() + h)
            path.lineTo(c.x() - w - 3, c.y() + h)
            path.closeSubpath()
            p.drawPath(path)
            p.end()
            return
        down = self.isDown()
        if down:
            r.translate(0, 1)
        # shadow, then the tile
        shadow = QColor(60, 48, 26, 70 if (self._hover and not down) else 45)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(shadow)
        p.drawRoundedRect(r.translated(0, 2 if not down else 1), 9, 9)
        on = self.isChecked()
        if on:
            p.setBrush(QColor(138, 90, 43, 70))
            p.drawRoundedRect(r.adjusted(-3, -3, 3, 3), 12, 12)
        p.setBrush(QColor("#f7f1e3"))
        p.setPen(QPen(QColor(ACC2 if (on or self._hover) else "#b5a37d"), 1.5))
        p.drawRoundedRect(r, 9, 9)
        if self._mini is not None:
            m = r.adjusted(4, 3, -4, -3)
            src = QRectF(self._mini.rect())
            dpr = self._mini.devicePixelRatio()
            sw, sh = src.width() / dpr, src.height() / dpr
            k = min(m.width() / sw, m.height() / sh)
            tgt = QRectF(0, 0, sw * k, sh * k)
            tgt.moveCenter(m.center())
            p.drawPixmap(tgt, self._mini, src)
        # the unfold mark, bottom right
        b = QRectF(r.right() - 15, r.bottom() - 15, 14, 14)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ACC2))
        p.drawRoundedRect(b, 4, 4)
        pen = QPen(QColor("#f7f1e3"), 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        c = b.center()
        for sx, sy in ((1, -1), (-1, 1)):
            tip = QPointF(c.x() + 3.5 * sx, c.y() + 3.5 * sy)
            p.drawLine(QPointF(c.x() + 0.8 * sx, c.y() + 0.8 * sy), tip)
            p.drawLine(tip, QPointF(tip.x() - 2.6 * sx, tip.y()))
            p.drawLine(tip, QPointF(tip.x(), tip.y() - 2.6 * sy))
        p.end()


# --------------------------------------------------------------------------- #
# The unfolded island
# --------------------------------------------------------------------------- #
def _clamp(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


class IslandOverlay(QWidget):
    """Lies over everything above the result band while the island is open."""

    OPEN_MS, CLOSE_MS = 720, 360
    PORTRAIT = 96

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()
        self.t = 0.0
        self.origin = QPointF(0, 0)          # where the island grows from
        self.boards: list[str] = []
        self.seats: list[Seat] = []
        self.river = False
        self.apart: int | None = None
        self.fleet: list[tuple[QPixmap | None, int]] = []
        self._art = None
        self._static: QPixmap | None = None     # the still scene, once open
        self._clock = QElapsedTimer()
        self._arrived_from: int | None = None   # ms on the clock: ships set off
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._sail)
        self._shadow: QPixmap | None = None
        self.on_closed = None
        self.anim = QVariantAnimation(self)
        self.anim.valueChanged.connect(self._tick)
        self.anim.finished.connect(self._done)

    # ---- data
    def set_island(self, boards: list[str], seats: list[Seat], river: bool,
                   fleet: list[tuple[QPixmap | None, int]] | None = None,
                   apart: int | None = None) -> None:
        """fleet: (flag, level) per adversary - lead first. Empty: no
        adversary, the ships sail under plain white sails."""
        self.boards, self.seats, self.river = boards, seats, river
        self.apart = apart
        self.fleet = list(fleet or [])
        self._art = None
        self._static = None
        self.update()

    def sail_again(self) -> None:
        """A new roll while the island is open: the ships put out to sea
        again and come in anew."""
        if self.isVisible() and self.t >= 1.0:
            self._arrived_from = self._clock.elapsed()
            self._timer.start()
            self.update()

    def _layout(self) -> tuple[QPixmap, list[QPointF], QRectF] | None:
        """Island picture and where it sits, for the current size."""
        if not self.boards:
            return None
        # grows with the window - on a large screen the island is large
        w = min(1400.0, self.width() - 160.0)
        h = min(985.0, self.height() - 150.0)
        if w < 200 or h < 150:
            return None
        if self._art is None or self._art[2].size() != QRectF(0, 0, w, h).size() \
                or self._art[2].center() != self._centre():
            got = render(self.boards, w, h, self.river, pad=8, apart=self.apart)
            if got is None:
                return None
            px, centres, coasts = got
            box = QRectF(0, 0, w, h)
            box.moveCenter(self._centre())
            self._art = (px, centres, box, coasts)
            self._static = None
            self._shadow = self._make_shadow(px)
        return self._art

    def _centre(self) -> QPointF:
        return QPointF(self.width() / 2, self.height() / 2 + 6)

    @staticmethod
    def _make_shadow(px: QPixmap) -> QPixmap:
        sh = QPixmap(px.size())
        sh.setDevicePixelRatio(px.devicePixelRatio())
        sh.fill(Qt.GlobalColor.transparent)
        p = QPainter(sh)
        p.drawPixmap(0, 0, px)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p.fillRect(sh.rect(), QColor(10, 35, 60))
        p.end()
        return sh

    # ---- open / close
    def is_open(self) -> bool:
        return self.isVisible() and (self.anim.state() != QVariantAnimation.State.Running
                                     or self.anim.endValue() == 1.0)

    def open_from(self, origin: QPointF) -> None:
        self.origin = origin
        self._arrived_from = None
        self._clock.start()
        self._timer.start()
        self.raise_()
        self.show()
        self.setFocus()
        self._run(1.0, self.OPEN_MS)

    def close_island(self) -> None:
        if not self.isVisible():
            return
        self._run(0.0, self.CLOSE_MS)

    def _run(self, to: float, ms: int) -> None:
        self.anim.stop()
        self.anim.setStartValue(self.t)
        self.anim.setEndValue(to)
        self.anim.setDuration(max(1, int(ms * abs(to - self.t))))
        self.anim.start()

    def _tick(self, v) -> None:
        self.t = float(v)
        self._static = None
        self.update()

    def _sail(self) -> None:
        if not self.isVisible() or self._arrived_from is None:
            return
        self.update()
        # all ships at anchor: they lie still, nothing more to draw
        done = self.SAIL_MS + self.SAIL_STAGGER * self._ship_count() + 80
        if self.t >= 1.0 and self._clock.elapsed() - self._arrived_from > done:
            self._timer.stop()

    def _done(self) -> None:
        if self.t >= 1.0:
            self._arrived_from = self._clock.elapsed()   # now the ships come
        if self.t <= 0.0:
            self._timer.stop()
            self._static = None
            self.hide()
            if self.on_closed:
                self.on_closed()

    def mousePressEvent(self, e) -> None:             # noqa: N802 (Qt)
        self.close_island()

    def keyPressEvent(self, e) -> None:               # noqa: N802 (Qt)
        if e.key() == Qt.Key.Key_Escape:
            self.close_island()
        else:
            super().keyPressEvent(e)

    def resizeEvent(self, e) -> None:                 # noqa: N802 (Qt)
        self._art = None
        self._static = None
        super().resizeEvent(e)

    # ---- painting
    def paintEvent(self, event) -> None:              # noqa: N802 (Qt)
        art = self._layout()
        p = QPainter(self)
        if self.t >= 1.0 and art is not None:
            # open and still: the scene from a cache, the ships on top
            if self._static is None or self._static.size() != self.size() * 2:
                self._static = QPixmap(self.size() * 2)
                self._static.setDevicePixelRatio(2)
                self._static.fill(Qt.GlobalColor.transparent)
                q = QPainter(self._static)
                self._paint_scene(q, art, ships=False)
                q.end()
            p.drawPixmap(0, 0, self._static)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            self._paint_ships(p, art)
        else:
            self._paint_scene(p, art, ships=True)
        p.end()

    def _paint_scene(self, p: QPainter, art, ships: bool) -> None:
        t = self.t
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        fade = _clamp(t / 0.45)
        p.fillRect(self.rect(), QColor(240, 232, 214, int(170 * fade)))
        if art is None:
            return
        px, centres, box, coasts = art
        c = box.center()

        # the sea, from the island outwards
        sea = QEasingCurve(QEasingCurve.Type.OutCubic).valueForProgress(_clamp((t - 0.08) / 0.62))
        if sea > 0:
            p.save()
            p.translate(c)
            p.scale(1.5, 1.0)
            rad = max(self.width() / 1.5, self.height()) * 0.78 * (0.25 + 0.75 * sea)
            g = QRadialGradient(QPointF(0, 0), rad)
            for at, col in ((0.0, (29, 91, 138, 245)), (0.32, (36, 105, 155, 235)),
                            (0.52, (59, 130, 179, 200)), (0.70, (88, 150, 196, 150)),
                            (0.86, (150, 196, 224, 60)), (1.0, (170, 210, 232, 0))):
                cc = QColor(*col)
                cc.setAlphaF(cc.alphaF() * sea)
                g.setColorAt(at, cc)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawEllipse(QPointF(0, 0), rad, rad)
            p.restore()

        # the island grows from the button into the middle
        e = QEasingCurve(QEasingCurve.Type.OutBack).valueForProgress(_clamp(t / 0.72))
        k = 0.06 + 0.94 * e
        pos = self.origin + (c - self.origin) * e
        p.save()
        p.translate(pos)
        p.scale(k, k)
        p.translate(-c)
        if self._shadow is not None:
            p.setOpacity(0.32 * fade)
            for dx, dy in ((0, 10), (0, 14), (-3, 12), (3, 12)):
                p.drawPixmap(box.translated(dx, dy), self._shadow, QRectF(self._shadow.rect()))
            p.setOpacity(1.0)
        p.drawPixmap(box, px, QRectF(px.rect()))
        if ships:                      # folding away: the fleet goes along
            self._paint_ships(p, art)
        p.restore()

        # spirits on their boards, one after the other
        for i, (seat, cen) in enumerate(zip(self.seats, centres)):
            # one after the other, and the last one is in place when the
            # island is (with 6-7 boards the steps get shorter)
            step = min(0.07, 0.24 / max(1, len(self.seats) - 1))
            s = _clamp((t - 0.56 - step * i) / 0.2)
            if s <= 0:
                continue
            pop = QEasingCurve(QEasingCurve.Type.OutBack).valueForProgress(s)
            at = QPointF(box.left() + cen.x(), box.top() + cen.y())
            p.save()
            p.setOpacity(min(1.0, s * 1.6))
            p.translate(at)
            p.scale(pop, pop)
            self._paint_seat(p, seat)
            p.restore()

    # ---- the invaders' ships
    SAIL_MS, SAIL_STAGGER = 1700, 160

    def _paint_ships(self, p: QPainter, art) -> None:
        """Every adversary sends as many ships as its level (at least one);
        without an adversary one plain ship comes. They spread over the
        boards' coasts; ships that share a coast lie side by side along it,
        three to a row, further rows further out to sea."""
        if self._arrived_from is None or art is None:
            return
        px, centres, box, coasts = art
        now = self._clock.elapsed()
        u = min(box.width() / 940.0, box.height() / 660.0)
        ships = self._ships()
        n = len(ships)
        on_coast = [list(range(c, n, len(coasts))) for c in range(len(coasts))]
        crowd = max(len(m) for m in on_coast)
        per_row = 3 if crowd <= 6 else 4
        # a crowded coast gets smaller ships, so the fleet stays in sight
        size = u * (1.05 if crowd <= 2 else 0.9 if crowd <= 6 else 0.72)
        for i, (flag, level) in enumerate(ships):
            mid, out = coasts[i % len(coasts)]
            mates = on_coast[i % len(coasts)]
            k = mates.index(i)
            row, col = divmod(k, per_row)
            in_row = min(per_row, len(mates) - row * per_row)
            along = QPointF(-out.y(), out.x()) * (size * 132 * (col - (in_row - 1) / 2))
            run = (now - self._arrived_from - self.SAIL_STAGGER * i) / self.SAIL_MS
            if run <= 0:
                continue
            go = QEasingCurve(QEasingCurve.Type.OutCubic).valueForProgress(_clamp(run))
            stop = QPointF(box.left() + mid.x(), box.top() + mid.y()) \
                + out * (u * 46 + size * 34 + max(0.0, out.y()) * size * 46
                         + row * size * 105) + along
            # (a ship stands up from its waterline: off a southern coast it
            # needs its own height of sea between it and the land)
            # never below the band: the waterline stays inside the sea
            stop.setY(max(size * 96, min(stop.y(), self.height() - 10 - size * 10)))
            stop.setX(max(size * 50, min(stop.x(), self.width() - size * 70)))
            start = stop + out * (u * 330)
            at = start + (stop - start) * go
            facing = -1.0 if out.x() > 0.05 else 1.0          # towards the island
            # under way they ride the swell; at anchor they lie still
            sway = 1.0 - go
            phase = now / 1000.0 * 2.1 + i * 1.7 if sway > 0 else i * 1.7
            p.save()
            p.setOpacity(min(1.0, run * 3))
            p.translate(at)
            p.translate(0, math.sin(phase * 1.3) * 2.2 * u * sway)
            p.rotate(math.sin(phase) * 2.0 * sway)
            p.scale(size * facing, size)
            draw_ship(p, flag, level, phase, facing, moving=1.0 - go)
            p.restore()

    def _ships(self) -> list[tuple[QPixmap | None, int]]:
        """(banner, level) per ship: as many as each adversary's level,
        at least one; two adversaries take turns. No adversary: one ship."""
        if not self.fleet:
            return [(None, 0)]
        counts = [max(1, level) for _, level in self.fleet]
        out = []
        for k in range(max(counts)):
            for (flag, level), c in zip(self.fleet, counts):
                if k < c:
                    out.append((flag, level))
        return out

    def _ship_count(self) -> int:
        return len(self._ships())

    def _paint_seat(self, p: QPainter, seat: Seat) -> None:
        """Portrait with a ring (golden when required), a name tag below."""
        # the portraits grow and shrink with the island
        h = self._art[2].height() if self._art else 660.0
        d = max(60.0, min(130.0, self.PORTRAIT * h / 660.0))
        top = -d / 2 - 14
        if seat.portrait is not None:
            ring = QColor("#e9c45f") if seat.required else QColor("#f7f1e3")
            edge = QColor("#8a6a1f") if seat.required else QColor("#8a7a5a")
            r = QRectF(-d / 2, top, d, d)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(20, 40, 60, 90))
            p.drawEllipse(r.adjusted(-5, -1, 5, 9))
            p.setBrush(edge)
            p.drawEllipse(r.adjusted(-4.5, -4.5, 4.5, 4.5))
            p.setBrush(ring)
            p.drawEllipse(r.adjusted(-3, -3, 3, 3))
            clip = QPainterPath()
            clip.addEllipse(r)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(r, seat.portrait, QRectF(seat.portrait.rect()))
            p.restore()
            tag_y = top + d + 10
        else:
            tag_y = -11
        # the tag: letter disc, name, player number
        f = QFont()
        f.setPixelSize(12)
        f.setWeight(QFont.Weight.Bold)
        fm_name = seat.name if seat.portrait is not None else "extra board"
        p.setFont(f)
        nw = p.fontMetrics().horizontalAdvance(fm_name)
        small = QFont(f)
        small.setWeight(QFont.Weight.Normal)
        small.setPixelSize(11)
        num = f"· {seat.player}" if seat.player else ""
        p.setFont(small)
        uw = p.fontMetrics().horizontalAdvance(num) + (6 if num else 0)
        tw = 4 + 20 + 6 + nw + 6 + uw + 6
        tag = QRectF(-tw / 2, tag_y, tw, 24)
        extra = seat.portrait is None
        pen = QPen(QColor("#b8902f" if seat.required else "#8a7a5a"), 1.5)
        if extra:
            pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.setBrush(QColor(247, 241, 227, 245))
        p.drawRoundedRect(tag, 12, 12)
        disc = QRectF(tag.left() + 3, tag.top() + 2, 20, 20)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ACC2 if seat.required else (OFF if extra else DIM)))
        p.drawEllipse(disc)
        p.setPen(QColor("#f7f1e3"))
        p.setFont(f)
        p.drawText(disc, Qt.AlignmentFlag.AlignCenter, seat.letter)
        p.setPen(QColor(ACC2 if seat.required else (DIM if extra else FG)))
        p.drawText(QRectF(disc.right() + 6, tag.top(), nw + 2, 24),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, fm_name)
        if num:
            p.setFont(small)
            p.setPen(QColor(DIM))
            p.drawText(QRectF(disc.right() + 12 + nw, tag.top(), uw, 24),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, num)


# --------------------------------------------------------------------------- #
# A ship, drawn upright, bow to +x, waterline at y = 0
# --------------------------------------------------------------------------- #
def _hull() -> QPainterPath:
    h = QPainterPath()
    h.moveTo(-47, -13)
    h.quadTo(-8, -6, 40, -10)
    h.lineTo(51, -17)
    h.cubicTo(47, -3, 37, 8, 22, 10)
    h.lineTo(-30, 10)
    h.cubicTo(-40, 6, -45, -2, -47, -13)
    return h


def _sail(x: float, h: float, reach: float) -> tuple[QPainterPath, list[QPainterPath]]:
    """A rounded sail on the mast at x, bellying forward like the game's;
    also two shading strokes that follow its curve."""
    top, foot = -h + 4, -15.0
    sail = QPainterPath()
    sail.moveTo(x - 2, top)
    sail.cubicTo(x + reach * 0.9, top + 6, x + reach, foot - 8, x + 5, foot)
    sail.lineTo(x - reach * 0.75, foot)
    sail.quadTo(x - reach * 0.55, (top + foot) / 2, x - 2, top)
    shade = []
    for k in (0.45, 0.72):
        q = QPainterPath()
        q.moveTo(x - 2 + 2 * k, top + 6 * k)
        q.cubicTo(x + reach * 0.9 * k, top + 8, x + reach * k, foot - 8, x + 3 - reach * 0.2 * (1 - k), foot - 2)
        shade.append(q)
    return sail, shade


def _draw_unmirrored(p: QPainter, img: QPixmap, rect: QRectF, facing: float) -> None:
    """A picture inside a mirrored ship still reads the right way round."""
    p.save()
    p.translate(rect.center())
    p.scale(facing, 1)
    r = QRectF(-rect.width() / 2, -rect.height() / 2, rect.width(), rect.height())
    # the middle of the picture, cut to the banner's shape: the emblem sits
    # in the centre of the flag
    side = min(img.width(), img.height())
    sh = side * min(1.0, rect.height() / rect.width())
    src = QRectF((img.width() - side) / 2, (img.height() - sh) / 2, side, sh)
    p.drawPixmap(r, img, src)
    p.restore()


INK = "#2b241e"           # the game's outline colour
CHALK = "#f6f2e8"         # its white pieces


_SHIP: list = []


def ship_picture() -> QPixmap | None:
    """The game's own ship (data/ships/ship.png, the main menu's "Ship3D"
    sprite, written by _dev/extract_unity.py), bow to the right."""
    if not _SHIP:
        f = icons.art_dir("ships") / "ship.png"
        px = QPixmap(str(f)) if f.is_file() else QPixmap()
        _SHIP.append(None if px.isNull() else px)
    return _SHIP[0]


# where the main mast's top sits in that picture (fractions of its size)
SHIP_MAST = (0.516, 0.0)


def draw_ship(p: QPainter, flag: QPixmap | None, level: int, phase: float,
              facing: float, moving: float = 0.0) -> None:
    """The game's ship; the adversary's banner, opaque, at the main
    masthead. Without the picture a drawn ship stands in."""
    pic = ship_picture()
    if pic is None:
        draw_ship_drawn(p, flag, level, phase, facing, moving)
        return
    if moving > 0.02:
        wake = QPen(QColor(255, 255, 255, int(210 * moving)), 2.0)
        wake.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(wake)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for dy, ln in ((3, 70), (8, 54), (-2, 40)):
            path = QPainterPath()
            path.moveTo(-40, dy)
            path.cubicTo(-40 - ln * 0.4, dy + 2, -40 - ln * 0.7, dy - 2, -40 - ln * moving, dy)
            p.drawPath(path)
    w = 113.0
    h = w * pic.height() / pic.width()
    r = QRectF(-47, 10 - h, w, h)
    p.drawPixmap(r, pic, QRectF(pic.rect()))
    if flag is None:
        return
    mx = r.left() + w * SHIP_MAST[0]
    top = r.top() + h * SHIP_MAST[1]
    fw, fh = 30.0, 19.0
    wave = QPainterPath()
    wave.moveTo(mx, top)
    n = 10
    for k in range(1, n + 1):
        wave.lineTo(mx - fw * k / n, top + math.sin(phase * 3 * moving + k * 0.7) * 2.0 * k / n)
    for k in range(n, -1, -1):
        wave.lineTo(mx - fw * k / n, top + fh + math.sin(phase * 3 * moving + k * 0.7) * 2.0 * k / n)
    wave.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(CHALK))
    p.drawPath(wave)
    p.save()
    p.setClipPath(wave)
    _draw_unmirrored(p, flag, QRectF(mx - fw - 2, top - 3, fw + 4, fh + 6), facing)
    p.restore()
    q = QPen(QColor(INK), 2.2)
    q.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(q)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(wave)


def draw_ship_drawn(p: QPainter, flag: QPixmap | None, level: int, phase: float,
                    facing: float, moving: float = 0.0) -> None:
    """In the manner of the game's ships: white, rounded sails bellying
    forward, a long white hull with a bowsprit, everything with a heavy dark
    outline and a few grey shading strokes. The adversary shows as a tint in
    the sails and a banner at the top; without one: plain white, no banner."""
    masts = 1 if level <= 2 else 2 if level <= 4 else 3
    xs = {1: [6], 2: [-12, 16], 3: [-22, 0, 22]}[masts]
    heights = {1: [64], 2: [58, 68], 3: [52, 66, 58]}[masts]
    reach = {1: 30, 2: 24, 3: 20}[masts]
    ink = QColor(INK)
    grey = QColor(150, 145, 135)

    def pen(w, c=ink):
        q = QPen(c, w)
        q.setCapStyle(Qt.PenCapStyle.RoundCap)
        q.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return q

    # wake, only while under way
    if moving > 0.02:
        wake = QPen(QColor(255, 255, 255, int(210 * moving)), 2.0)
        wake.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(wake)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for dy, ln in ((3, 70), (8, 54), (-2, 40)):
            path = QPainterPath()
            path.moveTo(-40, dy)
            path.cubicTo(-40 - ln * 0.4, dy + 2, -40 - ln * 0.7, dy - 2, -40 - ln * moving, dy)
            p.drawPath(path)

    # masts and bowsprit
    for x, h in zip(xs, heights):
        p.setPen(pen(3.0))
        p.drawLine(QPointF(x, -6), QPointF(x, -h - 6))
    p.drawLine(QPointF(44, -12), QPointF(66, -21))

    def sailcloth(path: QPainterPath, shades: list[QPainterPath]) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(CHALK))
        p.drawPath(path)
        if flag is not None:                 # the adversary's colours, faint
            p.save()
            p.setClipPath(path)
            _draw_unmirrored(p, flag, path.boundingRect().adjusted(-2, -2, 2, 2), facing)
            p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(1.1, grey))
        for q in shades:
            p.drawPath(q)
        p.setPen(pen(2.2))
        p.drawPath(path)

    # the jib, from the bowsprit to the foremast
    fx, fh = max(xs), heights[xs.index(max(xs))]
    jib = QPainterPath()
    jib.moveTo(fx + 2, -fh + 2)
    jib.quadTo(fx + 30, -fh * 0.45, 65, -21)
    jib.lineTo(fx + 6, -18)
    jib.closeSubpath()
    js = QPainterPath()
    js.moveTo(fx + 5, -fh + 10)
    js.quadTo(fx + 24, -fh * 0.45, 56, -21)
    sailcloth(jib, [js])

    # the sails, aft to fore so the front ones overlap
    for x, h in zip(xs, heights):
        sailcloth(*_sail(x, h, reach))

    # hull
    p.setPen(pen(2.8))
    p.setBrush(QColor(CHALK))
    p.drawPath(_hull())
    p.setPen(pen(1.2, grey))
    path = QPainterPath()
    path.moveTo(-42, -5)
    path.quadTo(0, 0, 44, -6)
    p.drawPath(path)
    p.setPen(pen(2.4, QColor("#3f7fb0")))
    path = QPainterPath()
    path.moveTo(-36, 5)
    path.quadTo(0, 8, 33, 4)
    p.drawPath(path)

    # banner at the top of the tallest mast, flying aft
    if flag is not None:
        mx, mh = max(zip(xs, heights), key=lambda q: q[1])
        top = -mh - 6
        fw, fh2 = 28.0, 17.0
        wave = QPainterPath()
        wave.moveTo(mx, top)
        n = 10
        for k in range(1, n + 1):
            wave.lineTo(mx - fw * k / n, top + math.sin(phase * 3 * moving + k * 0.7) * 2.0 * k / n)
        for k in range(n, -1, -1):
            wave.lineTo(mx - fw * k / n, top + fh2 + math.sin(phase * 3 * moving + k * 0.7) * 2.0 * k / n)
        wave.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(CHALK))
        p.drawPath(wave)
        p.save()
        p.setClipPath(wave)
        _draw_unmirrored(p, flag, QRectF(mx - fw - 2, top - 3, fw + 4, fh2 + 6), facing)
        p.restore()
        p.setPen(pen(2.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(wave)
