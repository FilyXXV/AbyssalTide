"""GameSession: la "partita" vera e propria (livello Application).

Ciclo di gioco: si esplora la zona e si raccolgono risorse e crediti;
dentro il sottomarino ci si prende cura del collaudatore e dello scafo.

Restano tra una run e l'altra: i crediti.
Si perdono a fine run: vitali, ossigeno, scorte.

La presentazione (HUD, pannelli, grafica) legge gli attributi di questa classe e
ascolta gli eventi pubblicati su self.events (Observer).
"""

from ..config.game_config import DEFAULT_CONFIG
from ..core.event_bus import EventBus
from ..core.rng import math_random
from ..core.state_machine import IllegalTransitionError, StateMachine
from ..domain.collectibles.collectible_factory import CollectibleFactory
from ..domain.descent.zones import ZONES, js_round, real_depth_km
from ..domain.economy.wallet import Wallet
from ..domain.game.game_states import GAME_STATES, GAME_TRANSITIONS, INTERIOR, PAUSED, PLAYING, RUN_OVER, TITLE
from ..domain.math.vec3 import Vec3
from ..domain.physics.collision import find_overlapping
from ..domain.physics.submarine_body import NO_INPUT
from ..domain.submarine.submarine import Submarine
from ..domain.vitals.crew_vitals import CrewVitals
from ..domain.vitals.oxygen_tank import OxygenTank
from .game_events import MetaStats, RunStats, RunSummary, VitalsSnapshot

# Stati in cui la partita "sta andando" (si può mettere in pausa o fallire).
ACTIVE_STATES = (PLAYING, INTERIOR)


