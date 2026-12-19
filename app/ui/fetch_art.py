"""Copy the pictures from the user's own game, with a small progress window.

On the first start (no pictures yet, game found), and again after an update
of the app or the game, this runs before the main window is built, so the
window comes up with the game's portraits, boards and ship in place. The
settings dialog can run it again by hand.
"""
from __future__ import annotations

import shutil
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QProgressBar,
                               QPushButton, QVBoxLayout)

from .. import extract, gamedir, paths, storage
from . import icons, seal
from .style import ACC2, DIM, LINE, PANEL2, QSS, WARN


def have_art() -> bool:
    return icons.have_real_images() > 0 or icons.have_board_images() > 0


class FetchDialog(QDialog):
    """Runs extract.extract_all in a thread; the window stays responsive."""

    def __init__(self, data: Path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Spirit Island Randomizer")
        self.setWindowIcon(seal.window_icon("app"))
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self.setStyleSheet(QSS)
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(10)
        head = QLabel("<b>Fetching the pictures from your game</b>")
        lay.addWidget(head)
        info = QLabel("Portraits, boards and the ship are copied once from "
                      "your Spirit Island installation. The game itself is "
                      "only read.")
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {DIM};")
        lay.addWidget(info)
        bar = QProgressBar()
        bar.setRange(0, 0)                      # busy, no known end
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        bar.setStyleSheet(f"QProgressBar {{ background: {PANEL2}; border: 1px solid {LINE};"
                          f" border-radius: 4px; }} QProgressBar::chunk {{"
                          f" background: {ACC2}; border-radius: 3px; }}")
        lay.addWidget(bar)
        self.lbl = QLabel("starting…")
        self.lbl.setStyleSheet(f"color: {DIM};")
        lay.addWidget(self.lbl)

        self.result: dict[str, int] | None = None
        self._step = ""
        self._data = data
        self._thread = threading.Thread(target=self._work, daemon=True)
        self._poll = QTimer(self)
        self._poll.timeout.connect(self._check)

    def _work(self) -> None:
        out = paths.art_dir()
        try:
            self.result = extract.extract_all(
                self._data, out, paths.content_file(),
                progress=lambda s: setattr(self, "_step", s))
        except Exception:                                   # noqa: BLE001
            # kept for a bug report; the app goes on with drawn icons
            import traceback
            try:
                (paths.userdata_dir() / "fetch-error.txt").write_text(
                    traceback.format_exc(), encoding="utf-8")
            except OSError:
                pass
            self.result = {"portraits": 0, "boards": 0, "ship": 0}

    def exec(self) -> int:                                  # noqa: A003
        self._thread.start()
        self._poll.start(100)
        return super().exec()

    def _check(self) -> None:
        if self._step:
            self.lbl.setText(self._step)
        if not self._thread.is_alive():
            self._poll.stop()
            self.accept()

    def reject(self) -> None:                               # Esc: wait it out
        pass


def fetch(data: Path, parent=None) -> dict[str, int]:
    """Copy everything, then start the thumbnails afresh."""
    dlg = FetchDialog(data, parent)
    dlg.exec()
    if extract.errors:
        try:
            (paths.userdata_dir() / "fetch-error.txt").write_text(
                "\n".join(extract.errors), encoding="utf-8")
        except OSError:
            pass
    shutil.rmtree(paths.userdata_dir() / "iconcache", ignore_errors=True)
    icons.clear_cache()
    return dlg.result or {"portraits": 0, "boards": 0, "ship": 0}


class NotFoundDialog(QDialog):
    """First start without the game found: say so, and offer to pick the
    folder. Shown once; the gear › fetch pictures does it later too."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Spirit Island Randomizer")
        self.setWindowIcon(seal.window_icon("app"))
        self.setStyleSheet(QSS)
        self.setMinimumWidth(500)
        self.root: Path | None = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(QLabel("<b>Spirit Island was not found</b>"))
        info = QLabel("The app could not find the game in your Steam libraries, "
                      "so it shows drawn icons for now. Point it to the game "
                      "folder and it copies the spirit portraits, the boards "
                      "and the ship from there.<br><br>"
                      "Launching works either way.")
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {DIM};")
        lay.addWidget(info)
        self.lbl = QLabel("")
        self.lbl.setWordWrap(True)
        self.lbl.setStyleSheet(f"color: {WARN};")
        self.lbl.hide()
        lay.addWidget(self.lbl)
        row = QHBoxLayout()
        row.addStretch(1)
        later = QPushButton("Not now")
        later.clicked.connect(self.reject)
        row.addWidget(later)
        pick = QPushButton("Choose game folder…")
        pick.setDefault(True)
        pick.clicked.connect(self.on_pick)
        row.addWidget(pick)
        lay.addLayout(row)

    def on_pick(self) -> None:
        path = seal.file_dialog(self, "Spirit Island game folder", "",
                                "folder", "dir")
        if not path:
            return
        root = gamedir.game_root(path)
        if root is None:
            self.lbl.setText(f"No SpiritIsland_Data in {path} - pick the folder "
                             "that holds it, usually <Steam library>\\steamapps"
                             "\\common\\Spirit Island.")
            self.lbl.show()
            self.adjustSize()
            return
        self.root = root
        self.accept()


def _art_key(root: Path) -> str:
    """What the pictures were copied from: the app's list of spirits,
    aspects and scenarios, and the game's own files. When an update of the
    app adds a spirit, or the game itself is updated, the key changes and
    the pictures are copied again."""
    import hashlib
    h = hashlib.sha1()
    try:
        h.update(paths.content_file().read_bytes())
    except OSError:
        pass
    data = root / gamedir.DATA
    h.update(str(root).encode())
    h.update(f"extract:{extract.EXTRACT_VERSION}".encode())
    for f in extract.sources(data):
        try:
            h.update(f"{f.name}:{f.stat().st_size}".encode())
        except OSError:
            continue
    return h.hexdigest()[:16]


def on_start() -> None:
    """Copy the pictures when there are none yet, and again after an update
    of the app or the game (new spirits, new art). Done once per state, so a
    game without pictures does not ask again on every start."""
    if not extract.available():
        return
    app = storage.load_app_settings()
    root = gamedir.find(app.get("game_dir"))
    if root is None:
        # Not found and nothing to show yet: say so once, offer the folder.
        if have_art() or app.get("art_hint_done"):
            return
        dlg = NotFoundDialog()
        dlg.exec()
        app["art_hint_done"] = True
        if dlg.root is not None:
            app["game_dir"] = str(dlg.root)
        storage.save_app_settings(app)
        if dlg.root is None:
            return
        root = dlg.root
    key = _art_key(root)
    if app.get("art_key") == key:
        return
    fetch(root / gamedir.DATA)
    app = storage.load_app_settings()
    app["art_key"] = key
    app.pop("art_tried", None)
    storage.save_app_settings(app)
