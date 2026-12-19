"""Round icons for spirits and adversaries.

If data/icons/<Id>.png (or .jpg/.webp) holds a picture, it is used with a
round crop. If none exists, the app draws one itself: a circle with a
gradient and a monogram.

The colour is derived from the identifier, but not taken freely from the
hash - it comes from a tuned palette, so the icons stay distinguishable
side by side instead of turning muddy. Adversaries get their own, warmer
palette and a doubled ring, so they read apart from spirits at a glance.

Optional: if a spirit in data/content.json carries an "elements" field
(e.g. ["fire", "air"]), the app draws those element colours as small dots
along the lower edge. Without the field nothing happens.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap)

from .. import paths

SIZE = 26
SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
SOURCE_PX = 256          # edge length of the cached thumbnail
_cache: dict[tuple[str, int, str], QPixmap] = {}
_sources: dict[str, QPixmap | None] = {}

# Tuned palettes instead of free hash colours. The spirit tones stay in the
# natural spectrum, the adversary tones are warmer and less saturated.
SPIRIT_HUES = [
    (152, 0.52, 0.56),   # green
    (186, 0.50, 0.58),   # turquoise
    (205, 0.54, 0.60),   # sky blue
    (224, 0.48, 0.60),   # blue
    (258, 0.42, 0.60),   # violet
    (288, 0.40, 0.58),   # magenta
    (330, 0.44, 0.58),   # pink
    (14, 0.52, 0.60),    # terracotta
    (36, 0.58, 0.60),    # amber
    (62, 0.50, 0.55),    # olive
    (96, 0.46, 0.54),    # leaf green
    (172, 0.46, 0.52),   # petrol
]
ADVERSARY_HUES = [
    (8, 0.46, 0.50), (24, 0.48, 0.52), (38, 0.44, 0.50),
    (352, 0.42, 0.50), (20, 0.34, 0.44), (44, 0.36, 0.46),
]

ELEMENT_COLORS = {
    "sun": "#e8c35a", "moon": "#c7cfe0", "fire": "#d9603f",
    "air": "#9fd0e0", "water": "#5aa7d9", "earth": "#b08455",
    "plant": "#6fbf72", "animal": "#c98a4b",
}

SKIP_WORDS = {"of", "the", "a", "as", "in", "up", "from", "behind", "and",
              "your", "beneath", "like", "its", "down", "under", "watch"}


def art_dir(kind: str) -> Path:
    """Where the game's pictures of one kind lie: userdata/art/<kind> (copied
    from the game on the first start or with "fetch pictures"), else
    data/<kind> next to the app (from source, _dev/extract_unity.py)."""
    for d in (paths.art_dir() / kind, paths.app_root() / "data" / kind,
              paths.resource_dir() / kind):
        if d.is_dir() and any(f.suffix.lower() in SUFFIXES for f in d.iterdir()):
            return d
    return paths.art_dir() / kind


def icons_dir() -> Path:
    return art_dir("icons")


def _image_for(key: str) -> Path | None:
    base = icons_dir()
    for suffix in SUFFIXES:
        candidate = base / f"{key}{suffix}"
        if candidate.is_file():
            return candidate
    return None


SMALL_FILE = 600 * 1024   # below this a disk cache does not pay off


def has_image(key: str) -> bool:
    """True when a real picture exists for this key."""
    return _image_for(key) is not None


def _crop_rect(width: int, height: int) -> QRectF:
    """Square section of the picture for the round icon.

    A spirit panel is wide: illustration top left, rules text to the right.
    A centred crop would therefore show tables. So crop wide pictures from
    the upper left area, and square or portrait ones centred, only shifted
    slightly upwards.
    """
    if height <= 0 or width <= 0:
        return QRectF(0, 0, max(width, 1), max(height, 1))

    if width / height > 1.3:                 # panel in landscape
        side = min(height * 0.60, width * 0.40)
        cx, cy = width * 0.20, height * 0.32
    else:                                    # already a portrait
        side = min(width, height)
        cx, cy = width / 2, height * 0.45

    x = min(max(cx - side / 2, 0.0), width - side)
    y = min(max(cy - side / 2, 0.0), height - side)
    return QRectF(x, y, side, side)


def _cache_dir() -> Path:
    d = paths.userdata_dir() / "iconcache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _crop(px: QPixmap) -> QPixmap:
    """Take the square out of the picture and bring it to working size."""
    rect = _crop_rect(px.width(), px.height())
    square = px.copy(int(rect.x()), int(rect.y()),
                     int(rect.width()), int(rect.height()))
    if square.width() > SOURCE_PX:
        square = square.scaled(SOURCE_PX, SOURCE_PX,
                               Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
    return square


def picture(key: str) -> QPixmap | None:
    """The square picture behind an icon (a spirit, an adversary's flag)."""
    return _source_pixmap(key)


def _source_pixmap(key: str) -> QPixmap | None:
    """Pre-cropped square of the original picture, 256 px.

    Some originals run to double-digit megabytes. Without this cache every
    icon size would decode the file again - several seconds at startup. The
    thumbnail lands under userdata/iconcache and is renewed by mtime.
    """
    if key in _sources:
        return _sources[key]

    path = _image_for(key)
    if path is None:
        _sources[key] = None
        return None

    try:
        big = path.stat().st_size > SMALL_FILE
        stamp = int(path.stat().st_mtime)
    except OSError:
        big, stamp = True, 0

    if not big:
        # Small files - the portraits taken from the game - load directly.
        # A disk cache would only cost write time at startup here.
        px = QPixmap(str(path))
        px = px if px.isNull() else _crop(px)
        _sources[key] = None if px.isNull() else px
        return _sources[key]
    thumb = _cache_dir() / f"{key}-{stamp}.png"

    if thumb.is_file():
        px = QPixmap(str(thumb))
        if not px.isNull():
            _sources[key] = px
            return px

    px = QPixmap(str(path))
    if px.isNull():
        _sources[key] = None
        return None

    square = _crop(px)
    try:
        for old in _cache_dir().glob(f"{key}-*.png"):
            old.unlink()
        square.save(str(thumb), "PNG")
    except OSError:
        pass
    _sources[key] = square
    return square


def _palette(key: str, kind: str) -> tuple[QColor, QColor, QColor]:
    """Base tone, lighter gradient tone and ring colour - stable per key."""
    table = ADVERSARY_HUES if kind == "adversary" else SPIRIT_HUES
    digest = hashlib.md5(key.encode("utf-8")).digest()
    h, s, v = table[digest[0] % len(table)]
    # slight scatter inside the tone, so that two entries on the same
    # palette step do not look identical
    h = (h + (digest[1] % 13) - 6) % 360
    v = max(0.28, min(0.72, v + ((digest[2] % 9) - 4) / 100))
    bottom = QColor.fromHsvF(h / 360.0, s, v * 0.62)
    top = QColor.fromHsvF(h / 360.0, s * 0.86, min(1.0, v * 1.12))
    ring = QColor.fromHsvF(h / 360.0, s * 0.5, min(1.0, v * 1.5))
    return top, bottom, ring


_monograms: dict[str, str] = {}


def _strong_words(label: str) -> list[str]:
    words = [w for w in label.replace("-", " ").replace("'", "").split()
             if w[:1].isalpha()]
    return [w for w in words if w.lower() not in SKIP_WORDS] or words


def _candidates(label: str):
    """Monogram suggestions, from the obvious one to the last resort."""
    words = _strong_words(label)
    if not words:
        yield "?"
        return
    first = words[0]
    if len(words) == 1:
        yield first[:2].upper()
        for ch in first[2:]:
            yield (first[0] + ch).upper()
        return
    yield (first[0] + words[-1][0]).upper()      # first + last
    yield (first[0] + words[1][0]).upper()       # first + second
    for word in words[1:]:                       # first + any later
        yield (first[0] + word[0]).upper()
    if len(words[-1]) > 1:
        yield (first[0] + words[-1][1]).upper()  # first + 2nd letter at end
    for ch in first[1:]:
        yield (first[0] + ch).upper()            # inside the first word


def assign_monograms(entries: list[tuple[str, str]]) -> None:
    """Hand out unique monograms once.

    Without this, entries such as River Surges in Sunlight and Relentless
    Gaze of the Sun would share the same short form.
    """
    _monograms.clear()
    taken: set[str] = set()
    for key, label in entries:
        for candidate in _candidates(label):
            if candidate not in taken:
                taken.add(candidate)
                _monograms[key] = candidate
                break
        else:
            _monograms[key] = label[:2].upper()
    clear_cache()


def _monogram(key: str, label: str) -> str:
    hit = _monograms.get(key)
    if hit:
        return hit
    return next(_candidates(label), "?")


def round_icon(key: str, label: str, size: int = SIZE, kind: str = "spirit",
               elements: list[str] | None = None) -> QPixmap:
    """Round icon - real picture, otherwise a drawn stand-in."""
    cache_key = (key, size, kind)
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached

    ratio = 2                                   # for crisp edges
    px = QPixmap(size * ratio, size * ratio)
    px.fill(Qt.GlobalColor.transparent)

    painter = QPainter(px)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    full = QRectF(0, 0, size * ratio, size * ratio)
    circle = full.adjusted(1.5, 1.5, -1.5, -1.5)

    clip = QPainterPath()
    clip.addEllipse(circle)
    painter.setClipPath(clip)

    source = _source_pixmap(key)
    drawn = False
    if source is not None and not source.isNull():
        painter.drawPixmap(full, source,
                           QRectF(0, 0, source.width(), source.height()))
        drawn = True

    if not drawn:
        top, bottom, ring = _palette(key, kind)
        gradient = QLinearGradient(QPointF(circle.center().x(), circle.top()),
                                   QPointF(circle.center().x(),
                                           circle.bottom()))
        gradient.setColorAt(0.0, top)
        gradient.setColorAt(1.0, bottom)
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(circle)

        # highlight along the top, so the disc does not look flat
        sheen = QLinearGradient(QPointF(0, circle.top()),
                                QPointF(0, circle.center().y()))
        sheen.setColorAt(0.0, QColor(255, 255, 255, 46))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.setBrush(QBrush(sheen))
        painter.drawEllipse(circle)

        text = _monogram(key, label)
        font = QFont()
        font.setPixelSize(int(circle.height()
                              * (0.46 if len(text) < 2 else 0.40)))
        font.setBold(True)
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 96)
        painter.setFont(font)
        painter.setPen(QPen(QColor(0, 0, 0, 90)))
        painter.drawText(circle.translated(0, 1 * ratio),
                         Qt.AlignmentFlag.AlignCenter, text)
        painter.setPen(QPen(QColor("#f4f8fb")))
        painter.drawText(circle, Qt.AlignmentFlag.AlignCenter, text)

        if elements:
            _draw_elements(painter, circle, elements, ratio)

    painter.setClipping(False)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if drawn:
        painter.setPen(QPen(QColor(255, 255, 255, 40), 2))
        painter.drawEllipse(circle)
    else:
        _, _, ring = _palette(key, kind)
        painter.setPen(QPen(QColor(ring.red(), ring.green(), ring.blue(), 150),
                            1.6 * ratio))
        painter.drawEllipse(circle)
        if kind == "adversary":
            # second, inner ring as the distinguishing mark
            painter.setPen(QPen(QColor(0, 0, 0, 70), 1.2 * ratio))
            painter.drawEllipse(circle.adjusted(2.6 * ratio, 2.6 * ratio,
                                                -2.6 * ratio, -2.6 * ratio))
    painter.end()

    px.setDevicePixelRatio(ratio)
    _cache[cache_key] = px
    return px


