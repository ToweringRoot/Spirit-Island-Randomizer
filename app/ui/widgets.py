"""Reusable row building blocks: round icon, name, check boxes."""
from __future__ import annotations

import re

from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFrame,
                               QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                               QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

from ..model import ALLOWED, BLOCKED, REQUIRED
from . import icons
from .style import ACC, ACC2, DIM, FG, LINE, OFF, ON_ACC, PANEL2, PANEL3

COL = 44          # column width of the boxes, must match the header
ROW_H = 36        # uniform row height - otherwise aspects sit tighter
ICON = 34         # portrait in a pool row
NAME_W = 228      # the name column; the boxes follow right after it, so
                  # they stay next to the pictures instead of drifting off
                  # to the far edge of a wide window
LEAD = 12 + 8 + ICON + 8      # arrow, spacing, icon, spacing
ACOL = 29         # narrower, for the doubled adversary column
SLOT_PAD = 4      # inner padding of an adversary slot stripe
SLOT_GAP = 14     # air between "as first" and "as second"
ADV_ICON = 26     # flag in an adversary row
ADV_NAME_W = 236  # name column of an adversary row - the stripes follow
                  # right after it, like the boxes after a spirit's name
SLOT_BG = {"lead": "#ece0c6", "support": "#ded0ae"}
BOX = 13          # width of a mark-all indicator, for exact centering
LBL_H = 15        # height of a column caption
HDR_H = LBL_H + BOX + 7       # caption + box + air, so nothing is cut off


_pending: list[tuple[QLabel, tuple]] = []


class _Press(QObject):
    """45b, soft press: a box just ticked dips to about 80 % and comes back,
    like a key - no overshoot, no ring. Done by sizing the indicator for a
    few frames; its own style sheet is put back afterwards."""

    FRAMES = (12, 11, 11, 12, 13, 14)     # indicator edge in px, ~28 ms each

    def __init__(self, box: QCheckBox):
        super().__init__(box)
        import re
        old = getattr(box, "_press", None)
        if old is not None:
            old.finish()
        box._press = self
        self._box = box
        self._base = box.styleSheet()
        m = re.search(r"margin-left:\s*(\d+)px", self._base)
        self._ml = int(m.group(1)) if m else 0
        self._rest = re.sub(r"QCheckBox\s*\{[^}]*margin-left:[^}]*\}", "", self._base)
        self._i = 0
        from PySide6.QtCore import QTimer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self._timer.start(28)
        self._step()

    def _step(self) -> None:
        if self._i >= len(self.FRAMES):
            self.finish()
            return
        n = self.FRAMES[self._i]
        self._i += 1
        off = (14 - n) // 2
        self._box.setStyleSheet(
            self._rest + "QCheckBox { margin-left: %dpx; }"
            " QCheckBox::indicator { width: %dpx; height: %dpx; margin-top: %dpx;"
            " margin-bottom: %dpx; }" % (self._ml + off, n, n, off, 14 - n - off))

    def finish(self) -> None:
        self._timer.stop()
        try:
            self._box.setStyleSheet(self._base)
            if getattr(self._box, "_press", None) is self:
                self._box._press = None
        except RuntimeError:                    # the box is gone already
            pass
        self.deleteLater()


