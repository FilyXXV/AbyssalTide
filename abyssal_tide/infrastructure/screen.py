"""Area utile dello schermo, per aprire la finestra del gioco già a tutta pagina.

Restituisce (x, y, larghezza, altezza) del contenuto della finestra, in coordinate dello schermo con l'origine in
alto a sinistra, escludendo barra dei menu, Dock o barra delle applicazioni e la barra del titolo.
Sul Mac le misure sono in punti (le stesse unità che usa Panda3D 1.10).
"""

import sys

TITLE_BAR_MAC = 28
TITLE_BAR_WINDOWS = 31


def usable_area():
    try:
        if sys.platform == 'darwin':
            return _mac()
        if sys.platform == 'win32':
            return _windows()
        return _other()
    except Exception:  # pragma: no cover - dipende dal sistema
        return None


def _mac():
    from AppKit import NSScreen  # installato insieme a Ursina (pyobjc, tramite screeninfo)

    screen = NSScreen.mainScreen() or NSScreen.screens()[0]
    frame, visible = screen.frame(), screen.visibleFrame()
    top_offset = int(frame.size.height - (visible.origin.y + visible.size.height))  # barra dei menu
    x = int(visible.origin.x)
    y = top_offset + TITLE_BAR_MAC
    return x, y, int(visible.size.width), int(visible.size.height) - TITLE_BAR_MAC


def _windows():
    import ctypes
    from ctypes import wintypes

    rect = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
    border = 8
    return (rect.left + border, rect.top + TITLE_BAR_WINDOWS, rect.right - rect.left - 2 * border,
            rect.bottom - rect.top - TITLE_BAR_WINDOWS - border)


def _other():
    from screeninfo import get_monitors

    monitors = get_monitors()
    m = next((m for m in monitors if m.is_primary), monitors[0])
    w, h = int(m.width * 0.94), int(m.height * 0.88)
    return m.x + (m.width - w) // 2, m.y + (m.height - h) // 2, w, h
