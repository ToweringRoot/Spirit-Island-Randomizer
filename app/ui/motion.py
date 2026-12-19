"""Motion and shine: the die in the Roll button, cards that turn over after a
roll, the difficulty on slot-machine reels, the golden shine on required
spirits and buttons that lift under the mouse.

Qt widgets have no CSS transitions, so every effect here is drawn by hand
and driven by a QVariantAnimation. Nothing changes layout or geometry -
the animations only paint - so a running one can never push anything out
of place.
"""
from __future__ import annotations

import math
import random

from PySide6.QtCore import (QEasingCurve, QEvent, QObject, QPointF,
                            QPropertyAnimation, QRectF, Qt, QVariantAnimation,
                            Signal)
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QIcon, QLinearGradient,
                           QPainter, QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QPushButton,
                               QWidget)

from .style import WARN

RATIO = 2                      # pixmaps are drawn at double resolution
INK = QColor("#6b5a3a")
PAPER = QColor("#f7f1e3")
BROWN = QColor("#8a5a2b")
BROWN_DARK = QColor("#6b4420")


# --------------------------------------------------------------------------- #
# The die
# --------------------------------------------------------------------------- #
PIPS = {1: [(12, 12)], 2: [(8, 8), (16, 16)], 3: [(7.5, 7.5), (12, 12), (16.5, 16.5)],
        4: [(8, 8), (16, 8), (8, 16), (16, 16)],
        5: [(7.5, 7.5), (16.5, 7.5), (12, 12), (7.5, 16.5), (16.5, 16.5)],
        6: [(8, 7), (16, 7), (8, 12), (16, 12), (8, 17), (16, 17)]}

# time (ms) -> dx, dy, rotation, scale x, scale y
DIE_KEYS = [(0, 0, 0, 0, 1, 1), (40, -3, -1, -18, 1, 1), (80, 3, 1, 16, 1, 1),
            (120, -3, 0, -14, 1, 1), (160, 2, -1, 10, 1, 1), (200, 0, -4, 0, 1, 1),
            (250, 0, -6, 0, 1, .06), (300, 0, -7, 0, 1, 1), (350, 0, -6, 0, 1, .06),
            (400, 0, -4, 0, 1, 1), (450, 0, -2, 0, 1, .06), (500, 0, 0, 0, 1.25, 1.25),
            (560, 0, 0, 0, 1, 1)]
DIE_MS = DIE_KEYS[-1][0]
DIE_BOX = 34                   # icon size: room for the die to jump around in


def die_icon(face: int = 5, dx: float = 0, dy: float = 0, rot: float = 0,
             sx: float = 1, sy: float = 1, box: int = DIE_BOX) -> QIcon:
    """A flat die, moved, turned and squeezed inside a square box."""
    px = QPixmap(box * RATIO, box * RATIO)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(RATIO, RATIO)
    p.translate(box / 2 + dx, box / 2 + dy)
    p.rotate(rot)
    p.scale(sx, sy)
    u = 24 / 24 * 1.0           # the die is drawn on a 24-unit grid, centred
    p.translate(-12 * u, -12 * u)
    p.setPen(QPen(INK, 1.6))
    p.setBrush(PAPER)
    p.drawRoundedRect(QRectF(3, 3, 18, 18), 4.5, 4.5)
    if sy > .25:                 # the pips vanish while it stands on edge
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(INK)
        for x, y in PIPS[face]:
            p.drawEllipse(QPointF(x, y), 1.8, 1.8)
    p.end()
    px.setDevicePixelRatio(RATIO)
    return QIcon(px)


