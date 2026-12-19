"""GameSession: la "partita" vera e propria (livello Application).

Ciclo di gioco: si esplora la zona tenendo d'occhio l'ossigeno e lo scafo,
senza scendere sotto la profondità sicura.

Quando lo scafo cede o l'ossigeno finisce la partita finisce e si ricomincia da capo.

La presentazione (HUD, grafica) legge gli attributi di questa classe e
ascolta gli eventi pubblicati su self.events (Observer).
"""

from ..config.game_config import DEFAULT_CONFIG
from ..core.event_bus import EventBus
from ..core.state_machine import IllegalTransitionError, StateMachine
from ..domain.descent.zones import ZONES, real_depth_km
from ..domain.game.game_states import GAME_STATES, GAME_TRANSITIONS, PAUSED, PLAYING, RUN_OVER, TITLE
from ..domain.math.vec3 import Vec3
from ..domain.physics.submarine_body import NO_INPUT
from ..domain.submarine.submarine import Submarine
from ..domain.vitals.oxygen_tank import OxygenTank


class GameSession:

    def __init__(self, config=DEFAULT_CONFIG):
        self.config = config
        self.events = EventBus()
        self.zone = ZONES[0]
        self.run_number = 0
        self.failure = None  # causa dell'ultima partita persa
        self.input = NO_INPUT
        self.warnings = {'hull': False, 'oxygen': False}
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
        if self.fsm.is_(PLAYING):
            self.fsm.transition(PAUSED)
        elif self.fsm.is_(PAUSED):
            self.fsm.transition(PLAYING)

    def new_run(self):
        if not self.fsm.is_(RUN_OVER):
            return
        self.begin_run()
        self.fsm.transition(PLAYING)
        self.events.emit('run:started', {'run': self.run_number})
        self.publish_snapshot()

    def update(self, dt, inp):
        """Chiamato dal game loop a passo fisso: fa avanzare lo stato corrente."""
        self.input = inp
        self.fsm.update(dt)

    # ---------------------------------------------------------- comandi diretti

    def fail_run(self, reason):
        if not self.fsm.is_(PLAYING):
            return
        self.failure = reason
        self.fsm.transition(RUN_OVER)
        self.events.emit('run:failed', {'run': self.run_number, 'reason': reason, 'duration_sec': self.run_seconds})

    # ---------------------------------------------------------- simulazione (chiamata dagli stati)

    def simulate(self, dt):
        """Un passo di gioco in mare aperto (stato PLAYING)."""
        self.advance_time(dt)
        sub = self.submarine
        sub.update(self.input, dt)
        self.apply_pressure(dt)
        self.apply_oxygen_sources(dt)

        self.emit_vitals()
        self.check_failure()

    # ---------------------------------------------------------- funzioni di supporto

    def begin_run(self):
        """Prepara una nuova partita: nuovo sottomarino e ossigeno pieno."""
        self.run_number += 1
        self.run_seconds = 0.0
        c = self.config
        self.last_damage = 'hit'
        self.pressure_danger = False
        self.oxygen = OxygenTank(c.oxygen.capacity, c.oxygen.drain_per_sec, c.oxygen.low_threshold_ratio)

        def sub_state_changed(frm, to):
            self.events.emit('submarine:stateChanged', {'from': frm, 'to': to})

        self.submarine = Submarine(c.submarine, c.world, c.hull, Vec3(0, c.world.surface_y, 20),
                                   on_state_changed=sub_state_changed)
        self.oxygen.refill()
        for key in self.warnings:
            self.warnings[key] = False

    def advance_time(self, dt):
        """Fa scorrere il tempo: l'ossigeno si consuma."""
        self.run_seconds += dt
        self.oxygen.drain(dt)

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
        if excess > 0:
            self.damage_hull(excess * h.pressure_damage_per_meter * dt, 'pressure')
        danger = excess > 0
        if danger != self.pressure_danger:
            self.pressure_danger = danger
            self.events.emit('pressure:danger', {'active': danger, 'safe_depth': h.safe_depth})

    def check_failure(self):
        """Controlla se la partita è persa (scafo distrutto o ossigeno finito)."""
        if not self.fsm.is_(PLAYING):
            return
        if self.submarine.hull.is_destroyed:
            self.fail_run('pressure' if self.last_damage == 'pressure' else 'structural')
        elif self.oxygen.is_depleted:
            self.fail_run('oxygen')

    def emit_vitals(self):
        """Pubblica lo stato di scafo e ossigeno (e gli avvisi quando qualcosa scende)."""
        hull = self.submarine.hull
        o = self.oxygen
        self.events.emit('hull:changed', {'current': hull.current, 'max': hull.max, 'ratio': hull.ratio})
        self.events.emit('oxygen:changed', {'level': o.level, 'capacity': o.capacity, 'ratio': o.ratio})
        # ogni avviso parte solo una volta, quando la condizione diventa vera
        hull_low = hull.ratio <= self.config.hull.low_threshold_ratio
        if hull_low and not self.warnings['hull']:
            self.events.emit('hull:low', {'ratio': hull.ratio})
        self.warnings['hull'] = hull_low
        if o.is_low and not self.warnings['oxygen']:
            self.events.emit('oxygen:low', {'ratio': o.ratio})
        self.warnings['oxygen'] = o.is_low

    def publish_snapshot(self):
        """Manda tutti i valori all'interfaccia (all'inizio di una partita)."""
        self.emit_vitals()
        self.events.emit('zone:entered', {'zone': self.zone})
