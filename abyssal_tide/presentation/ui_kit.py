"""Componenti di interfaccia riutilizzabili (pannelli, testi, barre, pulsanti, notifiche).

Riproducono lo stile dell'interfaccia web originale (stessi colori e disposizione)
con le entità 2D di Ursina, disegnate sopra la scena 3D (``camera.ui``).
Coordinate: y da −0,5 (basso) a +0,5 (alto); x da −aspect/2 a +aspect/2.
"""
from pathlib import Path

from ursina import Button, Entity, Quad, Text, color, destroy, invoke, window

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


# Palette (variabili CSS dell'originale)
INK = rgba(0xE8F7FF)
MUTED = rgba(0x8FB6C9)
PANEL = rgba(0x041624, 0.72)
CARD = rgba(0x041624, 0.95)
LINE = rgba(0x8FD6FF, 0.25)
ACCENT = rgba(0xFFB703)
COIN = rgba(0xFFD166)
O2 = rgba(0x5CD6FF)
HULL = rgba(0xFFB703)
DANGER = rgba(0xFF5D73)
OK = rgba(0x5CFFB0)
HEALTH = rgba(0xFF8FA3)
STRESS = rgba(0xC77DFF)
DISABLED = rgba(0x3A4A55)
BAR_BG = rgba(0xFFFFFF, 0.08)

TOAST_COLORS = {
    'credits': 0x7FE7FF, 'ration': 0x5CFFB0, 'scrap': 0xFFA94D,
    'mission': 0xFF5D73, 'ok': 0x5CFFB0, 'warn': 0xFFB703, 'danger': 0xFF5D73,
}


def left_edge():
    return -window.aspect_ratio / 2


def right_edge():
    return window.aspect_ratio / 2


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


def set_enabled(b, enabled, col=ACCENT):
    b.disabled = not enabled
    b.color = col if enabled else DISABLED
    b.text_entity.color = (rgba(0x1B1200) if col == ACCENT else INK) if enabled else rgba(0x8FA3AD)


class Toasts:
    """Notifiche temporanee in basso a destra (le più recenti in alto)."""

    def __init__(self, parent):
        self.parent = parent
        self.items = []

    def push(self, message, kind):
        w, h = 0.62, 0.042
        box = panel(self.parent, right_edge() - w - 0.02, 0, w, h,
                    rgba(0x500A14, 0.8) if kind == 'danger' else PANEL, border=None)
        Entity(parent=box, model='quad', color=rgba(TOAST_COLORS.get(kind, 0x8FB6C9)), origin=(-0.5, 0.5),
               scale=(0.012, 1), z=-0.01)
        t = Text(text=message, parent=self.parent, font=FONT, scale=0.72, origin=(-0.5, 0),
                 color=rgba(0xFFD1D8) if kind == 'mission' else INK)
        t.wordwrap = 70
        box.text_entity = t
        self.items.insert(0, box)
        while len(self.items) > 5:
            self.remove(self.items[-1])
        self.layout()
        invoke(self.remove, box, delay=3.8)

    def remove(self, box):
        if box in self.items:
            self.items.remove(box)
            destroy(box.text_entity)
            destroy(box)
            self.layout()

    def layout(self):
        y = -0.12
        for box in self.items:
            box.y = y
            box.text_entity.position = (box.x + 0.025, y - 0.021, -0.02)
            y -= 0.05


def screen_overlay(parent):
    """Velo scuro a tutto schermo per le schermate (titolo, pausa, fine run)."""
    return Entity(parent=parent, model='quad', color=rgba(0x020C18, 0.6), scale=(4, 2), z=0.05)
