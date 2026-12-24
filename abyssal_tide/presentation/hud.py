"""HUD sovrapposto alla scena 3D — Observer dell'EventBus.

I valori discreti arrivano via eventi; quelli continui (la profondità) via
``update_frame``, aggiornando i testi solo quando cambiano.
"""
import math

from ursina import Entity, camera

from ..domain.descent.zones import format_depth
from ..domain.interior.stations import STATION_MAP
from .ui_kit import (
    ACCENT, COIN, DANGER, HEALTH, HULL, INK, MUTED, O2, OK, STRESS, Bar, Toasts, button, label, left_edge, panel,
    rgba, right_edge, screen_overlay,
)


OUTCOMES = {
    'structural': 'Collasso strutturale: lo scafo ha ceduto.',
    'pressure': 'Collasso strutturale: la pressione ha schiacciato lo scafo.',
    'health': 'Collasso vitale: la salute del collaudatore è crollata.',
    'mental': "Collasso vitale: lo stress da isolamento è diventato insostenibile.",
    'oxygen': "Collasso vitale: l'ossigeno è finito.",
}

STATION_RESULTS = {
    'ok': '',
    'cooldown': 'non è ancora disponibile (in ricarica)',
    'empty': 'non hai le risorse necessarie',
    'full': 'non serve adesso',
}