class DieRoller(QObject):
    """Shakes the die on a button, flips it three times, lands on a face."""

    def __init__(self, button: QPushButton):
        super().__init__(button)
        self.button = button
        self.face = 5
        self._faces = [5, 5, 5, 5]
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(float(DIE_MS))
        self.anim.setDuration(DIE_MS)
        self.anim.valueChanged.connect(self._frame)
        button.setIcon(die_icon(self.face))

    def roll(self) -> None:
        others = [f for f in range(1, 7)]
        land = random.choice(others)
        self._faces = [self.face, random.choice([f for f in others if f != self.face]),
                       random.choice(others), land]
        self.face = land
        self.anim.stop()
        self.anim.start()

    def _frame(self, t: float) -> None:
        keys = DIE_KEYS
        for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
            if t <= t1:
                f = 0 if t1 == t0 else (t - t0) / (t1 - t0)
                f = .5 - math.cos(f * math.pi) / 2           # ease in and out
                vals = [x + (y - x) * f for x, y in zip(a, b)]
                break
        else:
            vals = keys[-1][1:]
        # the face changes each time the die stands on edge
        idx = 0 if t < 250 else 1 if t < 350 else 2 if t < 450 else 3
        self.button.setIcon(die_icon(self._faces[idx], *vals))


# --------------------------------------------------------------------------- #
# Cards turning over
# --------------------------------------------------------------------------- #
def card_back(w: int, h: int) -> QPixmap:
    """The back of a card: clay with a fine frame and the spirit spiral."""
    px = QPixmap(w * RATIO, h * RATIO)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(RATIO, RATIO)
    r = QRectF(.5, .5, w - 1, h - 1)
    p.setPen(QPen(BROWN_DARK, 1))
    p.setBrush(BROWN)
    p.drawRoundedRect(r, 10, 10)
    p.setPen(QPen(QColor(247, 241, 227, 120), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(r.adjusted(5, 5, -5, -5), 6, 6)
    c = r.center()
    s = min(w, h) * .22
    p.setPen(QPen(QColor(247, 241, 227, 110), 1.2, Qt.PenStyle.DashLine))
    p.drawEllipse(c, s, s)
    path = QPainterPath()
    pts = []
    t = 0.0
    while t <= 3.1 * math.pi:
        rad = s * (.08 + .27 * t / math.pi)
        pts.append(QPointF(c.x() + rad * math.cos(t + math.pi), c.y() + rad * math.sin(t + math.pi)))
        t += math.pi / 16
    path.moveTo(pts[0])
    for q in pts[1:]:
        path.lineTo(q)
    p.setPen(QPen(PAPER, max(2.0, s * .14), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                  Qt.PenJoinStyle.RoundJoin))
    p.drawPath(path)
    p.end()
    px.setDevicePixelRatio(RATIO)
    return px


class FlipOverlay(QWidget):
    """Lies over the cards for a moment and turns them over one by one.

    The real cards are already in place underneath; the overlay paints their
    pictures (taken with grab()) squeezed horizontally, the back first and
    the face from the half turn on. Then it removes itself.
    """

    FLIP_MS = 340
    STAGGER_MS = 50

    def __init__(self, host: QWidget, cards: list[QWidget], ground: QColor,
                 still: set[int] | None = None):
        super().__init__(host)
        self.still = still or set()     # indices of cards that do not turn
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setGeometry(host.rect())
        self.host = host
        self.cards = cards
        self.ground = ground
        self.items = []
        self.t = 0.0
        self.ease = QEasingCurve(QEasingCurve.Type.InOutCubic)
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.valueChanged.connect(self._tick)
        self.anim.finished.connect(self.deleteLater)
        # Cover the new cards at once; take their pictures once the layout
        # has put them in place (next turn of the event loop).
        self.raise_()
        self.show()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self._capture)

    def _capture(self) -> None:
        try:
            self.setGeometry(self.host.rect())
            order = 0
            for i, card in enumerate(self.cards):
                g = card.geometry()
                if i in self.still:
                    self.items.append((QRectF(g), card.grab(), None, -1))
                    continue
                self.items.append((QRectF(g), card.grab(),
                                   card_back(g.width(), g.height()), order))
                order += 1
        except RuntimeError:            # the cards were replaced meanwhile
            self.deleteLater()
            return
        turning = sum(1 for it in self.items if it[3] >= 0)
        total = self.FLIP_MS + self.STAGGER_MS * max(0, turning - 1)
        self.anim.setEndValue(float(total))
        self.anim.setDuration(total)
        self.anim.start()

    def _tick(self, t: float) -> None:
        self.t = t
        self.update()

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), self.ground)
        for r, front, back, i in self.items:
            if i < 0:                                 # stays face up
                p.drawPixmap(r, front, QRectF(front.rect()))
                continue
            local = (self.t - i * self.STAGGER_MS) / self.FLIP_MS
            k = self.ease.valueForProgress(min(1.0, max(0.0, local)))
            angle = math.pi * (1 - k)                 # pi: back up, 0: face up
            squeeze = abs(math.cos(angle))
            px = back if angle > math.pi / 2 else front
            w = r.width() * squeeze
            target = QRectF(r.center().x() - w / 2, r.top(), w, r.height())
            p.drawPixmap(target, px, QRectF(px.rect()))
        p.end()


