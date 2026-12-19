"""Settings of the app itself: where the game lives.

Launching needs no path - Steam resolves the steam:// link. The game folder
is only read when the pictures are pulled out of the game files.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QVBoxLayout)

from .. import extract, gamedir, storage
from . import fetch_art, icons, seal
from .style import DIM, WARN


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setWindowIcon(seal.window_icon("gear"))
        self.setMinimumWidth(620)
        self.app = storage.load_app_settings()

        lay = QVBoxLayout(self)
        lay.setSpacing(8)

        head = QLabel("<b>Game folder</b> (Spirit Island Digital)")
        lay.addWidget(head)

        row = QHBoxLayout()
        self.ed_dir = QLineEdit()
        self.ed_dir.setReadOnly(True)
        self.ed_dir.setPlaceholderText("not found")
        row.addWidget(self.ed_dir, 1)
        b = QPushButton("choose…")
        b.clicked.connect(self.on_choose)
        row.addWidget(b)
        b = QPushButton("detect")
        b.setToolTip("look in the Steam libraries again")
        b.clicked.connect(self.on_detect)
        row.addWidget(b)
        lay.addLayout(row)

        self.lbl_state = QLabel()
        self.lbl_state.setWordWrap(True)
        lay.addWidget(self.lbl_state)

        info = QLabel(
            "Launching needs <b>no</b> path: the app starts the game through "
            "Steam's <code>steam://</code> link, Steam finds the game itself.<br>"
            "The folder is only read when the portraits, board pictures and "
            "the ship are copied from the game files (on the first start, or "
            "with <b>fetch pictures</b> below)."
            "<br><br>Pick the folder that holds <code>SpiritIsland_Data</code>, "
            "usually<br><code>&lt;Steam library&gt;\\steamapps\\common\\Spirit "
            "Island</code><br>In Steam: right-click the game › Manage › Browse "
            "local files shows it.")
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {DIM};")
        lay.addWidget(info)

        prow = QHBoxLayout()
        self.lbl_pics = QLabel()
        self.lbl_pics.setStyleSheet(f"color: {DIM};")
        prow.addWidget(self.lbl_pics, 1)
        self.btn_fetch = QPushButton("fetch pictures")
        self.btn_fetch.setToolTip("copy the portraits, boards and the ship "
                                  "from the game again")
        self.btn_fetch.clicked.connect(self.on_fetch)
        prow.addWidget(self.btn_fetch)
        lay.addLayout(prow)
        self._count_pics()

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.on_ok)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

        self._root: Path | None = gamedir.find(self.app.get("game_dir"))
        self._auto = gamedir.game_root(self.app.get("game_dir")) is None
        self._show()

    def _show(self) -> None:
        self.ed_dir.setText(str(self._root) if self._root else "")
        if self._root is None:
            self.lbl_state.setText("Not found in the Steam libraries - choose "
                                   "it by hand. Launching works anyway.")
            self.lbl_state.setStyleSheet(f"color: {WARN};")
        else:
            how = "found automatically" if self._auto else "chosen"
            self.lbl_state.setText(f"✓ game files {how}")
            self.lbl_state.setStyleSheet("")

    def _count_pics(self, note: str = "") -> None:
        self.lbl_pics.setText(f"Pictures from the game: "
                              f"{icons.have_real_images()} portraits, "
                              f"{icons.have_board_images()} boards{note}")

    def on_fetch(self) -> None:
        if self._root is None:
            self.lbl_state.setText("Choose the game folder first.")
            self.lbl_state.setStyleSheet(f"color: {WARN};")
            return
        if not extract.available():
            self.lbl_state.setText("Fetching needs UnityPy (pip install "
                                   "UnityPy) - the built app has it.")
            self.lbl_state.setStyleSheet(f"color: {WARN};")
            return
        fetch_art.fetch(self._root / gamedir.DATA, self)
        self._count_pics(" - shown everywhere after a restart")

    def on_choose(self) -> None:
        start = str(self._root) if self._root else ""
        path = seal.file_dialog(self, "Spirit Island game folder", start,
                                "folder", "dir")
        if not path:
            return
        root = gamedir.game_root(path)
        if root is None:
            self.lbl_state.setText(f"No SpiritIsland_Data in {path} - that is "
                                   "not the game folder.")
            self.lbl_state.setStyleSheet(f"color: {WARN};")
            return
        self._root, self._auto = root, False
        self._show()

    def on_detect(self) -> None:
        self._root, self._auto = gamedir.detect(), True
        self._show()

    def on_ok(self) -> None:
        # A found folder is not stored, so a moved game is found again.
        self.app["game_dir"] = None if self._auto or not self._root \
            else str(self._root)
        storage.save_app_settings(self.app)
        self.accept()
