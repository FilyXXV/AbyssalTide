"""Componenti di interfaccia riutilizzabili (pannelli, testi, barre, pulsanti).

Riproducono lo stile dell'interfaccia web originale (stessi colori e disposizione)
con le entità 2D di Ursina, disegnate sopra la scena 3D (``camera.ui``).
Coordinate: y da −0,5 (basso) a +0,5 (alto); x da −aspect/2 a +aspect/2.
"""
from pathlib import Path

from ursina import Button, Entity, Quad, Text, color, window

FONT_DIR = Path(__file__).resolve().parent.parent / 'assets' / 'fonts'
FONT = 'DejaVuSans.ttf'
FONT_BOLD = 'DejaVuSans-Bold.ttf'


def register_fonts():
    """Rende disponibili a Ursina i font inclusi nel progetto (DejaVu: accenti e simboli)."""
    from ursina import application
    application.fonts_folder = FONT_DIR


def rgba(hex_color, alpha=1.0):
    return color.rgba(((hex_color >> 16) & 255) / 255, ((hex_color >> 8) & 255) / 255, (hex_color & 255) / 255,
                      alpha)


# Palette
INK = rgba(0xE8F7FF)
MUTED = rgba(0x8FB6C9)
PANEL = rgba(0x041624, 0.72)
CARD = rgba(0x041624, 0.95)
LINE = rgba(0x8FD6FF, 0.25)
ACCENT = rgba(0xFFB703)
O2 = rgba(0x5CD6FF)
DANGER = rgba(0xFF5D73)
OK = rgba(0x5CFFB0)
BAR_BG = rgba(0xFFFFFF, 0.08)


def left_edge():
    return -window.aspect_ratio / 2


def panel(parent, x, y, w, h, col=PANEL, border=LINE):
    """Rettangolo arrotondato con angolo in alto a sinistra in (x, y)."""
    p = Entity(parent=parent, model=Quad(radius=0.012 / max(0.01, min(w, h)), aspect=w / h), color=col,
               origin=(-0.5, 0.5), position=(x, y, 0), scale=(w, h))
    if border is not None:
        Entity(parent=p, model=Quad(radius=0.012 / max(0.01, min(w, h)), aspect=w / h, mode='line', thickness=1.2),
               color=border, origin=(-0.5, 0.5), z=-0.001)
    return p


def label(parent, text, x, y, size=0.9, col=INK,
          origin=(-0.5, 0.5), bold=False, wrap=None):
    t = Text(text=text or ' ', parent=parent, position=(x, y, -0.01), origin=origin, scale=size, color=col,
             font=FONT_BOLD if bold else FONT)
    if wrap:
        t.wordwrap = wrap
    if not text:
        t.text = ''
    return t


class Bar:
    """Barra di avanzamento orizzontale con etichetta centrata."""

    def __init__(self, parent, x, y, w, h, fill, show_label=True):
        self.base_color = fill
        self.bg = Entity(parent=parent, model=Quad(radius=0.5, aspect=w / h), color=BAR_BG, origin=(-0.5, 0.5),
                         position=(x, y, -0.01), scale=(w, h))
        self.fill = Entity(parent=parent, model='quad', color=fill, origin=(-0.5, 0.5), position=(x, y, -0.02),
                           scale=(w, h))
        self.width = w
        self.text = label(parent, '', x + w / 2, y - h / 2, 0.75, INK, origin=(0, 0)) if show_label else None
        if self.text:
            self.text.z = -0.03

    def set(self, ratio, text=None, low=False):
        ratio = max(0.0, min(1.0, ratio))
        self.fill.scale_x = max(0.0001, self.width * ratio)
        self.fill.color = DANGER if low else self.base_color
        if self.text is not None and text is not None:
            self.text.text = text


def button(parent, text, x, y, w, h, on_click=None, col=ACCENT, text_color=None, size=0.8):
    b = Button(parent=parent, text=text, position=(x, y, -0.02), scale=(w, h), color=col,
               highlight_color=col.tint(0.15), pressed_color=col.tint(-0.15), model=Quad(radius=0.25, aspect=w / h),
               text_size=size, origin=(0, 0))
    b.text_entity.font = FONT_BOLD
    b.text_entity.color = text_color or (rgba(0x1B1200) if col == ACCENT else INK)
    if on_click:
        b.on_click = on_click
    return b


def screen_overlay(parent):
    """Velo scuro a tutto schermo per le schermate (titolo, pausa, fine partita)."""
    return Entity(parent=parent, model='quad', color=rgba(0x020C18, 0.6), scale=(4, 2), z=0.05)