# --------------------------------------------------------------------------- #
# Difficulty on reels
# --------------------------------------------------------------------------- #
class SlotNumber(QWidget):
    """A number whose digits roll like the reels of a slot machine; the
    reel on the left stops first. Without animation it is plain text."""

    REEL_MS = (420, 560)        # tens, ones - later reels run longer
    TURNS = 2                   # full rounds of 0-9 before a reel stops

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._text = ""
        self.t = 1e9
        self.font_ = QFont()
        self.font_.setPointSize(40)
        self.font_.setWeight(QFont.Weight.DemiBold)
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.valueChanged.connect(self._tick)
        self.ease = QEasingCurve(QEasingCurve.Type.OutCubic)

    # QLabel-like interface, so the window can treat it as before
    def text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:            # noqa: N802 (Qt)
        self.anim.stop()
        self._text = text
        self.t = 1e9
        self.update()

    def roll_to(self, value: int) -> None:
        self.setText(str(value))
        reels = sum(1 for c in self._text if c.isdigit())
        total = max(self.REEL_MS[:max(1, reels)]) if reels else 0
        self.anim.setEndValue(float(total + 1))
        self.anim.setDuration(total + 1)
        self.t = 0.0
        self.anim.start()

    def _tick(self, t: float) -> None:
        self.t = t
        self.update()

    def sizeHint(self):                             # noqa: N802 (Qt)
        from PySide6.QtCore import QSize
        fm = QFontMetricsF(self.font_)
        return QSize(int(fm.horizontalAdvance("00")) + 8, int(fm.height()))

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        if not self._text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setFont(self.font_)
        p.setPen(QColor(WARN))
        p.setClipRect(self.rect())
        fm = QFontMetricsF(self.font_)
        advance = fm.horizontalAdvance("0")
        widths = [advance if c.isdigit() else fm.horizontalAdvance(c) for c in self._text]
        x = (self.width() - sum(widths)) / 2
        h = fm.height()
        y0 = (self.height() - h) / 2
        reel = 0
        for c, w in zip(self._text, widths):
            if not c.isdigit():
                p.drawText(QRectF(x, y0, w, h), Qt.AlignmentFlag.AlignCenter, c)
                x += w
                continue
            ms = self.REEL_MS[min(reel, len(self.REEL_MS) - 1)]
            reel += 1
            k = self.ease.valueForProgress(min(1.0, self.t / ms))
            steps = self.TURNS * 10 + int(c)
            pos = steps * k                           # digits scrolled so far
            base = int(math.floor(pos))
            frac = pos - base
            # Only the window of one digit shows - like the slot in the machine.
            p.save()
            p.setClipRect(QRectF(x, y0, w, h))
            for j, off in ((base, -frac), (base + 1, 1 - frac)):
                p.drawText(QRectF(x, y0 + off * h, w, h), Qt.AlignmentFlag.AlignCenter,
                           str(j % 10))
            p.restore()
            x += w
        p.end()


