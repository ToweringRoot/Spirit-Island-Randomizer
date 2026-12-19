"""The app's own icons, drawn in code: the seal for the app and every
window (each window with its own sign), and the small signs in front of the
section headings. Nothing here comes from the game.
"""
from __future__ import annotations

import math
from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

BROWN, LIGHT, SANDS = "#8a5a2b", "#f7f1e3", "#d2b56a"

# Section headings: "seal" (brown disc, light sign) or "line" (brown strokes)
SECTION_STYLE = "seal"

# --- signs on a 24-unit grid, drawn as strokes -------------------------------
GLYPH = {
    'config': '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    'difficulty': '<path d="M4 17a8 8 0 0 1 16 0"/><path d="M12 17l4.2-5"/><circle cx="12" cy="17" r="1.2"/>',
    'players': '<circle cx="9" cy="8.5" r="3"/><path d="M3.5 19.5c0-3.2 2.4-5.4 5.5-5.4s5.5 2.2 5.5 5.4"/><circle cx="16.5" cy="9.5" r="2.4"/><path d="M15.5 14.4c2.6 0 5 1.6 5 4.6"/>',
    'events': '<rect x="7" y="3.5" width="11" height="15" rx="2"/><path d="M5 7v12a2 2 0 0 0 2 2h8"/><path d="M12.5 7.5v5M12.5 15v.3"/>',
    'expansions': '<path d="M3 8l9-4 9 4-9 4z"/><path d="M3 8v8l9 4 9-4V8M12 12v8"/>',
    'pool': '<path d="M11.10,12.00 L10.95,11.76 L10.87,11.46 L10.89,11.11 L11.00,10.75 L11.23,10.40 L11.57,10.10 L12.00,9.88 L12.51,9.76 L13.07,9.77 L13.65,9.93 L14.21,10.24 L14.70,10.70 L15.10,11.29 L15.35,12.00 L15.44,12.78 L15.33,13.61 L15.03,14.42 L14.53,15.17 L13.83,15.81 L12.98,16.29 L12.00,16.57 L10.94,16.63 L9.86,16.44 L8.82,15.99 L7.88,15.29 L7.09,14.36 L6.52,13.25 L6.20,12.00 L6.17,10.67 L6.46,9.33 L7.05,8.06 L7.95,6.92 L9.10,5.99 L10.48,5.32 L12.00,4.97 L13.60,4.98 L15.20,5.36 L16.71,6.10 L18.04,7.18 L19.12,8.57 L19.87,10.20 L20.25,12.00 L20.21,13.87 L19.75,15.73 L18.86,17.47 L17.58,19.00"/>',
    'map': '<path d="M3 9.5L10 4l11 4-2.2 11L7 21z"/><path d="M10 4l1.5 7.5L19 18"/>',
    'adversaries': '<path d="M4.5 22V2.5"/><path d="M4.5 5c3-2.2 5.6-2.2 8.2 0s5.2 2.2 8.3 0v9.2c-3.1 2.2-5.7 2.2-8.3 0s-5.2-2.2-8.2 0"/><path d="M8 9.6c1.5-.8 3-.8 4.5 0" opacity=".9"/>',
    'scenarios': '<path d="M7 4h11a2 2 0 0 1 0 4h-2"/><path d="M7 4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8"/><path d="M9.5 11h5M9.5 14.5h5"/>',
    'spiritsboards': '<circle cx="7.5" cy="9" r="4.5"/><path d="M12.5 15l4-3.5 5 1.5-1 6.5-6.5 1z"/><path d="M4 20h6"/>',
}

WINDOW = {
    "trash": '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12M10.5 10.5v5.5M13.5 10.5v5.5"/>',
    "reset": '<path d="M5 12a7 7 0 1 0 2.1-5"/><path d="M5 4.5V9h4.5"/>',
    "export": '<path d="M12 14.5V4M8 8l4-4 4 4M5 13.5V19h14v-5.5"/>',
    "import": '<path d="M12 4v10.5M8 10.5l4 4 4-4M5 13.5V19h14v-5.5"/>',
    "folder": '<path d="M3.5 7V18.5h17V9h-8.5l-2-2.5H3.5Z"/>',
}


def _gear(cx: float, cy: float, r_out: float, r_in: float, teeth: int, hole: float) -> str:
    pts = []
    for i in range(teeth * 4):
        a = 2 * math.pi * i / (teeth * 4) - math.pi / 2
        r = r_out if i % 4 in (1, 2) else r_in
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return (f'<path fill-rule="evenodd" d="M{" L".join(pts)} Z M{cx + hole},{cy} '
            f'a{hole},{hole} 0 1 0 {-2 * hole},0 a{hole},{hole} 0 1 0 {2 * hole},0 Z"/>')


