"""HUD sovrapposto alla scena 3D — Observer dell'EventBus.

I valori discreti arrivano via eventi; quelli continui (la profondità) via
``update_frame``, aggiornando i testi solo quando cambiano.
"""
import math

from ursina import Entity, camera

from ..domain.descent.zones import format_depth
from .ui_kit import (
    ACCENT, DANGER, HULL, INK, MUTED, O2, OK, Bar, Toasts, button, label, left_edge, panel,
    rgba, right_edge, screen_overlay,
)


OUTCOMES = {
    'structural': 'Collasso strutturale: lo scafo ha ceduto.',
    'pressure': 'Collasso strutturale: la pressione ha schiacciato lo scafo.',
    'oxygen': "Ossigeno esaurito: risali prima che la barra arrivi a zero.",
}

class Hud:
    def __init__(self, bus, actions):
        self.root = Entity(parent=camera.ui, name='hud')
        self.actions = actions
        self.last_frame = ''
        self.state = 'TITLE'
        x0 = left_edge() + 0.02
        top = 0.48

        # --- Sottomarino ---------------------------------------------------------
        p = panel(self.root, x0, top, 0.42, 0.33)
        self.sub_panel = p
        lx = x0 + 0.02
        label(self.root, 'SOTTOMARINO', lx, top - 0.015, 0.8, MUTED, bold=True)
        label(self.root, 'Ossigeno', lx, top - 0.045, 0.75, MUTED)
        self.o2 = Bar(self.root, lx, top - 0.07, 0.38, 0.025, O2)
        label(self.root, 'Scafo', lx, top - 0.105, 0.75, MUTED)
        self.hull = Bar(self.root, lx, top - 0.13, 0.38, 0.025, HULL)
        label(self.root, 'Profondità', lx, top - 0.17, 0.75, MUTED)
        self.depth = label(self.root, '0 m', x0 + 0.40, top - 0.17, 0.85, INK, origin=(0.5, 0.5), bold=True)
        self.sub_state = label(self.root, 'IN SUPERFICIE · Faro di collaudo', lx, top - 0.215, 0.8, OK, bold=True)

        # --- In alto al centro -------------------------------------------------------
        panel(self.root, -0.27, top, 0.54, 0.05)
        self.zone = label(self.root, 'Acque Superficiali', 0, top - 0.015, 0.9, INK, origin=(0, 0.5),
                          bold=True)

        # --- In alto a destra --------------------------------------------------------
        xr = right_edge() - 0.44
        panel(self.root, xr, top, 0.42, 0.05)
        label(self.root, 'Run', xr + 0.02, top - 0.02, 0.8, MUTED)
        self.run = label(self.root, '#1', xr + 0.40, top - 0.02, 0.85, INK, origin=(0.5, 0.5))

        # --- Notifiche e suggerimenti -----------------------------------------------
        self.toasts = Toasts(self.root)
        self.controls = label(self.root, 'W/S spinta · A/D virata · Spazio/E sali · Shift/Q scendi'
                                         ' · P pausa', 0, -0.485, 0.68, MUTED,
                              origin=(0, 0))

        # --- Schermate --------------------------------------------------------------
        self.screens = {}
        self.build_title()
        self.build_pause()
        self.build_run_over()

        self.subscribe(bus)

    # ------------------------------------------------------------- schermate

    def card(self, name, w, h):
        screen = Entity(parent=camera.ui, name=name, z=-0.2)
        screen_overlay(screen)
        x, y = -w / 2, h / 2
        panel(screen, x, y, w, h, rgba(0x041624, 0.95))
        self.screens[name] = screen
        return screen, x, y

    def build_title(self):
        s, x, y = self.card('TITLE', 1.2, 0.86)
        cx = 0
        label(s, 'Gliese 1214 b · un anno dura 1,6 giorni terrestri', cx, y - 0.04, 0.85, ACCENT, origin=(0, 0.5))
        label(s, 'Abyssal Tide', cx, y - 0.08, 3.0, INK, origin=(0, 0.5), bold=True)
        label(s, "Sei un collaudatore solitario ai comandi dell'Ondina, un sottomarino sperimentale. Apriti la strada "
                 'attraverso sei zone sempre più profonde fino al piccolo nucleo di ferro del pianeta ed estrai il '
                 "Ferro-Gliese, che trasformerà l'Ondina in una navicella per tornare sulla Terra.",
              x + 0.05, y - 0.19, 0.82, INK, wrap=105)
        rules = [
            'Fuori: esplora le Acque Superficiali sotto il Faro.',
            'Ossigeno: si consuma in immersione e si ricarica solo in superficie, al Faro.',
            'Scafo: sotto la profondità sicura (70 m) la pressione lo danneggia; al Faro si ripara piano piano.',
            "Se lo scafo cede o l'ossigeno finisce la partita finisce e si ricomincia da capo.",
        ]
        yy = y - 0.33
        for r in rules:
            label(s, '•  ' + r, x + 0.06, yy, 0.76, INK, wrap=110)
            yy -= 0.052 if len(r) < 100 else 0.072
        button(s, 'Inizia il collaudo', 0, y - 0.77, 0.36, 0.06, self.actions['start'])

    def build_pause(self):
        s, x, y = self.card('PAUSED', 0.62, 0.3)
        label(s, 'Pausa', 0, y - 0.04, 2.0, INK, origin=(0, 0.5), bold=True)
        button(s, 'Riprendi (P)', -0.14, y - 0.22, 0.24, 0.055, self.actions['resume'])
        button(s, 'Esci dal gioco', 0.14, y - 0.22, 0.24, 0.055, self.actions['quit'], col=rgba(0x3A4A55))

    def build_run_over(self):
        s, x, y = self.card('RUN_OVER', 0.86, 0.36)
        label(s, 'Partita finita', 0, y - 0.04, 2.0, INK, origin=(0, 0.5), bold=True)
        self.run_over_cause = label(s, '', 0, y - 0.14, 0.85, DANGER, origin=(0, 0.5), bold=True)
        self.run_over_info = label(s, '', 0, y - 0.19, 0.8, MUTED, origin=(0, 0.5))
        button(s, 'Nuova partita (Invio)', 0, y - 0.29, 0.36, 0.055, self.actions['new_run'])

    def show_state(self, state):
        self.state = state
        for name, screen in self.screens.items():
            screen.enabled = name == state
        self.root.enabled = state not in ('TITLE',)
        self.controls.enabled = state == 'PLAYING'

    # ---------------------------------------------------------------- eventi

    def subscribe(self, bus):
        bus.on('hull:changed', lambda e: self.hull.set(
            e['ratio'], f"{math.ceil(e['current'])}/{round(e['max'])}", e['ratio'] <= 0.3))
        bus.on('oxygen:changed', lambda e: self.o2.set(
            e['ratio'], f"{round(e['level'])}/{round(e['capacity'])}", e['ratio'] <= 0.25))
        bus.on('oxygen:low', lambda _: self.toast('⚠ Ossigeno basso! Risali in superficie al Faro', 'danger'))
        bus.on('zone:entered', self.on_zone)
        bus.on('pressure:danger', self.on_pressure)
        bus.on('hull:low', lambda _: self.toast('⚠ Scafo critico: risali al Faro per ripararlo', 'warn'))
        bus.on('submarine:stateChanged', self.on_sub_state)
        bus.on('game:stateChanged', lambda e: self.show_state(e['to']))
        bus.on('run:failed', self.on_run_failed)
        bus.on('run:started', self.on_run_started)

    def on_zone(self, e):
        z = e['zone']
        self.zone.text = z.name
        self.toast(z.name, 'mission')

    def on_pressure(self, e):
        self.depth.color = DANGER if e['active'] else INK
        if e['active']:
            self.toast(f"⚠ Oltre la profondità sicura ({e['safe_depth']:g} m): la pressione danneggia lo scafo, risali!",
                       'danger')

    def on_sub_state(self, e):
        to = e['to']
        self.sub_state.text = {'SURFACED': 'IN SUPERFICIE · Faro di collaudo', 'DIVING': 'IN IMMERSIONE'}[to]
        self.sub_state.color = {'SURFACED': OK, 'DIVING': O2}[to]

    def on_run_started(self, e):
        self.toast(f"Run #{e['run']}: immersione iniziata", 'mission')

    def on_run_failed(self, e):
        seconds = round(e['duration_sec'])
        self.run_over_cause.text = OUTCOMES[e['reason']]
        self.run_over_info.text = f"Partita {e['run']} · sei rimasto in mare {seconds // 60} min {seconds % 60} s"

    # ---------------------------------------------------------------- frame

    def update_frame(self, s):
        key = '|'.join(str(v) for v in (format_depth(s.depth_km), s.run_number))
        if key == self.last_frame:
            return
        self.last_frame = key
        self.depth.text = format_depth(s.depth_km)
        self.run.text = f'#{s.run_number}'

    def toast(self, message, kind):
        self.toasts.push(message, kind)