# --------------------------------------------------------------------------- #
# Golden shine
# --------------------------------------------------------------------------- #
class ShineClock(QObject):
    """One clock for every golden surface: after a roll a band of light
    passes once over them - and otherwise they stay still."""

    tick = Signal()
    PASS_MS = 700

    _instance: "ShineClock | None" = None

    @classmethod
    def get(cls) -> "ShineClock":
        if cls._instance is None:
            cls._instance = ShineClock()
        return cls._instance

    def __init__(self):
        super().__init__()
        self.phase: float | None = None
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(self.PASS_MS)
        self.anim.valueChanged.connect(self._step)
        self.anim.finished.connect(self._done)

    def flash(self, delay_ms: int = 0) -> None:
        """Let the light pass once, after delay_ms."""
        from PySide6.QtCore import QTimer
        QTimer.singleShot(max(0, delay_ms), self._start)

    def _start(self) -> None:
        self.anim.stop()
        self.anim.start()

    def _step(self, v: float) -> None:
        self.phase = v
        self.tick.emit()

    def _done(self) -> None:
        self.phase = None
        self.tick.emit()

    def band(self) -> float | None:
        """Position of the light across a surface, 0..1, or None."""
        if self.phase is None:
            return None
        return .5 - math.cos(self.phase * math.pi) / 2


def paint_shine(p: QPainter, rect: QRectF, radius: float) -> None:
    pos = ShineClock.get().band()
    if pos is None:
        return
    w = rect.width()
    cx = rect.left() - .4 * w + pos * 1.8 * w
    bw = max(28.0, w * .16)
    g = QLinearGradient(QPointF(cx - bw, rect.top()), QPointF(cx + bw, rect.bottom()))
    g.setColorAt(0, QColor(255, 255, 255, 0))
    g.setColorAt(.5, QColor(255, 255, 255, 150))
    g.setColorAt(1, QColor(255, 255, 255, 0))
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.save()
    p.setClipPath(path)
    p.fillRect(rect, g)
    p.restore()


def gold_gradient(rect: QRectF) -> QLinearGradient:
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0, QColor("#fbf0c9"))
    g.setColorAt(.38, QColor("#efd38a"))
    g.setColorAt(.55, QColor("#fff6d8"))
    g.setColorAt(1, QColor("#e2bd5c"))
    return g


class GoldCard(QFrame):
    """A result card for a required spirit: golden, with the passing shine."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("cardgold")
        self.quiet = False              # True: no shine (card stayed put)
        ShineClock.get().tick.connect(self.update)

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(.75, .75, -.75, -.75)
        p.setPen(QPen(QColor("#b8902f"), 1.5))
        p.setBrush(gold_gradient(r))
        p.drawRoundedRect(r, 10, 10)
        if not self.quiet:
            paint_shine(p, r, 10)
        p.end()


# --------------------------------------------------------------------------- #
# Buttons that lift
# --------------------------------------------------------------------------- #
class Lift(QObject):
    """Shadow under a button that grows on hover and flattens on press."""

    REST, HOVER, PRESS = (3.0, 1.0), (16.0, 5.0), (3.0, 0.0)

    def __init__(self, button: QPushButton):
        super().__init__(button)
        self.button = button
        self.fx = QGraphicsDropShadowEffect(button)
        self.fx.setColor(QColor(92, 58, 23, 80))
        self.fx.setOffset(0, self.REST[1])
        self.fx.setBlurRadius(self.REST[0])
        button.setGraphicsEffect(self.fx)
        self.blur = QPropertyAnimation(self.fx, b"blurRadius", self)
        self.off = QPropertyAnimation(self.fx, b"yOffset", self)
        for a in (self.blur, self.off):
            a.setDuration(140)
            a.setEasingCurve(QEasingCurve.Type.OutCubic)
        button.installEventFilter(self)

    def _to(self, state: tuple[float, float], ms: int = 140) -> None:
        for a, v in ((self.blur, state[0]), (self.off, state[1])):
            a.stop()
            a.setDuration(ms)
            a.setEndValue(v)
            a.start()

    def eventFilter(self, obj, event) -> bool:      # noqa: N802 (Qt)
        if not self.button.isEnabled():
            return False
        kind = event.type()
        if kind == QEvent.Type.Enter:
            self._to(self.HOVER)
        elif kind == QEvent.Type.Leave:
            self._to(self.REST)
        elif kind == QEvent.Type.MouseButtonPress:
            self._to(self.PRESS, 50)
        elif kind == QEvent.Type.MouseButtonRelease:
            self._to(self.HOVER if self.button.underMouse() else self.REST)
        return False