SEAL = (f'<circle cx="32" cy="32" r="29" fill="{BROWN}"/>'
        f'<circle cx="32" cy="32" r="25" fill="none" stroke="{LIGHT}" stroke-width="1.4" '
        f'stroke-dasharray="2.2 2.6" opacity=".7"/>')


def window_svg(kind: str) -> str:
    """The seal (64-unit grid): spiral and pips for the app, a sign for a window."""
    if kind == "app":
        inner = (f'<path d="M32 32 m0 -3 a3 3 0 1 1 -3 3 a6 6 0 0 1 6 -6 a9 9 0 0 1 9 9 '
                 f'a12 12 0 0 1 -12 12 a15 15 0 0 1 -15 -15" fill="none" stroke="{LIGHT}" '
                 f'stroke-width="3.2" stroke-linecap="round"/>'
                 + "".join(f'<circle cx="{x}" cy="{y}" r="2.6" fill="{SANDS}"/>'
                           for x, y in ((45, 17), (50, 23), (47, 46))))
    elif kind == "gear":
        inner = (f'<g fill="{LIGHT}" transform="translate(16,16) scale({32 / 24})">'
                 f'{_gear(12, 12, 10, 7.6, 8, 3.2)}</g>')
    else:
        inner = (f'<g fill="none" stroke="{LIGHT}" stroke-width="2.6" stroke-linecap="round" '
                 f'stroke-linejoin="round" transform="translate(16,16) scale({32 / 24})">'
                 f'{WINDOW[kind]}</g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{SEAL}{inner}</svg>'


def section_svg(kind: str) -> str:
    if SECTION_STYLE == "seal":
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                f'<circle cx="12" cy="12" r="11.5" fill="{BROWN}"/>'
                f'<g transform="translate(4.2,4.2) scale(.65)" fill="none" stroke="{LIGHT}" '
                f'stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">'
                f'{GLYPH[kind]}</g></svg>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" '
            f'stroke="{BROWN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'{GLYPH[kind]}</g></svg>')


def _render(svg: str, px: int) -> QPixmap:
    r = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    img = QImage(px, px, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r.render(p, QRectF(0, 0, px, px))
    p.end()
    return QPixmap.fromImage(img)


@lru_cache(maxsize=None)
def window_icon(kind: str = "app") -> QIcon:
    """Icon for the app ("app") or a window ("gear", "trash", ...)."""
    icon = QIcon()
    for s in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        icon.addPixmap(_render(window_svg(kind), s))
    return icon


@lru_cache(maxsize=None)
def section_pixmap(kind: str, size: int = 16) -> QPixmap:
    px = _render(section_svg(kind), size * 2)
    px.setDevicePixelRatio(2)
    return px


def write_ico(path) -> bool:
    """The app icon as a Windows .ico (for the built exe)."""
    from io import BytesIO
    try:
        from PIL import Image
    except ImportError:
        return False
    from PySide6.QtCore import QBuffer, QIODevice
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    _render(window_svg("app"), 256).save(buf, "PNG")
    img = Image.open(BytesIO(bytes(buf.data())))
    img.save(path, sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    return True


# --------------------------------------------------------------------------- #
# Dialogs that carry their own sign
# --------------------------------------------------------------------------- #
def ask(parent, title: str, text: str, kind: str) -> bool:
    """Yes/No question in a window with its own icon."""
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Icon.Question, title, text,
                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                      parent)
    box.setWindowIcon(window_icon(kind))
    return box.exec() == QMessageBox.StandardButton.Yes


def file_dialog(parent, title: str, start: str, kind: str, mode: str,
                pattern: str = "") -> str:
    """Qt's own file dialog - the system one cannot carry an icon.

    mode: "save", "open" or "dir". Returns the chosen path or "".
    """
    from PySide6.QtWidgets import QFileDialog
    dlg = QFileDialog(parent, title, start, pattern)
    dlg.setOption(QFileDialog.Option.DontUseNativeDialog, True)
    dlg.setWindowIcon(window_icon(kind))
    if mode == "save":
        dlg.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dlg.setFileMode(QFileDialog.FileMode.AnyFile)
        if pattern:
            dlg.setDefaultSuffix("json")
    elif mode == "dir":
        dlg.setFileMode(QFileDialog.FileMode.Directory)
        dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)
    else:
        dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
    dlg.resize(760, 460)
    if dlg.exec() and dlg.selectedFiles():
        return dlg.selectedFiles()[0]
    return ""