class BoxPaint(QObject):
    """Hold the left mouse button and sweep over the required / allowed /
    blocked boxes: every box the pointer passes is ticked, in any column.
    The sweep may start on a box or anywhere beside them. No extra
    controls - it counts as clicks. A ticked box dips briefly (45b)."""

    COLOURS = {"req": "#c8952e", "alw": "#6b8f4e", "blk": "#b14a35"}

    def __init__(self, win: QWidget):
        super().__init__(win)
        self._win = win
        self._on = False
        self._start: QCheckBox | None = None
        self._last: QCheckBox | None = None
        self._was = False

    def _box(self, w) -> bool:
        return (isinstance(w, QCheckBox) and w.objectName() in self.COLOURS
                and w.isEnabled() and w.isVisible() and w.window() is self._win)

    def _tick(self, box: QCheckBox) -> None:
        if not box.isChecked():
            box.click()
            if box.isChecked():
                _Press(box)

    def eventFilter(self, obj, ev) -> bool:         # noqa: N802 (Qt)
        t = ev.type()
        if t == QEvent.Type.ToolTip and (
                self._on or QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
            # no tooltips while the button is held: in a sweep every box
            # would flash its own little tooltip window
            return True
        if t == QEvent.Type.MouseButtonPress:
            from PySide6.QtWidgets import QToolTip
            QToolTip.hideText()
            self._on = False
            if (ev.button() == Qt.MouseButton.LeftButton
                    and isinstance(obj, QWidget) and obj.window() is self._win
                    and not self._busy_widget(obj)):
                self._on = True
                self._start = obj if self._box(obj) else None
                self._last = self._start
                self._was = bool(self._start and self._start.isChecked())
        elif t == QEvent.Type.MouseMove and self._on:
            if not ev.buttons() & Qt.MouseButton.LeftButton:
                self._on = False
                self._win._sweeping = False
                return False
            w = QApplication.widgetAt(ev.globalPosition().toPoint())
            if self._box(w) and w is not self._last:
                self._win._sweeping = True
                if self._start is not None:
                    # the box pressed first counts too (Qt would only click
                    # it if the button came up over it)
                    self._tick(self._start)
                    self._start = None
                self._last = w
                self._tick(w)
        elif t == QEvent.Type.MouseButtonRelease and self._on:
            self._on = False
            self._win._sweeping = False
            box = self._start
            if box is not None and not self._was:
                # a plain click: press once Qt has ticked the box
                from PySide6.QtCore import QTimer
                QTimer.singleShot(0, lambda b=box: b.isChecked() and _Press(b))
            self._start = self._last = None
        return False

    @staticmethod
    def _busy_widget(w) -> bool:
        """Widgets with a drag of their own: sliders, scroll bars, lists,
        text fields - a sweep never starts on them."""
        from PySide6.QtWidgets import (QAbstractItemView, QAbstractSlider,
                                       QAbstractSpinBox, QComboBox, QLineEdit)
        while w is not None:
            if isinstance(w, (RangeSlider, QAbstractSlider, QAbstractItemView,
                              QAbstractSpinBox, QComboBox, QLineEdit)):
                return True
            if w.isWindow():
                break
            w = w.parentWidget()
        return False


def icon_label(key: str, name: str, size: int = 26, kind: str = "spirit",
               elements: list[str] | None = None) -> QLabel:
    """Empty field in icon size; the picture follows once the window is up.

    Drawing seventy icons while building costs close to a second during which
    no window is on screen. So: window first, pictures afterwards.
    """
    lbl = QLabel()
    lbl.setFixedSize(size, size)
    _pending.append((lbl, (key, name, size, kind, elements)))
    return lbl


def pending_icons() -> int:
    return len(_pending)


def fill_icons(count: int = 12) -> int:
    """Fill in at most count icons; returns how many are still pending."""
    for _ in range(count):
        if not _pending:
            break
        lbl, args = _pending.pop(0)
        try:
            lbl.setPixmap(icons.round_icon(*args))
        except RuntimeError:          # the row was already gone again
            pass
    return len(_pending)


class ElideLabel(QLabel):
    """A label that ends in "…" when its text does not fit; the whole text
    stays in the tooltip. Colour and strike-through still come from the
    stylesheet."""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self._full = text
        self.setToolTip(text.replace("&&", "&"))

    def setText(self, text: str) -> None:           # noqa: N802 (Qt)
        self._full = text
        self.setToolTip(text.replace("&&", "&"))
        super().setText(text)
        self.update()

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        r = self.contentsRect()
        shown = self.fontMetrics().elidedText(self._full.replace("&&", "&"),
                                              Qt.TextElideMode.ElideRight,
                                              r.width())
        self.style().drawItemText(p, r, int(Qt.AlignmentFlag.AlignVCenter
                                            | Qt.AlignmentFlag.AlignLeft),
                                  self.palette(), self.isEnabled(), shown,
                                  self.foregroundRole())
        p.end()


class StateRow(QWidget):
    """One row: icon, name, three boxes (required/allowed/blocked).

    With expandable=True it gets a triangle on the left that folds a sub-area
    open and shut (for the aspects below a spirit).
    """

    changed = Signal(str, int)
    toggled_open = Signal(str, bool)

    def __init__(self, key: str, name: str, verified: bool = True,
                 icon_size: int = ICON, expandable: bool = False,
                 indent: int = 0, elements: list[str] | None = None,
                 icon_key: str | None = None,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("row")
        self.key = key
        self._quiet = False
        self._open = False
        # Fixed height for every row so aspects get the same spacing as
        # spirits - the smaller icon would squash the row otherwise.
        self.setFixedHeight(ROW_H)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6 + indent, 1, 6, 1)
        lay.setSpacing(8)

        self.arrow = QLabel("")
        self.arrow.setFixedWidth(12)
        self.arrow.setStyleSheet(f"color: {DIM};")
        if expandable:
            self.arrow.setText("\u25B8")
            self.arrow.mousePressEvent = lambda _ev: self.toggle_open()
        lay.addWidget(self.arrow)

        if icon_size:
            lay.addWidget(icon_label(icon_key or key, name, icon_size,
                                     elements=elements))

        self.lbl = ElideLabel(name.replace("&", "&&") + ("  *" if not verified else ""))
        self.lbl.setSizePolicy(QSizePolicy.Policy.Fixed,
                               QSizePolicy.Policy.Preferred)
        # A smaller picture (aspects) must not pull the boxes to the left:
        # the name column takes up what the picture leaves free.
        self.lbl.setFixedWidth(NAME_W - indent + (ICON - icon_size if icon_size else ICON + 8))
        if not verified:
            self.lbl.setToolTip("Identifier not confirmed - the game may silently "
                                "ignore this entry.")
        lay.addWidget(self.lbl)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.boxes: dict[int, QCheckBox] = {}
        for state, obj, tip in ((REQUIRED, "req", "Required - in every game"),
                                (ALLOWED, "alw", "Allowed - may be drawn"),
                                (BLOCKED, "blk", "Blocked - never drawn")):
            box = QCheckBox()
            box.setObjectName(obj)
            box.setToolTip(tip)
            box.setFixedWidth(COL)
            box.setStyleSheet("QCheckBox { margin-left: %dpx; }" % (COL // 2 - 7))
            self.group.addButton(box, state)
            self.boxes[state] = box
            lay.addWidget(box)
        lay.addStretch(1)

        self.group.idToggled.connect(self._on_toggle)

    def toggle_open(self) -> None:
        self.set_open(not self._open)

    def set_open(self, on: bool) -> None:
        if not self.arrow.text():
            return
        self._open = on
        self.arrow.setText("\u25BE" if on else "\u25B8")
        self.toggled_open.emit(self.key, on)

    def _on_toggle(self, state: int, checked: bool) -> None:
        if checked and not self._quiet:
            self._paint(state)
            self.changed.emit(self.key, state)

    def set_state(self, state: int) -> None:
        self._quiet = True
        self.boxes[state].setChecked(True)
        self._quiet = False
        self._paint(state)

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        """A required row lies on a golden band that catches the shine."""
        if getattr(self, "_gold", False):
            from PySide6.QtGui import QLinearGradient, QPainter
            from .motion import paint_shine
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
            g = QLinearGradient(r.topLeft(), r.topRight())
            g.setColorAt(0, QColor(239, 211, 138, 150))
            g.setColorAt(.6, QColor(251, 240, 201, 90))
            g.setColorAt(1, QColor(251, 240, 201, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawRoundedRect(r, 6, 6)
            paint_shine(p, r, 6)
            p.end()
        super().paintEvent(event)

    def _shine(self) -> None:
        if getattr(self, "_gold", False):
            self.update()

    def _paint(self, state: int) -> None:
        gold = state == REQUIRED
        if gold != getattr(self, "_gold", False):
            from .motion import ShineClock
            clock = ShineClock.get()
            if gold:
                clock.tick.connect(self._shine)
            else:
                try:
                    clock.tick.disconnect(self._shine)
                except (RuntimeError, TypeError):
                    pass
            self._gold = gold
            self.update()
        if state == REQUIRED:
            self.lbl.setStyleSheet("color: #8a5a2b; font-weight: 700;")
        elif state == BLOCKED:
            self.lbl.setStyleSheet(f"color: {OFF}; text-decoration: line-through;")
        else:
            self.lbl.setStyleSheet("")


class CheckRow(QWidget):
    """One row with a single box, optional icon and trailing text."""

    toggled = Signal(str, bool)

    def __init__(self, key: str, name: str, suffix: str = "",
                 with_icon: bool = False, tooltip: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("row")
        self.key = key
        self._quiet = False
        self.setFixedHeight(ROW_H)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 1, 6, 1)
        lay.setSpacing(8)

        self.box = QCheckBox()
        self.box.toggled.connect(self._on_toggle)
        lay.addWidget(self.box)

        if with_icon:
            lay.addWidget(icon_label(key, name, 24))

        self.lbl = QLabel(name.replace("&", "&&"))
        self.lbl.setSizePolicy(QSizePolicy.Policy.Expanding,
                               QSizePolicy.Policy.Preferred)
        lay.addWidget(self.lbl, 1)

        if suffix:
            s = QLabel(suffix)
            s.setStyleSheet(f"color: {DIM}; font-size: 8.5pt;")
            lay.addWidget(s)

        if tooltip:
            self.setToolTip(tooltip)

    def _on_toggle(self, checked: bool) -> None:
        if not self._quiet:
            self.toggled.emit(self.key, checked)

    def set_checked(self, checked: bool) -> None:
        self._quiet = True
        self.box.setChecked(checked)
        self._quiet = False

    def is_checked(self) -> bool:
        return self.box.isChecked()

    def mousePressEvent(self, event) -> None:          # click anywhere in the row
        if event.button() == Qt.MouseButton.LeftButton:
            self.box.toggle()
        super().mousePressEvent(event)


class CollapsibleSection(QWidget):
    """Section with a clickable heading that folds its content open and shut."""

    def __init__(self, key: str, title: str, with_icon: bool = True,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self._open = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        head = QWidget()
        head.setObjectName("row")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(4, 2, 6, 2)
        hl.setSpacing(7)

        self.arrow = QLabel("▸")          # small triangle
        self.arrow.setFixedWidth(12)
        self.arrow.setStyleSheet(f"color: {DIM};")
        hl.addWidget(self.arrow)

        if with_icon:
            hl.addWidget(icon_label(key, title, 22))

        self.title = QLabel(title.replace("&", "&&"))
        self.title.setStyleSheet("font-weight: 600;")
        hl.addWidget(self.title)
        hl.addStretch(1)

        self.badge = QLabel("")
        self.badge.setStyleSheet(f"color: {DIM}; font-size: 8.5pt;")
        hl.addWidget(self.badge)

        head.mousePressEvent = lambda _ev: self.toggle()
        lay.addWidget(head)

        self.body = QWidget()
        self.body_lay = QVBoxLayout(self.body)
        self.body_lay.setContentsMargins(20, 0, 0, 4)
        self.body_lay.setSpacing(0)
        self.body.setVisible(False)
        lay.addWidget(self.body)

    def add(self, w: QWidget) -> None:
        self.body_lay.addWidget(w)

    def toggle(self) -> None:
        self.set_open(not self._open)

    def set_open(self, on: bool) -> None:
        self._open = on
        self.body.setVisible(on)
        self.arrow.setText("▾" if on else "▸")

    def set_badge(self, text: str) -> None:
        self.badge.setText(text)


class DualStateRow(QWidget):
    """Adversary row with two sets of states: as first and as second opponent."""

    changed = Signal(str, str, int)        # key, slot ("lead"/"support"), state

    def __init__(self, key: str, name: str, suffix: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("row")
        self.key = key
        self._quiet = False
        self.setFixedHeight(ROW_H)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 1, 6, 1)
        lay.setSpacing(8)
        lay.addWidget(icon_label(key, name, ADV_ICON, kind="adversary"))

        self.lbl = QLabel(name.replace("&", "&&") + (f"   {suffix}" if suffix else ""))
        self.lbl.setFixedWidth(ADV_NAME_W)
        self.lbl.setToolTip(name)
        self._full = self.lbl.text()
        lay.addWidget(self.lbl)

        self.groups: dict[str, QButtonGroup] = {}
        self.boxes: dict[str, dict[int, QCheckBox]] = {}
        for i, slot in enumerate(("lead", "support")):
            if i:
                lay.addSpacing(SLOT_GAP)
            group = QButtonGroup(self)
            group.setExclusive(True)
            self.groups[slot] = group
            self.boxes[slot] = {}

            block = slot_stripe(slot)
            block.setFixedHeight(ROW_H - 2)
            bl = QHBoxLayout(block)
            bl.setContentsMargins(SLOT_PAD, 0, SLOT_PAD, 0)
            bl.setSpacing(0)
            for state, obj in ((REQUIRED, "req"), (ALLOWED, "alw"), (BLOCKED, "blk")):
                box = QCheckBox()
                box.setObjectName(obj)
                box.setFixedWidth(ACOL)
                box.setStyleSheet("QCheckBox { margin-left: %dpx; }" % (ACOL // 2 - 7))
                group.addButton(box, state)
                self.boxes[slot][state] = box
                bl.addWidget(box)
            lay.addWidget(block)
            group.idToggled.connect(
                lambda st, on, sl=slot: self._on_toggle(sl, st, on))
        lay.addStretch(1)

    def set_name_width(self, w: int) -> None:
        """Narrower name column in a small window; a long name ends in "…"."""
        self.lbl.setFixedWidth(w)
        self.lbl.setText(self.lbl.fontMetrics().elidedText(
            self._full, Qt.TextElideMode.ElideRight, w))

    def _on_toggle(self, slot: str, state: int, checked: bool) -> None:
        if checked and not self._quiet:
            self._paint()
            self.changed.emit(self.key, slot, state)

    def set_state(self, slot: str, state: int) -> None:
        self._quiet = True
        self.boxes[slot][state].setChecked(True)
        self._quiet = False
        self._paint()

    def state(self, slot: str) -> int:
        return self.groups[slot].checkedId()

    def _paint(self) -> None:
        lead = self.groups["lead"].checkedId()
        sup = self.groups["support"].checkedId()
        if REQUIRED in (lead, sup):
            self.lbl.setStyleSheet(f"color: {ACC2}; font-weight: 600;")
        elif lead == BLOCKED and sup == BLOCKED:
            self.lbl.setStyleSheet(f"color: {OFF}; text-decoration: line-through;")
        else:
            self.lbl.setStyleSheet("")


def slot_stripe(slot: str) -> QWidget:
    """Tinted stripe behind one adversary slot - rows stacked on each other
    read as one continuous band, so the two slots cannot be confused."""
    block = QWidget()
    block.setObjectName("stripe")
    block.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    block.setFixedWidth(ACOL * 3 + 2 * SLOT_PAD)
    # The window paints every widget in its ground colour - inside the stripe
    # the boxes and labels must let the tint through.
    block.setStyleSheet("QWidget#stripe { background: %s; border-radius: 5px; }"
                        "QWidget#stripe QCheckBox, QWidget#stripe QLabel,"
                        " QWidget#stripe QWidget#hdrbar { background: transparent; }"
                        % SLOT_BG[slot])
    return block


def dual_separator() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.VLine)
    f.setFixedWidth(3)
    f.setStyleSheet("color: #2b3947;")
    return f


class FitLabel(QLabel):
    """Bold name that breaks at words onto at most two lines; when even that
    is not enough, the type steps down a little instead of being cut."""

    SIZES = (10.0, 9.5, 9.0, 8.5)            # pt, as #advname in the QSS

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self._pt = None

    def setText(self, text: str) -> None:                # noqa: N802 (Qt)
        super().setText(text)
        self._fit()

    def resizeEvent(self, e) -> None:                    # noqa: N802 (Qt)
        super().resizeEvent(e)
        self._fit()

    def _fit(self) -> None:
        from PySide6.QtGui import QFont, QFontMetrics
        w = self.width()
        if w <= 20 or not self.text():
            return
        def lines(pt):
            f = QFont(self.font())
            f.setPointSizeF(pt)
            f.setWeight(QFont.Weight.Bold)
            fm = QFontMetrics(f)
            words = re.split(r"\s+|(?<=-)", self.text())
            if max((fm.horizontalAdvance(x) for x in words if x), default=0) > w:
                return 99
            r = fm.boundingRect(0, 0, w, 10000, Qt.TextFlag.TextWordWrap, self.text())
            return round(r.height() / fm.lineSpacing())
        # two lines at the largest size that allows it; a very long name
        # (Habsburg Mining Expedition beside a second one) takes three
        pick = next((pt for pt in self.SIZES if lines(pt) <= 2), None) \
            or next((pt for pt in self.SIZES[2:] if lines(pt) <= 3), self.SIZES[-1])
        if pick != self._pt:
            self._pt = pick
            self.setStyleSheet(f"font-size: {pick}pt; font-weight: 700;")


class MarkAllBox(QCheckBox):
    """Header box that marks or unmarks every row below it.

    Only user clicks emit; reflect() sets the look (on / off / partly) without
    firing anything back, so the box can follow the rows it governs.
    """

    apply_all = Signal(bool)

    def __init__(self, text: str = "", tooltip: str = "",
                 parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setObjectName("markall")
        self.setTristate(True)         # only for the look, see nextCheckState
        self.setToolTip(tooltip or "mark all / unmark all")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if not text:
            # Without a caption the box is exactly as wide as its indicator -
            # otherwise it sits beside the column centre, and two boxes next
            # to each other end up at different heights.
            self.setFixedSize(BOX, BOX)
        # Connecting clicked(bool) straight to emit would drop the argument.
        self.clicked.connect(lambda on=False: self.apply_all.emit(bool(on)))

    def nextCheckState(self) -> None:                  # noqa: N802 (Qt)
        """A click only ever goes full or empty, never half."""
        self.setCheckState(Qt.CheckState.Unchecked
                           if self.checkState() == Qt.CheckState.Checked
                           else Qt.CheckState.Checked)

    def reflect(self, on: int, total: int) -> None:
        """Show full, empty or partly filled - purely cosmetic."""
        if total and on >= total:
            state = Qt.CheckState.Checked
        elif on <= 0:
            state = Qt.CheckState.Unchecked
        else:
            state = Qt.CheckState.PartiallyChecked
        self.setCheckState(state)


def _centered(widget: QWidget, width: int) -> QWidget:
    """Put a widget in the middle of a column of fixed width."""
    box = QWidget()
    box.setObjectName("hdrbar")
    box.setFixedSize(width, BOX)
    lay = QHBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(0)
    lay.addStretch(1)
    lay.addWidget(widget, 0, Qt.AlignmentFlag.AlignHCenter
                  | Qt.AlignmentFlag.AlignVCenter)
    lay.addStretch(1)
    return box


class StateHeaderBar(QWidget):
    """Column headings above StateRows, each with a mark-all box.

    The required column has no box on purpose: every game has a limited number
    of slots, so "required for all" could never be applied.
    """

    apply_all = Signal(int)            # state every row should get

    def __init__(self, width: int = COL,
                 labels=("required", "allowed", "blocked"),
                 right_margin: int = 0, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("hdrbar")
        self.setFixedHeight(HDR_H)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 2, right_margin, 2)
        lay.setSpacing(8)
        # Same lead-in as a row: arrow, icon, name - then the columns line up.
        # A spacer item gets no layout spacing after it, the row's label does:
        # hence the extra spacing, or the header sits 8 px left of the boxes.
        lay.addSpacing(LEAD + NAME_W + lay.spacing())
        self.boxes: dict[int, MarkAllBox] = {}
        for state, text in zip((REQUIRED, ALLOWED, BLOCKED), labels):
            col = QWidget()
            col.setObjectName("hdrbar")
            col.setFixedWidth(width)
            cl = QVBoxLayout(col)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(1)
            lbl = QLabel(text)
            lbl.setObjectName("colhdr")
            lbl.setFixedHeight(LBL_H)
            lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cl.addWidget(lbl)
            if state == REQUIRED:
                cl.addSpacing(BOX)
            else:
                box = MarkAllBox(tooltip=f"mark every row as {text} / undo")
                if state == BLOCKED:
                    box.setObjectName("markallblk")
                box.apply_all.connect(
                    lambda on, st=state: self.apply_all.emit(
                        st if on else (BLOCKED if st == ALLOWED else ALLOWED)))
                self.boxes[state] = box
                cl.addWidget(_centered(box, width))
            lay.addWidget(col)
        lay.addStretch(1)

    def reflect(self, blocked: int, total: int) -> None:
        self.boxes[ALLOWED].reflect(total - blocked, total)
        self.boxes[BLOCKED].reflect(blocked, total)


class DualStateHeader(QWidget):
    """Heading that sits exactly above the boxes of a DualStateRow.

    It mirrors the same build-up - stretch, fixed-width block, separator,
    fixed-width block - otherwise the captions drift against the boxes.
    """

    apply_all = Signal(str, int)       # slot, state every row should get

    def __init__(self, labels=("as first", "as second"),
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("hdrbar")
        self.setFixedHeight(HDR_H + LBL_H + 6)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 2, 6, 2)
        lay.setSpacing(8)
        # The same lead-in as a row: flag and name column. Spacer items get
        # no layout spacing, so the row's spacing after the name is added.
        self._lead = QSpacerItem(ADV_ICON + lay.spacing() + ADV_NAME_W + lay.spacing(), 0,
                                 QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        lay.addSpacerItem(self._lead)
        self.boxes: dict[str, dict[int, MarkAllBox]] = {}
        for i, (slot, title) in enumerate(zip(("lead", "support"), labels)):
            if i:
                lay.addSpacing(SLOT_GAP)
            block = slot_stripe(slot)
            bl = QVBoxLayout(block)
            bl.setContentsMargins(SLOT_PAD, 2, SLOT_PAD, 2)
            bl.setSpacing(1)
            top = QLabel(title.upper())
            top.setObjectName("grphdr")
            top.setStyleSheet("padding-top: 0px;")
            top.setFixedHeight(LBL_H)
            top.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            bl.addWidget(top)

            sub = QHBoxLayout()
            sub.setContentsMargins(0, 0, 0, 0)
            sub.setSpacing(0)
            for text in ("R", "a", "b"):
                lbl = QLabel(text)
                lbl.setObjectName("colhdr")
                lbl.setFixedWidth(ACOL)
                lbl.setFixedHeight(LBL_H)
                lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
                sub.addWidget(lbl)
            bl.addLayout(sub)

            marks = QHBoxLayout()
            marks.setContentsMargins(0, 0, 0, 0)
            marks.setSpacing(0)
            self.boxes[slot] = {}
            for state, text in ((REQUIRED, "required"), (ALLOWED, "allowed"),
                                (BLOCKED, "blocked")):
                if state == REQUIRED:
                    spacer = QWidget()
                    spacer.setObjectName("hdrbar")
                    spacer.setFixedWidth(ACOL)
                    spacer.setFixedHeight(BOX)
                    marks.addWidget(spacer)
                    continue
                box = MarkAllBox(tooltip=f"mark every adversary as {text} "
                                         f"in this column / undo")
                if state == BLOCKED:
                    box.setObjectName("markallblk")
                box.apply_all.connect(
                    lambda on, sl=slot, st=state: self.apply_all.emit(
                        sl, st if on else (BLOCKED if st == ALLOWED else ALLOWED)))
                self.boxes[slot][state] = box
                marks.addWidget(_centered(box, ACOL))
            bl.addLayout(marks)
            lay.addWidget(block)
        lay.addStretch(1)

    def set_name_width(self, w: int) -> None:
        """Follows the rows' name column (see DualStateRow.set_name_width)."""
        lay = self.layout()
        self._lead.changeSize(ADV_ICON + lay.spacing() + w + lay.spacing(), 0,
                              QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        lay.invalidate()

    def reflect(self, slot: str, blocked: int, total: int) -> None:
        self.boxes[slot][ALLOWED].reflect(total - blocked, total)
        self.boxes[slot][BLOCKED].reflect(blocked, total)


# ===========================================================================
#  Gallery building blocks (design D)
# ===========================================================================

class RangeSlider(QWidget):
    """Slider with two handles - one window instead of two number fields.

    Qt has no such widget: QSlider has exactly one handle, so this one is
    drawn by hand. The handle nearer the click is the one dragged; handles
    may meet but never pass each other.
    """

    changed = Signal(int, int)

    HANDLE = 18
    TRACK = 9

    def __init__(self, minimum: int = -2, maximum: int = 20,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._min, self._max = minimum, maximum
        self._lo, self._hi = minimum, maximum
        self._drag: str | None = None
        self.setMinimumHeight(30)        # handle, groove, scale
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    # -- values -----------------------------------------------------------
    def values(self) -> tuple[int, int]:
        return self._lo, self._hi

    def set_values(self, lo: int, hi: int) -> None:
        lo = max(self._min, min(self._max, int(lo)))
        hi = max(self._min, min(self._max, int(hi)))
        if hi < lo:
            hi = lo
        if (lo, hi) != (self._lo, self._hi):
            self._lo, self._hi = lo, hi
            self.update()

    def set_range(self, minimum: int, maximum: int) -> None:
        self._min, self._max = minimum, maximum
        self.set_values(self._lo, self._hi)

    # -- geometry ---------------------------------------------------------
    def _groove(self) -> QRectF:
        margin = self.HANDLE / 2 + 1
        # Never higher than the handle allows - it must not be cut at the top.
        y = max((self.height() - 16 - self.TRACK) / 2,
                (self.HANDLE - self.TRACK) / 2 + 0.5)
        return QRectF(margin, y, max(self.width() - 2 * margin, 1), self.TRACK)

    def _x(self, value: int) -> float:
        groove = self._groove()
        frac = (value - self._min) / max(self._max - self._min, 1)
        return groove.left() + frac * groove.width()

    def _value_at(self, x: float) -> int:
        groove = self._groove()
        frac = (x - groove.left()) / max(groove.width(), 1)
        return round(self._min + frac * (self._max - self._min))

    # -- mouse ------------------------------------------------------------
    def mousePressEvent(self, event) -> None:       # noqa: N802 (Qt)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()
        self._drag = "lo" if abs(x - self._x(self._lo)) <= abs(x - self._x(self._hi)) else "hi"
        self._drag_to(x)

    def mouseMoveEvent(self, event) -> None:        # noqa: N802 (Qt)
        if self._drag:
            self._drag_to(event.position().x())

    def mouseReleaseEvent(self, event) -> None:     # noqa: N802 (Qt)
        self._drag = None

    def _drag_to(self, x: float) -> None:
        value = max(self._min, min(self._max, self._value_at(x)))
        lo, hi = self._lo, self._hi
        if self._drag == "lo":
            lo = min(value, hi)
        else:
            hi = max(value, lo)
        if (lo, hi) != (self._lo, self._hi):
            self._lo, self._hi = lo, hi
            self.update()
            self.changed.emit(lo, hi)

    # -- painting ---------------------------------------------------------
    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        groove = self._groove()
        r = self.TRACK / 2

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(LINE))
        p.drawRoundedRect(groove, r, r)

        x1, x2 = self._x(self._lo), self._x(self._hi)
        p.setBrush(QColor(ACC2))
        p.drawRoundedRect(QRectF(x1, groove.top(), max(x2 - x1, 1),
                                 groove.height()), r, r)

        # scale below the groove
        p.setPen(QColor(OFF))
        step = max(1, round((self._max - self._min) / 9))
        f = p.font()
        f.setPointSizeF(7.5)
        p.setFont(f)
        value = self._min
        while value <= self._max:
            p.drawText(QRectF(self._x(value) - 14, groove.bottom() + 3, 28, 13),
                       Qt.AlignmentFlag.AlignHCenter, str(value))
            value += step

        for x in (x1, x2):
            circle = QRectF(x - self.HANDLE / 2,
                            groove.center().y() - self.HANDLE / 2,
                            self.HANDLE, self.HANDLE)
            p.setPen(QPen(QColor(ACC2), 2))
            p.setBrush(QColor(PANEL2))
            p.drawEllipse(circle)


class SpiritTile(QWidget):
    """Round portrait with a name - a spirit or aspect in the gallery.

    A click switches between allowed and blocked, a right click makes it
    required and back again.
    """

    changed = Signal(str, int)

    def __init__(self, key: str, name: str, sub: str = "", size: int = 72,
                 icon_key: str | None = None, italic: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self.state = BLOCKED
        self._size = size
        self._icon_key = icon_key or key
        self._name = name
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(size + 34)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 4)
        lay.setSpacing(4)

        self.pic = QLabel()
        self.pic.setFixedSize(size, size)
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.pic, 0, Qt.AlignmentFlag.AlignHCenter)

        self.lbl = QLabel(name.replace("&", "&&"))
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.lbl.setWordWrap(True)
        self.lbl.setObjectName("tile")
        self.lbl.setFixedHeight(42)
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter
                              | Qt.AlignmentFlag.AlignTop)
        if italic:
            f = self.lbl.font()
            f.setItalic(True)
            self.lbl.setFont(f)
        lay.addWidget(self.lbl)

        self.sub = QLabel(sub.replace("&", "&&"))
        self.sub.setAlignment(Qt.AlignmentFlag.AlignHCenter
                              | Qt.AlignmentFlag.AlignTop)
        self.sub.setObjectName("tilesub")
        self.sub.setWordWrap(True)
        self.sub.setFixedWidth(size + 30)
        self.sub.setVisible(bool(sub))
        lay.addWidget(self.sub, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addStretch(1)

        _pending.append((self.pic, (self._icon_key, name, size, "spirit", None)))

    def set_state(self, state: int) -> None:
        self.state = state
        self.pic.setGraphicsEffect(None)
        if state == BLOCKED:
            eff = QGraphicsOpacityEffect(self.pic)
            eff.setOpacity(0.35)
            self.pic.setGraphicsEffect(eff)
        colour = {REQUIRED: ACC2, ALLOWED: ACC, BLOCKED: LINE}[state]
        self.pic.setStyleSheet(
            f"border: 3px solid {colour}; border-radius: {self._size // 2}px;")
        self.lbl.setStyleSheet(
            f"color: {ACC2}; font-weight: 600;" if state == REQUIRED
            else (f"color: {OFF};" if state == BLOCKED else ""))
        self.setToolTip({REQUIRED: "Required - in every game",
                         ALLOWED: "Allowed - may be drawn",
                         BLOCKED: "Blocked - never drawn"}[state]
                        + "\nClick: allow/block · Right click: required")

    def mousePressEvent(self, event) -> None:       # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            new = BLOCKED if self.state in (ALLOWED, REQUIRED) else ALLOWED
        elif event.button() == Qt.MouseButton.RightButton:
            new = ALLOWED if self.state == REQUIRED else REQUIRED
        else:
            return
        self.changed.emit(self.key, new)


class Chip(QWidget):
    """Tickable tag - scenarios, more compact than a row with a box."""

    toggled = Signal(str, bool)

    def __init__(self, key: str, name: str, suffix: str = "",
                 icon_key: str | None = None, compact: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self._on = False
        self._compact = compact
        self.setObjectName("chip")
        # Ohne dieses Attribut malt ein eigenes QWidget weder Hintergrund
        # noch Rahmen aus dem Stylesheet.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QHBoxLayout(self)
        if compact:
            # In a grid of three: the name gives way, the chip never grows
            # past its column.
            self.setFixedHeight(26)
            lay.setContentsMargins(3, 1, 9, 1)
            lay.setSpacing(6)
        else:
            lay.setContentsMargins(6, 3, 11, 3)
            lay.setSpacing(7)
        icon = 18 if compact else 26
        if icon_key:
            lay.addWidget(icon_label(icon_key, name, icon))
        elif compact:
            spacer = QWidget()
            spacer.setObjectName("hdrbar")
            spacer.setFixedSize(icon, icon)
            lay.addWidget(spacer)
        self.lbl = QLabel(name.replace("&", "&&"))
        if compact:
            self.lbl.setSizePolicy(QSizePolicy.Policy.Ignored,
                                   QSizePolicy.Policy.Preferred)
            self.lbl.setMinimumWidth(40)
            self.lbl.setToolTip(name)
            lay.addWidget(self.lbl, 1)
        else:
            self.lbl.setSizePolicy(QSizePolicy.Policy.Fixed,
                                   QSizePolicy.Policy.Preferred)
            lay.addWidget(self.lbl)
        if suffix:
            self.suf = QLabel(suffix)
            self.suf.setObjectName("tilesub")
            lay.addWidget(self.suf)
        self.set_checked(False)

    def set_checked(self, on: bool) -> None:
        self._on = on
        self.setStyleSheet(
            "QWidget#chip { background: %s; border: 1.5px solid %s;"
            " border-radius: 12px; }"
            "QWidget#chip QLabel { background: transparent; border: 0;"
            " color: %s; %s}"
            % ("#d8c49b" if on else "transparent", ACC2 if on else LINE,
               FG if on else OFF,
               "font-size: 9pt; " if self._compact else ""))

    def is_checked(self) -> bool:
        return self._on

    def mousePressEvent(self, event) -> None:       # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_checked(not self._on)
            self.toggled.emit(self.key, self._on)


class SquareToggle(QWidget):
    """Square with a letter - one board, on or off."""

    toggled = Signal(str, bool)

    def __init__(self, key: str, name: str, width: int = 34,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self._on = False
        self.setObjectName("square")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(7, 0, 7, 0)
        lay.setSpacing(0)
        self.lbl = QLabel(name)
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.lbl)
        self.setMinimumWidth(width)
        self.set_checked(False)

    def set_checked(self, on: bool) -> None:
        self._on = on
        self.setStyleSheet(
            "QWidget#square { background: %s; border: 1px solid %s;"
            " border-radius: 5px; }"
            "QWidget#square QLabel { background: transparent; border: 0;"
            " color: %s; font-weight: 600; }"
            % (ACC2 if on else "transparent", ACC2 if on else LINE,
               ON_ACC if on else OFF))

    def is_checked(self) -> bool:
        return self._on

    def mousePressEvent(self, event) -> None:       # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_checked(not self._on)
            self.toggled.emit(self.key, self._on)


# ===========================================================================
#  Drawn symbols and the pieces of the result band (layout 18)
# ===========================================================================

def _board_paths(scale: float):
    """The stylised board: outline plus three terrain patches, 32-unit grid."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPolygonF

    def poly(*pts):
        return QPolygonF([QPointF(x * scale, y * scale) for x, y in pts])
    outline = poly((3, 10), (14, 3), (29, 9), (26, 25), (9, 29))
    patches = (
        (poly((3, 10), (14, 3), (17, 14), (8, 19)), "#8aa06a"),     # jungle
        (poly((17, 14), (29, 9), (26, 25)), "#c8ad63"),              # sands
        (poly((8, 19), (17, 14), (26, 25), (9, 29)), "#7fa0b2"),     # wetland
    )
    return outline, patches


def board_pixmap(size: int, faded: bool = False):
    """A small island board - stands in where data/boards has no picture."""
    from PySide6.QtGui import QBrush, QPainter, QPixmap
    ratio = 2
    px = QPixmap(size * ratio, size * ratio)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if faded:
        p.setOpacity(0.42)
    outline, patches = _board_paths(size * ratio / 32)
    p.setPen(QPen(QColor("#7d6f4e"), 1.3 * ratio))
    p.setBrush(QBrush(QColor("#cdbb92")))
    p.drawPolygon(outline)
    p.setPen(Qt.PenStyle.NoPen)
    for poly, colour in patches:
        p.setBrush(QBrush(QColor(colour)))
        p.drawPolygon(poly)
    p.setPen(QPen(QColor("#7d6f4e"), 1.3 * ratio))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolygon(outline)
    p.end()
    px.setDevicePixelRatio(ratio)
    return px


def glyph_icon(kind: str, size: int = 20, colour: str = "#6b5a3a"):
    """Button symbols drawn in code: dice, play, link, out."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QBrush, QIcon, QPainter, QPainterPath, QPixmap
    ratio = 2
    s = size * ratio
    px = QPixmap(s, s)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    u = s / 24                                     # 24-unit grid
    pen = QPen(QColor(colour), 1.8 * u)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

    if kind == "dice":
        p.setPen(QPen(QColor(colour), 1.6 * u))
        p.setBrush(QBrush(QColor("#f7f1e3")))
        p.drawRoundedRect(QRectF(3 * u, 3 * u, 18 * u, 18 * u), 4.5 * u, 4.5 * u)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(colour)))
        for x, y in ((8, 8), (16, 8), (12, 12), (8, 16), (16, 16)):
            p.drawEllipse(QPointF(x * u, y * u), 1.7 * u, 1.7 * u)
    elif kind == "play":
        p.setPen(QPen(QColor(colour), 1.7 * u))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(12 * u, 12 * u), 9.2 * u, 9.2 * u)
        tri = QPainterPath()
        tri.moveTo(10 * u, 7.6 * u)
        tri.lineTo(16.4 * u, 12 * u)
        tri.lineTo(10 * u, 16.4 * u)
        tri.closeSubpath()
        p.fillPath(tri, QColor(colour))
    elif kind == "link":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.translate(12 * u, 12 * u)
        p.rotate(-45)
        p.drawRoundedRect(QRectF(-9.5 * u, -3.6 * u, 10.5 * u, 7.2 * u), 3.6 * u, 3.6 * u)
        p.drawRoundedRect(QRectF(-1 * u, -3.6 * u, 10.5 * u, 7.2 * u), 3.6 * u, 3.6 * u)
    elif kind == "out":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        box = QPainterPath()
        box.moveTo(18 * u, 14.5 * u)
        box.lineTo(18 * u, 20 * u)
        box.lineTo(4 * u, 20 * u)
        box.lineTo(4 * u, 6 * u)
        box.lineTo(9.5 * u, 6 * u)
        p.drawPath(box)
        p.drawLine(QPointF(11 * u, 13 * u), QPointF(20 * u, 4 * u))
        p.drawLine(QPointF(13.5 * u, 4 * u), QPointF(20 * u, 4 * u))
        p.drawLine(QPointF(20 * u, 4 * u), QPointF(20 * u, 10.5 * u))
    p.end()
    px.setDevicePixelRatio(ratio)
    return QIcon(px)


def faded(px, opacity: float = 0.4):
    """A paler copy of a picture - for a seat that is not rolled yet."""
    from PySide6.QtGui import QPainter, QPixmap
    out = QPixmap(px.size())
    out.setDevicePixelRatio(px.devicePixelRatio())
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setOpacity(opacity)
    p.drawPixmap(0, 0, px)
    p.end()
    return out


def overlap_icons(pixmaps: list, size: int, step: int, ring: str = "#fbf7ee"):
    """Round pictures overlapping from left to right, the first one in front,
    each set off by a ring in the colour of the card behind it."""
    from PySide6.QtGui import QPainter, QPixmap
    ratio = 2
    n = len(pixmaps)
    w = size + step * (n - 1)
    out = QPixmap(w * ratio, size * ratio)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.scale(ratio, ratio)
    for i in reversed(range(n)):              # the last one at the back
        x = i * step
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ring))
        p.drawEllipse(QRectF(x, 0, size, size))
        px = pixmaps[i]
        p.drawPixmap(QRectF(x + 2, 2, size - 4, size - 4), px, QRectF(px.rect()))
    p.end()
    out.setDevicePixelRatio(ratio)
    return out


_EDGE_CACHE: dict = {}
# One colour per seam: the same edge on both boards that meet there.
SEAM_COLOURS = ("#c2412d", "#2f6fb0", "#3d8a3f", "#8e4bb0",
                "#d98a1c", "#16898a", "#b5367a", "#5b4a2e")
SEAM_NAMES = ("red", "blue", "green", "purple",
              "orange", "teal", "pink", "brown")


def _board_edges(bid: str, img) -> list:
    """The three land edges of a board picture as traced polylines in the
    picture's own pixels (0 top, 1 right, 2 bottom). Balanced boards are a
    60-degree rhombus with the ocean on the left; corners come from the
    silhouette, the line follows the painted rim."""
    key = (bid, img.width(), img.height())
    if key in _EDGE_CACHE:
        return _EDGE_CACHE[key]
    import math
    w, h = img.width(), img.height()
    a = img.convertToFormat(img.Format.Format_Alpha8)
    def solid(x, y):
        return 0 <= x < w and 0 <= y < h and a.pixelColor(int(x), int(y)).alpha() > 128
    # per row only the outermost solid pixels: the extremes lie on the outline
    pts = []
    for y in range(0, h, 2):
        row = [x for x in range(0, w, 2) if solid(x, y)]
        if row:
            pts.append((row[0], y))
            if row[-1] != row[0]:
                pts.append((row[-1], y))
    if not pts:
        _EDGE_CACHE[key] = []
        return []
    def ext(dx, dy):
        return max(pts, key=lambda q: q[0] * dx + q[1] * dy)
    tr, br, bl = ext(1, -0.15), ext(1, 1), ext(-1, 1)
    tl = (tr[0] + bl[0] - br[0], tr[1] + bl[1] - br[1])
    edges = []
    for p0, p1 in ((tl, tr), (tr, br), (br, bl)):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln          # outward for a clockwise outline
        reach = 0.06 * max(w, h)
        line = []
        for k in range(2, 39):
            t = k / 40
            cx, cy = p0[0] + dx * t, p0[1] + dy * t
            best = None
            for step in range(int(-reach), int(reach) + 1):
                x, y = cx + nx * step, cy + ny * step
                if solid(x, y):
                    best = (x, y)
            if best:
                line.append(best)
        edges.append(line)
    _EDGE_CACHE[key] = edges
    return edges


def board_art(bid: str, width: int, faded: bool = False,
              letter: str | None = None, height: int | None = None,
              edges: tuple[tuple[int, int], ...] = ()):
    """A board as the game paints it (data/boards), else the drawn symbol.

    width fixes the size; faded greys it out for a board that is off;
    letter puts the board's name on a small badge in the middle.
    """
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QFont, QImage, QPainter, QPixmap
    ratio = 2
    src = icons.board_image(bid)
    if src is not None:
        img = src.toImage().scaledToWidth(width * ratio,
                                          Qt.TransformationMode.SmoothTransformation)
        h = height * ratio if height else img.height()
    else:
        h = (height or round(width * 0.68)) * ratio
        img = None
    px = QPixmap(width * ratio, h)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if img is not None:
        top = (h - img.height()) / 2
        if faded:
            grey = img.convertToFormat(QImage.Format.Format_Grayscale8) \
                      .convertToFormat(QImage.Format.Format_ARGB32)
            grey.setAlphaChannel(img.convertToFormat(QImage.Format.Format_Alpha8))
            p.setOpacity(0.42)
            p.drawImage(QPointF(0, top), img)
            p.setOpacity(0.30)
            p.drawImage(QPointF(0, top), grey)
            p.setOpacity(1)
        else:
            p.drawImage(QPointF(0, top), img)
        if edges:
            # the edges where the next board lies, traced along the rim
            from PySide6.QtGui import QPainterPath
            lines = _board_edges(bid, src.toImage())
            sc = img.width() / src.width()
            paths = []                   # (path, seam colour)
            for side, seam in edges:
                if not 0 <= side < len(lines) or len(lines[side]) < 2:
                    continue
                path = QPainterPath()
                for k, (x, y) in enumerate(lines[side]):
                    q = QPointF(x * sc, y * sc + top)
                    path.moveTo(q) if k == 0 else path.lineTo(q)
                paths.append((path, SEAM_COLOURS[seam % len(SEAM_COLOURS)]))
            p.setBrush(Qt.BrushStyle.NoBrush)
            # a light halo first, then the line, so it reads on any ground
            def stroke(colour, wid):
                pen = QPen(colour, wid * ratio)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                p.setPen(pen)
            stroke(QColor(255, 248, 230, 230), 5.6)
            for path, _ in paths:
                p.drawPath(path)
            for path, colour in paths:
                stroke(QColor(colour), 3.0)
                p.drawPath(path)
    else:
        side = h / ratio
        sym = board_pixmap(int(side), faded=faded)
        p.drawPixmap(QRectF((width * ratio - side * ratio) / 2, 0,
                            side * ratio, side * ratio), sym, QRectF(sym.rect()))
    if letter:
        f = QFont()
        f.setPixelSize(int(11.5 * ratio))
        f.setWeight(QFont.Weight.ExtraBold)
        p.setFont(f)
        tw = p.fontMetrics().horizontalAdvance(letter)
        bh = 18 * ratio
        bw = max(bh, tw + 8 * ratio)
        r = QRectF((width * ratio - bw) / 2, (h - bh) / 2, bw, bh)
        p.setPen(QPen(QColor(ACC2), 1.5 * ratio))
        p.setBrush(QColor(247, 241, 227, 235))
        p.drawRoundedRect(r, bh / 2, bh / 2)
        p.setPen(QColor(FG))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, letter)
    p.end()
    px.setDevicePixelRatio(ratio)
    return px


class BoardToggle(QWidget):
    """One board as the game paints it, with its letter - on or off."""

    toggled = Signal(str, bool)
    HEIGHT = 50

    def __init__(self, key: str, name: str, art_w: int = 62,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self._on = False
        self._art_w = art_w
        self.setObjectName("boardt")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._h = self.HEIGHT
        self.setFixedHeight(self._h)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(5, 0, 8, 0)
        lay.setSpacing(6)
        lay.addStretch(1)
        self.pic = QLabel()
        lay.addWidget(self.pic)
        self.lbl = QLabel(name)
        lay.addWidget(self.lbl)
        lay.addStretch(1)
        self._max_w = art_w
        self.setMinimumWidth(self.ART_MIN + 40)
        self.set_checked(False)

    ART_MIN = 30

    def resizeEvent(self, event) -> None:           # noqa: N802 (Qt)
        """The picture gives way in a narrow window, the letter stays."""
        if event is not None:
            super().resizeEvent(event)
        room = self.width() - 19 - self.lbl.sizeHint().width()
        w = max(self.ART_MIN, min(self._max_w, room))
        if w != self._art_w:
            self._art_w = w
            self._paint_art()

    def _paint_art(self) -> None:
        self.pic.setPixmap(board_art(self.key, self._art_w, faded=not self._on,
                                     height=self._h - 8))

    def set_height(self, h: int, art_w: int) -> None:
        """Lower tiles in a small window."""
        if h == self._h and art_w == self._max_w:
            return
        self._h, self._max_w = h, art_w
        self.setFixedHeight(h)
        self._art_w = 0
        self.resizeEvent(None) if self.width() > 0 else self._paint_art()

    def set_checked(self, on: bool) -> None:
        self._on = on
        self._paint_art()
        self.setStyleSheet(
            "QWidget#boardt { background: %s; border: 1.5px solid %s;"
            " border-radius: 8px; }"
            "QWidget#boardt QLabel { background: transparent; border: 0;"
            " color: %s; font-size: 14px; font-weight: 800; }"
            % ("#d8c49b" if on else "transparent", ACC2 if on else LINE,
               FG if on else OFF))

    def is_checked(self) -> bool:
        return self._on

    def mousePressEvent(self, event) -> None:       # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_checked(not self._on)
            self.toggled.emit(self.key, self._on)
