"""The configuration list: a field like the other drop-downs that opens a
panel with the saved configurations - drag them into any order - and, set
apart at the bottom, the field for saving a new one."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QGraphicsDropShadowEffect,
                               QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QPushButton, QSizePolicy,
                               QStyle, QStyledItemDelegate, QVBoxLayout, QWidget)

from .style import ACC2, DIM, FG, LINE, OFF, PANEL2, PANEL3

ROW_H = 32
NONE_TEXT = "— current settings —"


class _RowDelegate(QStyledItemDelegate):
    """Grip, tick for the loaded one, name, and "last used" on the right."""

    def __init__(self, picker: "ConfigPicker"):
        super().__init__(picker)
        self.picker = picker

    def sizeHint(self, option, index):              # noqa: N802 (Qt)
        return QSize(option.rect.width(), ROW_H)

    def paint(self, p: QPainter, option, index) -> None:
        name = index.data(Qt.ItemDataRole.DisplayRole)
        current = name == self.picker.current
        r = option.rect.adjusted(2, 1, -2, -1)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hover = option.state & QStyle.StateFlag.State_MouseOver
        if hover:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PANEL3))
            p.drawRoundedRect(r, 6, 6)
        # grip: six dots
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(OFF if not hover else DIM))
        gx, gy = r.left() + 10, r.center().y()
        for dx in (0, 4):
            for dy in (-5, 0, 5):
                p.drawEllipse(QPoint(gx + dx, gy + dy), 1, 1)
        x = r.left() + 26
        if current:
            pen = QPen(QColor(ACC2), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            cy = r.center().y()
            p.drawPolyline([QPoint(x, cy), QPoint(x + 4, cy + 4), QPoint(x + 11, cy - 4)])
        x += 20
        f = QFont(option.font)
        f.setBold(current)
        p.setFont(f)
        p.setPen(QColor(ACC2 if current else FG))
        meta_w = 70 if current else 0
        text_rect = QRect(x, r.top(), r.right() - x - meta_w - 6, r.height())
        p.drawText(text_rect, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                   p.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight,
                                              text_rect.width()))
        if current:
            f2 = QFont(option.font)
            f2.setPointSizeF(max(7.0, f2.pointSizeF() - 1.5))
            p.setFont(f2)
            p.setPen(QColor(OFF))
            p.drawText(QRect(r.right() - meta_w - 4, r.top(), meta_w, r.height()),
                       int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight),
                       "last used")
        p.restore()


class _Popup(QWidget):
    """The opened list - a pop-up window with a soft shadow."""

    def __init__(self, picker: "ConfigPicker"):
        super().__init__(picker, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.picker = picker
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 4, 10, 14)      # room for the shadow
        panel = QFrame()
        panel.setObjectName("cfgpopup")
        shadow = QGraphicsDropShadowEffect(panel)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(60, 40, 15, 70))
        panel.setGraphicsEffect(shadow)
        outer.addWidget(panel)

        lay = QVBoxLayout(panel)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(2)
        head = QLabel("SAVED CONFIGURATIONS · DRAG TO REORDER")
        head.setObjectName("menusec")
        lay.addWidget(head)

        self.list = QListWidget()
        self.list.setObjectName("cfglist")
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setMouseTracking(True)
        self.list.setItemDelegate(_RowDelegate(picker))
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.itemClicked.connect(self._picked)
        self.list.model().rowsMoved.connect(self._moved)
        lay.addWidget(self.list)
        self.empty = QLabel("nothing saved yet")
        self.empty.setObjectName("mini")
        self.empty.setContentsMargins(8, 4, 8, 4)
        lay.addWidget(self.empty)

        box = QFrame()
        box.setObjectName("newbox")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(8, 8, 8, 6)
        bl.setSpacing(5)
        sec = QLabel("NEW CONFIGURATION")
        sec.setObjectName("menusec")
        bl.addWidget(sec)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.name = QLineEdit()
        self.name.setPlaceholderText("name a new configuration")
        self.name.setFixedHeight(30)
        self.name.returnPressed.connect(self._save)
        row.addWidget(self.name, 1)
        save = QPushButton("save")
        save.setObjectName("savesmall")
        save.setFixedHeight(30)
        save.clicked.connect(self._save)
        row.addWidget(save)
        bl.addLayout(row)
        hint = QLabel("saves the settings as they are now")
        hint.setObjectName("mini")
        bl.addWidget(hint)
        lay.addSpacing(8)
        lay.addWidget(box)

    def fill(self, names: list[str]) -> None:
        self.list.clear()
        for n in names:
            it = QListWidgetItem(n)
            it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                        | Qt.ItemFlag.ItemIsDragEnabled)
            self.list.addItem(it)
        rows = min(len(names), 9)
        self.list.setFixedHeight(rows * ROW_H + 4)
        self.list.setVisible(bool(names))
        self.empty.setVisible(not names)
        self.name.clear()

    def _picked(self, item: QListWidgetItem) -> None:
        self.hide()
        self.picker.selected.emit(item.text())

    def _moved(self, *_args) -> None:
        names = [self.list.item(i).text() for i in range(self.list.count())]
        self.picker.reordered.emit(names)

    def _save(self) -> None:
        name = self.name.text().strip()
        if not name:
            self.name.setFocus()
            return
        self.hide()
        self.picker.save_requested.emit(name)


class ConfigPicker(QPushButton):
    """Looks like the other drop-down fields; opens the configuration panel."""

    selected = Signal(str)
    save_requested = Signal(str)
    reordered = Signal(list)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("picker")
        self.current: str | None = None
        self.names: list[str] = []
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.clicked.connect(self.open)
        self.popup = _Popup(self)
        self._show_text()

    def set_names(self, names: list[str], current: str | None) -> None:
        self.names = list(names)
        self.current = current if current in names else None
        self._show_text()

    def _show_text(self) -> None:
        self.setText(self.current or NONE_TEXT)
        self.setToolTip(self.current or "no configuration loaded")

    def open(self) -> None:
        self.popup.fill(self.names)
        width = max(self.width() + 80, 330)
        self.popup.setFixedWidth(width + 20)
        self.popup.adjustSize()
        self.popup.move(self.mapToGlobal(QPoint(-10, self.height())))
        self.popup.show()
        self.popup.name.setFocus()

    def paintEvent(self, event) -> None:            # noqa: N802 (Qt)
        super().paintEvent(event)
        # the caret on the right, like a drop-down
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(DIM), 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        x, y = self.width() - 16, self.height() // 2 - 2
        p.drawPolyline([QPoint(x - 4, y), QPoint(x, y + 4), QPoint(x + 4, y)])
        p.end()
