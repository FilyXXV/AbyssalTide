"""HUD sovrapposto alla scena 3D: è un Observer dell'EventBus.

Non legge la logica del gioco a ogni passo: aspetta gli eventi pubblicati da GameSession
('oxygen:changed', 'oxygen:low', 'game:stateChanged', ...) e aggiorna la grafica.
Contiene la barra dell'ossigeno, la profondità, i comandi da tastiera e le tre schermate
dello Sprint 1: titolo, pausa e partita finita.
"""
from ursina import Entity, camera

from .ui_kit import (
    ACCENT, CARD, DANGER, INK, MUTED, O2, OK, Bar, button, label, left_edge, panel, rgba, screen_overlay,
)

CONTROLS = 'W/S spinta · A/D virata · Spazio/E sali · Shift/Q scendi · Esc o P pausa'


class Hud:
    def __init__(self, bus, actions):
        """``actions``: funzioni da chiamare con i pulsanti ('start', 'resume', 'new_run')."""
        self.root = Entity(parent=camera.ui, name='hud')

        # Pannello dell'ossigeno in alto a sinistra.
        x0 = left_edge() + 0.03
        panel(self.root, x0, 0.47, 0.46, 0.2)
        label(self.root, 'OSSIGENO', x0 + 0.025, 0.455, 0.85, MUTED, bold=True)
        self.o2 = Bar(self.root, x0 + 0.025, 0.415, 0.41, 0.035, O2)
        self.depth = label(self.root, '', x0 + 0.025, 0.355, 0.85, INK)
        self.sub_state = label(self.root, '', x0 + 0.025, 0.315, 0.85, OK, bold=True)

        # Avviso di ossigeno basso in alto al centro.
        self.warning = Entity(parent=self.root, enabled=False)
        panel(self.warning, -0.33, 0.47, 0.66, 0.07, rgba(0x500A14, 0.9), DANGER)
        label(self.warning, 'Ossigeno basso: risali in superficie!', 0, 0.435, 1.0, INK, origin=(0, 0), bold=True)

        self.controls = label(self.root, CONTROLS, 0, -0.46, 0.8, INK, origin=(0, 0))

        self.screens = {
            'TITLE': self.card('Abyssal Tide', [("Guida l'Ondina nell'oceano di Gliese 1214 b.", INK),
                                                ("Tieni d'occhio l'ossigeno e risali in superficie per ricaricarlo.",
                                                 MUTED)],
                               'Inizia (Invio)', actions['start']),
            'PAUSED': self.card('Pausa', [('Il gioco è fermo.', INK),
                                          ('Premi Esc o P per riprendere da dove eri.', MUTED)],
                                'Riprendi (Esc)', actions['resume']),
            'RUN_OVER': self.card('Partita finita', [("L'ossigeno è esaurito.", DANGER),
                                                     ('Risali prima che la barra arrivi a zero.', MUTED)],
                                  'Nuova partita (Invio)', actions['new_run']),
        }
        self.run_over_info = label(self.screens['RUN_OVER'], '', 0, -0.065, 0.75, MUTED, origin=(0, 0.5))

        bus.on('oxygen:changed', self.on_oxygen)
        bus.on('oxygen:low', lambda e: setattr(self.warning, 'enabled', True))
        bus.on('submarine:stateChanged', lambda e: self.show_submarine_state(e['to']))
        bus.on('game:stateChanged', lambda e: self.show_state(e['to']))
        bus.on('run:failed', self.on_run_failed)
        self.show_submarine_state('SURFACED')

    def card(self, title, lines, button_text, on_click):
        """Schermata centrale con titolo, qualche riga di testo e un pulsante."""
        s = Entity(parent=camera.ui, z=-0.3, enabled=False)
        screen_overlay(s)
        w, h = 0.8, 0.36
        panel(s, -w / 2, h / 2, w, h, CARD)
        label(s, title, 0, h / 2 - 0.05, 2.0, INK, origin=(0, 0.5), bold=True)
        y = h / 2 - 0.15
        for text, col in lines:
            label(s, text, 0, y, 0.85, col, origin=(0, 0.5))
            y -= 0.045
        button(s, button_text, 0, -h / 2 + 0.06, 0.34, 0.055, on_click)
        return s

    # ------------------------------------------------------------ eventi

    def on_oxygen(self, e):
        self.o2.set(e['ratio'], f"{round(e['ratio'] * 100)}%", low=e['low'])
        if not e['low']:
            self.warning.enabled = False

    def show_submarine_state(self, state):
        if state == 'SURFACED':
            self.sub_state.text, self.sub_state.color = 'In superficie: ossigeno in ricarica', OK
        else:
            self.sub_state.text, self.sub_state.color = 'In immersione: ossigeno in calo', ACCENT

    def show_state(self, state):
        for name, screen in self.screens.items():
            screen.enabled = name == state
        self.root.enabled = state != 'TITLE'
        self.controls.enabled = state == 'PLAYING'

    def on_run_failed(self, e):
        self.warning.enabled = False
        seconds = round(e['duration_sec'])
        self.run_over_info.text = f"Partita {e['run']} · sei rimasto in mare {seconds // 60} min {seconds % 60} s"

    # ------------------------------------------------------------ ogni fotogramma

    def update_frame(self, session):
        """La profondità cambia di continuo: si legge a ogni fotogramma invece di pubblicare un evento."""
        self.depth.text = f'Profondità: {max(0, round(session.depth_m))} m'
