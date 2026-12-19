"""Entry point.

Run directly:     python app/main.py
As a package:     python -m app.main
"""
from __future__ import annotations

import sys
from pathlib import Path

# If Qt is missing, the starter should be able to report that cleanly - exit
# code 3. The import costs nothing extra: Qt is needed right afterwards anyway,
# and within one process Python loads a module only once.
try:
    import PySide6  # noqa: F401
except ImportError:
    print("PySide6 is missing.  pip install PySide6", file=sys.stderr)
    raise SystemExit(3) from None

# Allows calling the file directly, without installing the package first.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app import launcher, paths  # noqa: F401
    from app.model import Content
    from app.ui.main_window import MainWindow
    from app.version import APP_NAME, VERSION
else:
    from . import launcher, paths  # noqa: F401
    from .model import Content
    from .ui.main_window import MainWindow
    from .version import APP_NAME, VERSION


def main() -> int:
    from PySide6.QtWidgets import QApplication, QMessageBox

    # Windows groups taskbar buttons by app id; without one, a run from
    # source would show Python's icon instead of the seal.
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "SpiritIslandRandomizer")
        except (AttributeError, OSError):
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    if __package__ in (None, ""):
        from app.ui import seal
    else:
        from .ui import seal
    app.setWindowIcon(seal.window_icon("app"))

    try:
        content = Content.load()
    except (OSError, ValueError, KeyError) as exc:
        QMessageBox.critical(None, APP_NAME,
                             "data/content.json could not be read:\n\n"
                             f"{exc}\n\nExpected at:\n{paths.content_file()}")
        return 2

    # First start: copy the pictures from the user's own game, so the window
    # comes up with them (the app ships without the game's art).
    if __package__ in (None, ""):
        from app.ui import fetch_art
    else:
        from .ui import fetch_art
    fetch_art.on_start()

    win = MainWindow(content)
    # Maximised, not true fullscreen: the window keeps its title bar, so it can
    # still be moved to the other screen or shrunk.
    win.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