UNITS = {'ration': ' razione', 'scrap': ' rottame', 'credits': ' crediti'}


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

        # --- Collaudatore --------------------------------------------------------
        top2 = top - 0.35
        panel(self.root, x0, top2, 0.42, 0.29)
        label(self.root, 'COLLAUDATORE', lx, top2 - 0.015, 0.8, MUTED, bold=True)
        label(self.root, 'Cibo', lx, top2 - 0.045, 0.75, MUTED)
        self.food = Bar(self.root, lx, top2 - 0.07, 0.38, 0.025, OK)
        label(self.root, 'Salute', lx, top2 - 0.105, 0.75, MUTED)
        self.health = Bar(self.root, lx, top2 - 0.13, 0.38, 0.025, HEALTH)
        label(self.root, 'Stress da isolamento', lx, top2 - 0.165, 0.75, MUTED)
        self.stress = Bar(self.root, lx, top2 - 0.19, 0.38, 0.025, STRESS)
        label(self.root, 'Scorte', lx, top2 - 0.225, 0.75, MUTED)
        self.supplies = label(self.root, '', lx, top2 - 0.252, 0.78, INK)

        # --- In alto al centro -------------------------------------------------------
        panel(self.root, -0.27, top, 0.54, 0.05)
        self.zone = label(self.root, 'Acque Superficiali', 0, top - 0.015, 0.9, INK, origin=(0, 0.5),
                          bold=True)

        # --- In alto a destra --------------------------------------------------------
        xr = right_edge() - 0.44
        panel(self.root, xr, top, 0.42, 0.1)
        label(self.root, 'Crediti', xr + 0.02, top - 0.02, 0.8, MUTED)
        self.credits = label(self.root, '0', xr + 0.40, top - 0.012, 1.3, COIN, origin=(0.5, 0.5), bold=True)
        label(self.root, 'Run', xr + 0.02, top - 0.065, 0.8, MUTED)
        self.run = label(self.root, '#1', xr + 0.40, top - 0.065, 0.85, INK, origin=(0.5, 0.5))

        # --- Notifiche, pulsanti, suggerimenti -------------------------------------
        self.toasts = Toasts(self.root)
        bx = right_edge() - 0.2
        self.btn_interior = button(self.root, 'Entra nel sottomarino (I)', bx, -0.44, 0.36, 0.05, actions['interior'])
        self.controls = label(self.root, 'W/S spinta · A/D virata · Spazio/E sali · Shift/Q scendi'
                                         ' · I interno · P pausa', 0, -0.485, 0.68, MUTED,
                              origin=(0, 0))

        # --- Schermate --------------------------------------------------------------
        self.screens = {}
        self.build_title()
        self.build_pause()
        self.runover_body = self.build_summary_screen(
            'RUN_OVER', 'Capsula di emergenza lanciata', 'Le correnti ti riportano in superficie',
            'Hai perso la profondità raggiunta, ma conservi i crediti guadagnati. Riprova!',
            'Nuova immersione (Invio)')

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
            'Fuori: esplora e raccogli cristalli di credito, razioni e rottami.',
            'Ossigeno: si consuma in immersione e si ricarica solo in superficie, al Faro.',
            'Scafo: sotto la profondità sicura (70 m) la pressione lo danneggia; al Faro si ripara piano piano.',
            'Dentro (tasto I, la plancia): mangia, curati, combatti lo stress e ripara lo scafo.',
            'Se lo scafo o il collaudatore crollano, la capsula ti riporta in superficie: perdi la discesa, tieni '
            'i crediti.',
        ]
        yy = y - 0.33
        for r in rules:
            label(s, '•  ' + r, x + 0.06, yy, 0.76, INK, wrap=110)
            yy -= 0.052 if len(r) < 100 else 0.072
        button(s, 'Inizia il collaudo', 0, y - 0.77, 0.36, 0.06, self.actions['start'])

    def build_pause(self):
        s, x, y = self.card('PAUSED', 0.62, 0.3)
        label(s, 'Pausa', 0, y - 0.04, 2.0, INK, origin=(0, 0.5), bold=True)
        label(s, 'I crediti restano finché il gioco è aperto.', 0, y - 0.12, 0.8, MUTED, origin=(0, 0.5))
        button(s, 'Riprendi (P)', -0.14, y - 0.22, 0.24, 0.055, self.actions['resume'])
        button(s, 'Esci dal gioco', 0.14, y - 0.22, 0.24, 0.055, self.actions['quit'], col=rgba(0x3A4A55))

    def build_summary_screen(self, name, kicker, title, note, action):
        s, x, y = self.card(name, 0.86, 0.62)
        label(s, kicker, 0, y - 0.04, 0.85, ACCENT, origin=(0, 0.5))
        label(s, title, 0, y - 0.08, 1.7, INK, origin=(0, 0.5), bold=True)
        body = Entity(parent=s, z=-0.01)
        label(s, note, x + 0.05, y - 0.46, 0.75, MUTED, wrap=90)
        button(s, action, 0, y - 0.56, 0.36, 0.055, self.actions['new_run'])
        s.body_origin = (x + 0.05, y - 0.16)
        return body

    def show_state(self, state):
        self.state = state
        for name, screen in self.screens.items():
            screen.enabled = name == state
        self.root.enabled = state not in ('TITLE',)
        self.controls.enabled = state == 'PLAYING'
        self.btn_interior.text = 'Torna al timone (I)' if state == 'INTERIOR' else 'Entra nel sottomarino (I)'
        self.btn_interior.enabled = state in ('PLAYING', 'INTERIOR')

    # ---------------------------------------------------------------- eventi

    def subscribe(self, bus):
        bus.on('hull:changed', lambda e: self.hull.set(
            e['ratio'], f"{math.ceil(e['current'])}/{round(e['max'])}", e['ratio'] <= 0.3))
        bus.on('oxygen:changed', lambda e: self.o2.set(
            e['ratio'], f"{round(e['level'])}/{round(e['capacity'])}", e['ratio'] <= 0.25))
        bus.on('oxygen:low', lambda _: self.toast('⚠ Ossigeno basso! Risali in superficie al Faro', 'danger'))
        bus.on('vitals:changed', self.on_vitals)
        bus.on('wallet:changed', lambda e: setattr(self.credits, 'text', str(math.floor(e['credits']))))
        bus.on('zone:entered', self.on_zone)
        bus.on('pressure:danger', self.on_pressure)
        bus.on('hull:low', lambda _: self.toast('⚠ Scafo critico: ripara al Banco Riparazioni (rottami)', 'warn'))
        bus.on('vitals:warning', lambda e: self.toast({
            'food': '⚠ Fame: mangia una razione in Cambusa',
            'health': '⚠ Salute bassa: vai in Infermeria',
            'stress': '⚠ Stress da isolamento alto: usa la Postazione Svago'}[e['kind']], 'warn'))
        bus.on('collectible:collected', self.on_collected)
        bus.on('station:used', self.on_station)
        bus.on('submarine:stateChanged', self.on_sub_state)
        bus.on('game:stateChanged', lambda e: self.show_state(e['to']))
        bus.on('run:failed', lambda s: self.show_summary(self.runover_body, s))
        bus.on('run:started', self.on_run_started)

    def on_vitals(self, v):
        self.food.set(v.food / 100, f'{round(v.food)}%', v.food <= 20)
        self.health.set(v.health / 100, f'{round(v.health)}%', v.health <= 30)
        self.stress.set(v.stress / 100, f'{round(v.stress)}%', v.stress >= 75)
        self.supplies.text = f'Razioni {v.rations}/{v.ration_capacity} · Rottami {v.scrap}'

    def on_zone(self, e):
        z = e['zone']
        self.zone.text = z.name
        self.toast(z.name, 'mission')

    def on_collected(self, e):
        c, amount = e['collectible'], e['amount']
        msg = (f'+{amount}{UNITS[c.kind]} · {c.definition.display_name}' if amount > 0
               else f'{c.definition.display_name}: dispensa piena')
        self.toast(msg, c.kind)

    def on_station(self, e):
        if e['result'] != 'ok':
            self.toast(f"{STATION_MAP[e['station']].name}: {STATION_RESULTS[e['result']]}", 'warn')

    def on_pressure(self, e):
        self.depth.color = DANGER if e['active'] else INK
        if e['active']:
            self.toast(f"⚠ Oltre la profondità sicura ({e['safe_depth']:g} m): la pressione danneggia lo scafo, risali!",
                       'danger')

    def on_sub_state(self, e):
        to = e['to']
        self.sub_state.text = {'SURFACED': 'IN SUPERFICIE · Faro di collaudo', 'DIVING': 'IN IMMERSIONE'}.get(
            to, 'CAPSULA LANCIATA')
        self.sub_state.color = {'SURFACED': OK, 'DIVING': O2}.get(to, DANGER)

    def on_run_started(self, e):
        self.toast(f"Run #{e['run']}: immersione iniziata", 'mission')

    # ---------------------------------------------------------------- frame

    def update_frame(self, s):
        key = '|'.join(str(v) for v in (format_depth(s.depth_km), s.run_number))
        if key == self.last_frame:
            return
        self.last_frame = key
        self.depth.text = format_depth(s.depth_km)
        self.run.text = f'#{s.run_number}'

    def show_summary(self, body, s):
        for c in list(body.children):
            c.enabled = False
        screen = body.parent
        x, y = screen.body_origin
        minutes = math.floor(s.duration_sec / 60)
        seconds = f'{math.floor(s.duration_sec % 60):02d}'
        label(body, OUTCOMES[s.outcome], x, y, 0.85, DANGER, wrap=90, bold=True)
        rows = [('Run', f'#{s.run}'), ('Profondità massima', format_depth(s.max_depth_km)),
                ('Crediti guadagnati (conservati)', str(round(s.credits_earned))),
                ('Durata', f'{minutes}:{seconds}')]
        yy = y - 0.07
        for k, v in rows:
            label(body, k, x, yy, 0.8, MUTED)
            label(body, v, x + 0.76, yy, 0.8, INK, origin=(0.5, 0.5), bold=True)
            yy -= 0.037

    def toast(self, message, kind):
        self.toasts.push(message, kind)
