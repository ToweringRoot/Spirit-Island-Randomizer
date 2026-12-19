"""Qt stylesheet. One place for every colour and spacing.

Parchment, like the game's own cards: a warm ground, clay for everything
that leads, green for "may be drawn", red for "never".
"""

BG = "#efe6d2"        # window ground
PANEL = "#f3ead7"     # cards, groups
PANEL2 = "#f7f1e3"    # input fields, light surfaces
PANEL3 = "#e6d9bd"    # hover, highlighted row
LINE = "#c9b996"      # lines, borders
FG = "#2e2a22"        # text
DIM = "#6f6550"       # secondary text
ACC = "#6b8f4e"       # allowed, focus
ACC2 = "#8a5a2b"      # required, headings, main button
WARN = "#b14a35"      # blocked
OFF = "#a89b7e"       # greyed out
ON_ACC = "#f7f1e3"    # text on ACC/ACC2

QSS = f"""
QWidget {{
    background: {BG};
    color: {FG};
    font-size: 10.5pt;
}}

/* ------------------------------------------------------------- Groups */
QGroupBox {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 8px;
    margin-top: 15px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 2px 7px;
    color: {ACC2};
    font-size: 8.5pt;
    letter-spacing: 1.2px;
    font-weight: 700;
}}

/* --------------------------------------------------------------- Text
   QWidget would otherwise paint labels in the window colour too - inside
   a lighter group that reads as dark bars behind the text.              */
QLabel {{ background: transparent; }}
QGroupBox > QLabel, QGroupBox QLabel {{ background: transparent; }}
QLabel#hint   {{ color: {DIM}; font-size: 9.5pt; }}
QLabel#msg    {{ color: {ACC2}; font-size: 9.5pt; }}
QLabel#mini   {{ color: {DIM}; font-size: 8.5pt; }}
QLabel#warn   {{
    background: #f2e2d4;
    border: 1px solid {WARN};
    border-radius: 6px;
    color: {WARN};
    padding: 6px 9px;
    font-size: 9pt;
}}
QLabel#colhdr {{ color: {DIM}; font-size: 8pt; letter-spacing: .6px; }}
QLabel#grphdr {{ color: {ACC2}; font-size: 8.5pt; letter-spacing: 1px;
                 font-weight: 600; padding-top: 4px; }}
QLabel#slot   {{ font-size: 11pt; }}
QLabel#tile   {{ font-size: 8pt; }}
QLabel#tilesub{{ color: {OFF}; font-size: 7pt; }}
QLabel#board  {{ color: {ACC2}; font-size: 11pt; font-weight: 600; }}
QLabel#tilename {{ font-size: 11.5pt; font-weight: 600; }}
QLabel#tilemeta {{ color: {DIM}; font-size: 9pt; }}
QLabel#foldsum  {{ color: {DIM}; font-size: 10pt; }}
QLabel#bignum   {{ color: {WARN}; font-size: 26pt; font-weight: 700; }}
QLabel#warnline {{ color: {WARN}; font-size: 9.5pt; }}
QLabel#diff   {{
    color: {WARN};
    border: 1px solid {WARN};
    border-radius: 6px;
    padding: 4px 13px;
    font-weight: 700;
    font-size: 12pt;
}}
QLabel#title  {{ font-size: 15pt; font-weight: 700; }}

/* ------------------------------------------------------------ Buttons */
QPushButton {{
    background: {PANEL2};
    color: {FG};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 6px 12px;
}}
QPushButton:hover   {{ border-color: {ACC}; color: {ACC}; }}
QPushButton:pressed {{ background: {LINE}; }}
QPushButton:disabled{{ color: {OFF}; border-color: {LINE}; background: {PANEL}; }}
QPushButton:checked {{ background: {ACC2}; color: {ON_ACC}; border-color: {ACC2}; font-weight: 700; }}
QPushButton#primary {{
    background: {ACC2};
    color: {ON_ACC};
    border: 1px solid {ACC2};
    font-weight: 700;
    font-size: 12.5pt;
    padding: 11px 30px;
}}
QPushButton#primary:hover {{ background: #9c6832; color: {ON_ACC}; }}
QPushButton#launch {{
    background: {ACC2};
    color: {ON_ACC};
    border: 1px solid {ACC2};
    font-weight: 700;
    font-size: 12pt;
    padding: 11px 18px;
}}
QPushButton#launch:hover {{ background: #9c6832; color: {ON_ACC}; }}
QPushButton#launch:disabled {{
    background: {PANEL2};
    color: {OFF};
    border-color: {LINE};
}}
QPushButton#secondary {{
    background: {PANEL3};
    color: {FG};
    border: 1px solid {LINE};
    font-weight: 600;
    font-size: 10.5pt;
    padding: 7px 14px;
}}
QPushButton#secondary:hover {{ border-color: {ACC2}; color: {ACC2}; }}

QPushButton#flat {{
    background: transparent;
    border: 0;
    color: {DIM};
    padding: 4px 8px;
}}
QPushButton#flat:hover {{ color: {ACC}; }}
QPushButton#flat:disabled {{ color: {OFF}; background: transparent; border: 0; }}

/* ------------------------------------------------------------- Inputs */
QComboBox, QSpinBox, QLineEdit {{
    background: {PANEL2};
    color: {FG};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: {ACC};
    selection-color: {ON_ACC};
}}
QComboBox:focus, QSpinBox:focus, QLineEdit:focus {{ border-color: {ACC}; }}
QComboBox::drop-down {{ border: 0; width: 18px; }}
QComboBox QAbstractItemView {{
    background: {PANEL2};
    color: {FG};
    border: 1px solid {LINE};
    selection-background-color: {LINE};
    outline: none;
}}
QSpinBox::up-button, QSpinBox::down-button {{
    background: {PANEL3};
    border: 0;
    width: 15px;
}}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {LINE}; }}

/* -------------------------------------------------------- Check boxes */
QCheckBox {{ spacing: 7px; background: transparent; }}
QCheckBox::indicator {{
    width: 14px; height: 14px;
    border: 1px solid {LINE};
    border-radius: 3px;
    background: {PANEL2};
}}
QCheckBox::indicator:hover   {{ border-color: {ACC}; }}
QCheckBox::indicator:checked {{ background: {ACC}; border-color: {ACC}; }}
QCheckBox::indicator:disabled{{ background: {PANEL}; border-color: {LINE}; }}
QCheckBox#req::indicator:checked  {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f6df9a, stop:1 #c8952e); border-color: #a87a1f; }}
QCheckBox#blk::indicator:checked  {{ background: {WARN}; border-color: {WARN}; }}
QCheckBox::indicator:disabled {{ background: {PANEL}; border-color: {LINE}; }}
QCheckBox:disabled {{ color: {OFF}; }}

QWidget#hdrbar {{ background: transparent; }}

/* mark all / unmark all, sitting in a heading */
QCheckBox#markall {{ spacing: 5px; color: {DIM}; font-size: 8.5pt; }}
QCheckBox#markall::indicator {{
    width: 11px; height: 11px;
    border: 1px solid {DIM};
    border-radius: 2px;
    background: transparent;
}}
QCheckBox#markall::indicator:hover {{ border-color: {ACC}; }}
QCheckBox#markall::indicator:checked {{
    background: {ACC}; border-color: {ACC};
}}
QCheckBox#markall::indicator:indeterminate {{
    background: {DIM}; border-color: {DIM};
}}
/* the box over "blocked" is red, like the boxes below it */
QCheckBox#markallblk {{ spacing: 5px; color: {DIM}; font-size: 8.5pt; }}
QCheckBox#markallblk::indicator {{
    width: 11px; height: 11px;
    border: 1px solid {DIM};
    border-radius: 2px;
    background: transparent;
}}
QCheckBox#markallblk::indicator:hover {{ border-color: {WARN}; }}
QCheckBox#markallblk::indicator:checked {{ background: {WARN}; border-color: {WARN}; }}
QCheckBox#markallblk::indicator:indeterminate {{ background: #d9a091; border-color: {WARN}; }}

/* -------------------------------------------------------------- Lists */
QTreeWidget {{
    background: {PANEL2};
    border: 1px solid {LINE};
    border-radius: 6px;
    outline: none;
}}
QTreeWidget::item {{ padding: 2px 4px; }}
QTreeWidget::item:selected {{ background: {LINE}; color: {FG}; }}

/* ---------------------------------------------------------- Text area */
QPlainTextEdit {{
    background: {PANEL2};
    color: {DIM};
    border: 1px solid {LINE};
    border-radius: 6px;
    font-family: Consolas, 'DejaVu Sans Mono', monospace;
    font-size: 8.5pt;
}}

/* --------------------------------------------------------- Scroll bars
   add-page and sub-page must be made transparent explicitly, or Qt
   paints its light default surface there.                               */
QScrollBar:vertical {{
    background: transparent;
    width: 11px;
    margin: 2px 2px 2px 0;
    border: 0;
}}
QScrollBar::handle:vertical {{
    background: {LINE};
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {ACC2}; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 11px;
    margin: 0 2px 2px 2px;
    border: 0;
}}
QScrollBar::handle:horizontal {{
    background: {LINE};
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{ background: {ACC2}; }}
QScrollBar::add-line, QScrollBar::sub-line {{
    width: 0; height: 0; border: 0; background: transparent;
}}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QAbstractScrollArea::corner {{ background: transparent; border: 0; }}
QScrollArea {{ border: 0; background: transparent; }}

/* ----------------------------------------------------------- Surfaces */
QFrame#sep {{ background: {LINE}; max-height: 1px; border: 0; }}
QFrame#result {{
    background: {PANEL2};
    border: 2px solid {LINE};
    border-radius: 8px;
}}
QFrame#bottombar {{
    background: {PANEL};
    border-top: 1px solid {LINE};
}}
/* The band on top, the framed sections, the result band below. */
QFrame#band {{
    background: #e7dcc2;
    border-bottom: 2px solid {LINE};
}}
QFrame#sect {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 8px;
}}
QFrame#footbar {{
    background: {PANEL2};
    border-top: 2px solid {LINE};
}}
QFrame#vsep  {{ background: {LINE}; border: 0; }}
/* result band: cards for spirits, adversary, scenario, difficulty */
QFrame#card  {{
    background: #fbf7ee;
    border: 1px solid #ddd0b2;
    border-radius: 10px;
}}
QFrame#cardx {{
    background: transparent;
    border: 1.5px dashed #c9b996;
    border-radius: 10px;
}}
QFrame#cardpale {{
    background: rgba(251, 247, 238, 0.55);
    border: 1px dashed #d6c9ab;
    border-radius: 10px;
}}
QFrame#card QLabel, QFrame#cardx QLabel, QFrame#cardpale QLabel {{ background: transparent; border: 0; }}
QLabel#cardname  {{ font-weight: 700; }}
QLabel#advtag  {{ color: {ACC2}; font-size: 7.5pt; font-weight: 800; letter-spacing: 1px; }}
QLabel#advname {{ font-size: 10pt; font-weight: 700; }}
QLabel#advlvl  {{ color: {ACC2}; font-size: 17pt; font-weight: 700; }}
QFrame#advhalf QLabel, QFrame#advnone QLabel {{ background: transparent; border: 0; }}
QLabel#bandrange {{ color: {ACC2}; font-size: 10.5pt; font-weight: 700; padding-top: 2px; }}
QToolButton#bandtool {{
    background: {PANEL2};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 0;
    font-size: 12pt;
}}
QToolButton#bandtool:hover {{ border-color: {ACC}; }}
QToolButton#bandtool::menu-indicator {{ image: none; width: 0; }}
/* the configuration picker and its panel */
QPushButton#picker {{
    background: {PANEL2}; border: 1px solid {LINE}; border-radius: 6px;
    text-align: left; padding: 0 26px 0 10px; font-weight: 600; color: {FG};
}}
QPushButton#picker:hover {{ border-color: {ACC}; color: {FG}; }}
QFrame#cfgpopup {{ background: {PANEL2}; border: 1px solid {LINE}; border-radius: 9px; }}
QFrame#cfgpopup QLabel {{ background: transparent; }}
QLabel#menusec {{ color: {OFF}; font-size: 7.5pt; font-weight: 700; letter-spacing: 1px; padding: 4px 8px 2px 8px; }}
QListWidget#cfglist {{ background: transparent; border: 0; outline: none; }}
QListWidget#cfglist::item {{ background: transparent; }}
QFrame#newbox {{ background: {PANEL}; border: 0; border-top: 1px solid #ddd0b2; border-radius: 6px; }}
QFrame#newbox QLabel#menusec {{ padding: 0 2px; }}
QPushButton#savesmall {{ background: {ACC2}; color: {ON_ACC}; border: 1px solid {ACC2}; font-weight: 700; padding: 0 14px; }}
QPushButton#savesmall:hover {{ background: #9c6832; color: {ON_ACC}; }}
QPushButton#updsmall {{ padding: 0 10px; font-size: 9pt; color: #5c3a17; }}
QLabel#cardtitle {{ font-size: 11pt; font-weight: 700; }}
QLabel#hugenum   {{ color: {WARN}; font-size: 40pt; font-weight: 600; }}
QPushButton#launch[big="true"] {{ font-size: 15pt; padding: 6px 16px; }}
QPushButton#secondary[big="true"] {{ font-size: 12pt; padding: 4px 12px; }}
/* pressed: the content sinks by two pixels */
QPushButton#launch[big="true"]:pressed {{ padding: 8px 16px 4px 16px; background: #7a4f25; }}
QPushButton#secondary[big="true"]:pressed {{ padding: 6px 12px 2px 12px; background: {LINE}; }}
/* the spirit pool: two columns on a panel each */
QWidget#poolcol {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 6px;
}}
QFrame#seg   {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 6px;
}}
QFrame#seg QPushButton, QFrame#seg QLabel {{ background: transparent; }}
QFrame#footbar QLabel {{ background: transparent; }}
QPushButton#icon {{
    background: transparent;
    border: 0;
    padding: 0;
}}
QPushButton#icon:hover {{ background: {PANEL3}; border-radius: 4px; }}
QPushButton#icon:disabled {{ background: transparent; }}
QWidget#row:hover {{ background: {PANEL3}; border-radius: 5px; }}
QWidget#rowsel {{ background: {PANEL3}; border-radius: 5px; }}
QToolTip {{
    background: {PANEL3};
    color: {FG};
    border: 1px solid {LINE};
    padding: 5px;
}}
QStatusBar {{ color: {DIM}; font-size: 8.5pt; }}
QStatusBar::item {{ border: 0; }}
"""
