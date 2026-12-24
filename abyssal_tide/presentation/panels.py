"""Plancia e terminali interni (fase gestionale).

Legge lo stato della sessione (query) e invoca i suoi comandi (command):
nessuna regola di gioco qui dentro, solo presentazione.
"""
import math

from ursina import Entity, camera, destroy, invoke

from ..domain.interior.stations import INTERIOR_STATIONS, STATION_MAP
from .ui_kit import (
    ACCENT, CARD, INK, MUTED, OK, STRESS, Bar, button, label, panel, rgba, screen_overlay, set_enabled,
)


class Panels:
    def __init__(self, session, bus):
        self.session = session
        self.open_station = None
        self.root = None
        refresh = lambda *_: invoke(self.render, delay=0.01) if self.open_station else None  # noqa: E731
        bus.on('wallet:changed', refresh)
        bus.on('station:used', refresh)
        bus.on('game:stateChanged', lambda e: self.show_menu() if e['to'] == 'INTERIOR' else self.hide())
        self.tick()

    def tick(self):
        # I valori vitali cambiano di continuo: aggiorna il pannello due volte al secondo.
        if self.open_station:
            self.render()
        invoke(self.tick, delay=0.5)

    @property
    def is_open(self):
        return self.open_station is not None

    def open(self, sid):
        self.open_station = sid
        self.render()

    def close(self):
        """Chiude il terminale e torna alla plancia."""
        self.open_station = None
        self.show_menu()

    def hide(self):
        self.open_station = None
        if self.root is not None:
            destroy(self.root)
            self.root = None

    def show_menu(self):
        """Plancia dell'Ondina: un pulsante per ogni terminale."""
        self.hide()
        self.root = Entity(parent=camera.ui, z=-0.3)
        screen_overlay(self.root)
        w, h = 0.86, 0.6
        x, y = -w / 2, h / 2
        panel(self.root, x, y, w, h, CARD)
        label(self.root, f"Plancia dell'Ondina · Crediti disponibili: {math.floor(self.session.wallet.credits)}",
              x + 0.04, y - 0.03, 0.8, ACCENT)
        label(self.root, 'Scegli un terminale', x + 0.04, y - 0.07, 1.7, INK, bold=True)
        columns = {'management': ('Gestione', 0)}
        for kind, (title, cx) in columns.items():
            label(self.root, title, cx, y - 0.16, 0.85, MUTED, origin=(0, 0.5))
            stations = [s for s in INTERIOR_STATIONS if s.kind == kind]
            for i, s in enumerate(stations):
                button(self.root, s.name, cx, y - 0.22 - i * 0.065, 0.36, 0.055, lambda sid=s.id: self.open(sid))
        button(self.root, 'Torna al timone (I)', 0, y - h + 0.05, 0.3, 0.05, self.session.toggle_interior,
               col=rgba(0x3A4A55))

    def render(self):
        sid = self.open_station
        if sid is None:
            return
        if self.root is not None:
            destroy(self.root)
        self.root = Entity(parent=camera.ui, z=-0.3)
        screen_overlay(self.root)
        w, h = 0.86, 0.6
        x, y = -w / 2, h / 2
        panel(self.root, x, y, w, h, CARD)
        station = STATION_MAP[sid]
        label(self.root, f"Terminale dell'Ondina · Crediti disponibili: {math.floor(self.session.wallet.credits)}",
              x + 0.04, y - 0.03, 0.8, ACCENT)
        label(self.root, station.name, x + 0.04, y - 0.07, 1.7, INK, bold=True)
        self.management(sid, x + 0.04, y - 0.16)
        button(self.root, 'Indietro (Esc)', 0, y - h + 0.05, 0.24, 0.05, self.close, col=rgba(0x3A4A55))

    def meter(self, name, value, x, y, invert=False):
        label(self.root, name, x, y, 0.8, MUTED)
        bar = Bar(self.root, x + 0.14, y - 0.005, 0.5, 0.02, STRESS if invert else OK, show_label=False)
        bar.set(value / 100)
        label(self.root, f'{round(value)}%', x + 0.68, y, 0.85, INK, bold=True)

    def action(self, text, sid, enabled, y):
        b = button(self.root, text, 0, y, 0.7, 0.055, lambda: self.session.use_station(sid), size=0.75)
        set_enabled(b, enabled)

    def management(self, sid, x, y):
        v = self.session.vitals
        cfg = self.session.config.vitals
        hull = self.session.submarine.hull

        def cd(sec):
            return f' (disponibile tra {math.ceil(sec)} s)' if sec > 0 else ''

        if sid == 'galley':
            label(self.root, "Cucina le razioni di alghe raccolte nell'oceano.", x, y, 0.85, INK)
            self.meter('Cibo', v.food, x, y - 0.06)
            label(self.root, f'Razioni a bordo: {v.rations}/{v.ration_capacity}', x, y - 0.11, 0.85, INK)
            self.action(f'Mangia una razione (+{cfg.ration_food:g} cibo, −{cfg.ration_stress_relief:g} stress)',
                         'galley', v.rations > 0 and v.food < cfg.max_food, y - 0.22)
        elif sid == 'medbay':
            label(self.root, 'Lettino medico automatizzato.', x, y, 0.85, INK)
            self.meter('Salute', v.health, x, y - 0.06)
            self.action(f'Curati (+{cfg.medbay_heal:g} salute){cd(v.medbay_cooldown)}', 'medbay',
                         v.medbay_cooldown <= 0 and v.health < cfg.max_health, y - 0.22)
        elif sid == 'recreation':
            label(self.root, 'Messaggi registrati dalla Terra, musica e simulazioni: contro lo stress da isolamento.',
                  x, y, 0.85, INK, wrap=88)
            self.meter('Stress', v.stress, x, y - 0.08, invert=True)
            label(self.root, f'Felicità: {round(v.morale)}%', x, y - 0.13, 0.85, INK)
            self.action(f'Pausa di svago (−{cfg.recreation_relief:g} stress){cd(v.recreation_cooldown)}', 'recreation',
                         v.recreation_cooldown <= 0 and v.stress > 0, y - 0.22)
        elif sid == 'repair':
            label(self.root, 'Ripara lo scafo usando i rottami recuperati in mare.', x, y, 0.85, INK)
            self.meter('Scafo', hull.current / hull.max * 100, x, y - 0.06)
            label(self.root, f'Rottami a bordo: {v.scrap}', x, y - 0.11, 0.85, INK)
            self.action(f'Ripara (+{cfg.scrap_repair:g} scafo, 1 rottame)', 'repair',
                         v.scrap > 0 and hull.current < hull.max, y - 0.22)