def _draw_elements(painter: QPainter, circle: QRectF, elements: list[str],
                   ratio: int) -> None:
    """Small element dots along the lower edge - only if data is present."""
    dots = [ELEMENT_COLORS.get(e.lower()) for e in elements]
    dots = [p for p in dots if p][:4]
    if not dots:
        return
    r = circle.width() * 0.085
    gap = r * 2.4
    span = gap * (len(dots) - 1)
    y = circle.bottom() - r * 1.9
    x = circle.center().x() - span / 2
    painter.setPen(QPen(QColor(0, 0, 0, 110), 0.8 * ratio))
    for colour in dots:
        painter.setBrush(QBrush(QColor(colour)))
        painter.drawEllipse(QPointF(x, y), r, r)
        x += gap


def have_real_images() -> int:
    """Number of picture files present - for the hint in the interface."""
    base = icons_dir()
    if not base.is_dir():
        return 0
    return sum(1 for f in base.iterdir()
               if f.is_file() and f.suffix.lower() in SUFFIXES)


def clear_cache() -> None:
    _cache.clear()
    _sources.clear()
    _boards.clear()


# --------------------------------------------------------------------------- #
# Boards
# --------------------------------------------------------------------------- #
_boards: dict[str, QPixmap | None] = {}


def boards_dir() -> Path:
    return art_dir("boards")


def board_image(bid: str) -> QPixmap | None:
    """The game's own picture of a board (data/boards/<id>.png), trimmed to
    the island - or None, then the app draws its small symbol instead."""
    if bid not in _boards:
        px = None
        for suffix in SUFFIXES:
            f = boards_dir() / f"{bid}{suffix}"
            if f.is_file():
                img = QPixmap(str(f))
                if not img.isNull():
                    px = img
                break
        _boards[bid] = px
    return _boards[bid]


def have_board_images() -> int:
    base = boards_dir()
    if not base.is_dir():
        return 0
    return sum(1 for f in base.iterdir()
               if f.is_file() and f.suffix.lower() in SUFFIXES)