class GameSession:

    def __init__(self, config=DEFAULT_CONFIG, rng=math_random):
        self.config = config
        self.rng = rng
        self.events = EventBus()
        self.wallet = Wallet()
        self.zone = ZONES[0]

        # dati permanenti (restano da una run all'altra)
        self.meta_stats = MetaStats()
        self.factory = CollectibleFactory(rng)

        # dati della run corrente
        self.collectibles = []
        self.run_number = 0
        self.run_stats = RunStats()
        self.last_run_summary = None
        self.input = NO_INPUT
        self.warnings = {'hull': False, 'food': False, 'health': False, 'stress': False, 'oxygen': False}
        self.paused_from = PLAYING
        self.begin_run()

        def state_changed(frm, to):
            self.events.emit('game:stateChanged', {'from': frm, 'to': to})

        self.fsm = StateMachine(self, GAME_STATES, GAME_TRANSITIONS, TITLE, state_changed)

    # ---------------------------------------------------------- valori calcolati

    @property
    def state(self):
        return self.fsm.state

    @property
    def depth_km(self):
        return real_depth_km(self.zone, self.submarine.body.depth_ratio)

    # ---------------------------------------------------------- comandi del giocatore

    def start(self):
        if not self.fsm.is_(TITLE):
            raise IllegalTransitionError(self.fsm.state, PLAYING)
        self.fsm.transition(PLAYING)
        self.events.emit('run:started', {'run': self.run_number})
        self.publish_snapshot()

    def toggle_pause(self):
        if self.fsm.state in ACTIVE_STATES:
            self.paused_from = self.fsm.state
            self.fsm.transition(PAUSED)
        elif self.fsm.is_(PAUSED):
            self.fsm.transition(self.paused_from)

    def toggle_interior(self):
        if self.fsm.is_(PLAYING):
            self.fsm.transition(INTERIOR)
        elif self.fsm.is_(INTERIOR):
            self.fsm.transition(PLAYING)

    def new_run(self):
        if not self.fsm.is_(RUN_OVER):
            return
        self.begin_run()
        self.fsm.transition(PLAYING)
        self.events.emit('run:started', {'run': self.run_number})
        self.publish_snapshot()

    def use_station(self, sid):
        """Usa una postazione dell'interno. Esiti: 'ok' | 'full' | 'empty' | 'cooldown' | 'not-allowed'."""
        if not self.fsm.is_(INTERIOR):
            return 'not-allowed'
        if sid == 'galley':
            result = self.vitals.eat()
        elif sid == 'medbay':
            result = self.vitals.heal()
        elif sid == 'recreation':
            result = self.vitals.relax()
        elif sid == 'repair':
            hull = self.submarine.hull
            if hull.current >= hull.max:
                result = 'full'
            elif not self.vitals.use_scrap():
                result = 'empty'
            else:
                hull.repair(self.config.vitals.scrap_repair)
                result = 'ok'
        else:
            raise ValueError('Postazione sconosciuta: ' + sid)
        self.events.emit('station:used', {'station': sid, 'result': result})
        self.emit_vitals()
        return result

    def update(self, dt, inp):
        """Chiamato dal game loop a passo fisso: fa avanzare lo stato corrente."""
        self.input = inp
        self.fsm.update(dt)

    # ---------------------------------------------------------- comandi diretti

    def fail_run(self, reason):
        if self.fsm.state not in ACTIVE_STATES:
            return
        self.submarine.eject()
        self.meta_stats.runs += 1
        self.last_run_summary = self.make_summary(reason)
        self.fsm.transition(RUN_OVER)
        self.events.emit('run:failed', self.last_run_summary)
        self.events.emit('progress:changed', {})

    # ---------------------------------------------------------- simulazione (chiamata dagli stati)

    def simulate(self, dt):
        """Un passo di gioco in mare aperto (stato PLAYING)."""
        self.advance_time(dt)
        sub = self.submarine
        sub.update(self.input, dt)
        self.apply_pressure(dt)
        self.apply_oxygen_sources(dt)

        for c in self.collectibles:
            c.tick(dt)
        if sub.is_diving:
            self.collect_overlapping()

        self.emit_vitals()
        self.check_failure()

    def simulate_interior(self, dt):
        """Un passo dentro il sottomarino (stato INTERIOR)."""
        self.advance_time(dt)
        self.emit_vitals()
        self.check_failure()

    # ---------------------------------------------------------- funzioni di supporto

    def begin_run(self):
        """Prepara una nuova run: nuovo equipaggio e nuovo sottomarino."""
        self.run_number = self.meta_stats.runs + 1
        self.run_stats = RunStats()
        c = self.config
        self.vitals = CrewVitals(c.vitals)
        self.last_damage = 'hit'
        self.pressure_danger = False
        self.oxygen = OxygenTank(c.oxygen.capacity, c.oxygen.drain_per_sec, c.oxygen.low_threshold_ratio)

        def surfaced():
            self.vitals.add_stress(-10)

        def sub_state_changed(frm, to):
            self.events.emit('submarine:stateChanged', {'from': frm, 'to': to})

        self.submarine = Submarine(c.submarine, c.world, c.hull, Vec3(0, c.world.surface_y, 20),
                                   on_surfaced=surfaced, on_state_changed=sub_state_changed)
        self.oxygen.refill()
        for key in self.warnings:
            self.warnings[key] = False
        self.populate_zone()

    def populate_zone(self):
        """Riempie la zona corrente di oggetti."""
        zone = self.zone
        self.collectibles = self.factory.create_field(self.config.world, self.config.spawn, zone.loot_weights)

    def advance_time(self, dt):
        """Fa scorrere il tempo: fame, stress e ossigeno."""
        self.run_stats.duration_sec += dt
        self.meta_stats.play_time_sec += dt
        self.vitals.tick(dt)
        self.oxygen.drain(dt)
        if self.oxygen.is_depleted:
            self.vitals.suffocate(dt, self.config.oxygen.suffocation_damage_per_sec)

    def apply_oxygen_sources(self, dt):
        """Fonte d'ossigeno: la superficie, al Faro."""
        if self.submarine.state == 'SURFACED':
            self.oxygen.add(self.config.oxygen.surface_refill_per_sec * dt)

    def damage_hull(self, amount, source):
        """Danneggia lo scafo; ``source`` ('hit' o 'pressure') decide la causa se lo scafo cede."""
        if amount <= 0:
            return
        self.submarine.hull.damage(amount)
        self.last_damage = source

    def apply_pressure(self, dt):
        """Sotto la profondità sicura la pressione schiaccia lo scafo, tanto più quanto si scende."""
        h = self.config.hull
        excess = self.submarine.body.depth - h.safe_depth
        if excess > 0 and not self.submarine.is_ejected:
            self.damage_hull(excess * h.pressure_damage_per_meter * dt, 'pressure')
        danger = excess > 0
        if danger != self.pressure_danger:
            self.pressure_danger = danger
            self.events.emit('pressure:danger', {'active': danger, 'safe_depth': h.safe_depth})

    def collect_overlapping(self):
        """Raccoglie gli oggetti che toccano il sottomarino."""
        body = self.submarine.body
        for item in find_overlapping(body.position, body.radius, self.collectibles):
            if not item.collect(self.config.spawn.respawn_sec):
                continue
            amount = item.definition.amount
            if item.kind == 'ration':
                amount = self.vitals.add_rations(int(amount))
            elif item.kind == 'scrap':
                self.vitals.add_scrap(int(amount))
            elif item.kind == 'credits':
                amount = js_round(amount * self.zone.credit_scale)
                self.earn(amount)
            self.events.emit('collectible:collected', {'collectible': item, 'amount': amount})

    def check_failure(self):
        """Controlla se la run è persa (scafo distrutto o equipaggio al collasso)."""
        if self.fsm.state not in ACTIVE_STATES:
            return
        if self.submarine.hull.is_destroyed:
            self.fail_run('pressure' if self.last_damage == 'pressure' else 'structural')
            return
        collapse = self.vitals.collapse
        if collapse == 'health' and self.oxygen.is_depleted:
            self.fail_run('oxygen')
        elif collapse:
            self.fail_run(collapse)

    def make_summary(self, outcome):
        return RunSummary(
            outcome=outcome,
            run=self.run_number,
            max_depth_km=max(self.depth_km, self.zone.start_km),
            credits_earned=self.run_stats.credits_earned,
            duration_sec=self.run_stats.duration_sec,
        )

    def earn(self, amount):
        if amount <= 0:
            return
        self.wallet.earn(amount)
        self.run_stats.credits_earned += amount
        self.emit_wallet()
        self.events.emit('progress:changed', {})

    def emit_vitals(self):
        """Pubblica lo stato di scafo, ossigeno ed equipaggio (e gli avvisi quando qualcosa scende)."""
        v = self.vitals
        hull = self.submarine.hull
        o = self.oxygen
        self.events.emit('hull:changed', {'current': hull.current, 'max': hull.max, 'ratio': hull.ratio})
        self.events.emit('oxygen:changed', {'level': o.level, 'capacity': o.capacity, 'ratio': o.ratio})
        self.events.emit('vitals:changed', VitalsSnapshot(v.food, v.health, v.stress, v.rations,
                                                          v.ration_capacity, v.scrap))
        # ogni avviso parte solo una volta, quando la condizione diventa vera
        hull_low = hull.ratio <= self.config.hull.low_threshold_ratio
        if hull_low and not self.warnings['hull']:
            self.events.emit('hull:low', {'ratio': hull.ratio})
        self.warnings['hull'] = hull_low
        if o.is_low and not self.warnings['oxygen']:
            self.events.emit('oxygen:low', {'ratio': o.ratio})
        self.warnings['oxygen'] = o.is_low
        checks = {'food': v.food <= 20, 'health': v.health <= 30, 'stress': v.stress >= 75}
        for kind, triggered in checks.items():
            if triggered and not self.warnings[kind]:
                self.events.emit('vitals:warning', {'kind': kind})
            self.warnings[kind] = triggered

    def emit_wallet(self):
        self.events.emit('wallet:changed', {'credits': self.wallet.credits})

    def publish_snapshot(self):
        """Manda tutti i valori all'interfaccia (all'inizio di una run)."""
        self.emit_vitals()
        self.emit_wallet()
        self.events.emit('zone:entered', {'zone': self.zone})
