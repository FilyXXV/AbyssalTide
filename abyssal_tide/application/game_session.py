"""GameSession: la "partita" vera e propria (livello Application) — pattern Facade.

È l'unico punto d'accesso alle regole del gioco: la grafica e la tastiera parlano solo con lei.
Dietro ci sono il sottomarino (movimento) e il serbatoio dell'ossigeno.

Sprint 1:
- US-01 il sottomarino si muove nell'oceano 3D;
- US-02 l'ossigeno cala in immersione, si ricarica in superficie, sotto il 25% c'è un avviso
  e a zero la partita finisce;
- US-16 il gioco si può mettere in pausa.

La presentazione (HUD, grafica) legge gli attributi di questa classe e ascolta
gli eventi pubblicati su self.events (Observer).
"""
from ..config.game_config import DEFAULT_CONFIG
from ..core.event_bus import EventBus
from ..core.state_machine import IllegalTransitionError, StateMachine
from ..domain.game.game_states import GAME_STATES, GAME_TRANSITIONS, PAUSED, PLAYING, RUN_OVER, TITLE
from ..domain.math.vec3 import Vec3
from ..domain.physics.submarine_body import NO_INPUT
from ..domain.submarine.submarine import Submarine
from ..domain.vitals.oxygen_tank import OxygenTank


class GameSession:

    def __init__(self, config=DEFAULT_CONFIG):
        self.config = config
        self.events = EventBus()
        self.input = NO_INPUT
        self.run_number = 0
        self.begin_run()

        def state_changed(frm, to):
            self.events.emit('game:stateChanged', {'from': frm, 'to': to})

        self.fsm = StateMachine(self, GAME_STATES, GAME_TRANSITIONS, TITLE, state_changed)

    # ---------------------------------------------------------- valori calcolati

    @property
    def state(self):
        return self.fsm.state

    @property
    def depth_m(self):
        """Profondità del sottomarino in metri."""
        return self.submarine.body.depth

    # ---------------------------------------------------------- comandi del giocatore

    def start(self):
        """Dalla schermata iniziale alla partita."""
        if not self.fsm.is_(TITLE):
            raise IllegalTransitionError(self.fsm.state, PLAYING)
        self.fsm.transition(PLAYING)
        self.events.emit('run:started', {'run': self.run_number})
        self.emit_oxygen()

    def toggle_pause(self):
        """Esc / P: mette in pausa o riprende. Negli altri stati non fa niente."""
        if self.fsm.is_(PLAYING):
            self.fsm.transition(PAUSED)
        elif self.fsm.is_(PAUSED):
            self.fsm.transition(PLAYING)

    def new_run(self):
        """Dopo la fine partita: si ricomincia da capo."""
        if not self.fsm.is_(RUN_OVER):
            return
        self.begin_run()
        self.fsm.transition(PLAYING)
        self.events.emit('run:started', {'run': self.run_number})
        self.emit_oxygen()

    def update(self, dt, inp):
        """Chiamato dal game loop a passo fisso: fa avanzare lo stato corrente."""
        self.input = inp
        if dt > 0:
            self.fsm.update(dt)

    # ---------------------------------------------------------- simulazione (chiamata dallo stato PLAYING)

    def simulate(self, dt):
        """Un passo di gioco: muove il sottomarino e aggiorna l'ossigeno."""
        self.run_seconds += dt
        self.submarine.update(self.input, dt)
        o = self.config.oxygen
        if self.submarine.is_diving:
            self.oxygen.drain(dt)
        else:
            self.oxygen.add(o.surface_refill_per_sec * dt)
        self.emit_oxygen()
        if self.oxygen.is_depleted:
            self.fail_run()

    # ---------------------------------------------------------- funzioni di supporto

    def begin_run(self):
        """Prepara una nuova partita: sottomarino in superficie e ossigeno pieno."""
        c = self.config
        self.run_number += 1
        self.run_seconds = 0.0
        self.oxygen = OxygenTank(c.oxygen.capacity, c.oxygen.drain_per_sec, c.oxygen.low_threshold_ratio)
        self.low_warned = False

        def sub_state_changed(frm, to):
            self.events.emit('submarine:stateChanged', {'from': frm, 'to': to})

        self.submarine = Submarine(c.submarine, c.world, Vec3(0, c.world.surface_y, 20),
                                   on_state_changed=sub_state_changed)

    def fail_run(self):
        self.fsm.transition(RUN_OVER)
        self.events.emit('run:failed', {'run': self.run_number, 'reason': 'oxygen',
                                        'duration_sec': self.run_seconds})

    def emit_oxygen(self):
        """Pubblica il livello dell'ossigeno e, una volta sola, l'avviso quando diventa basso."""
        o = self.oxygen
        self.events.emit('oxygen:changed', {'level': o.level, 'capacity': o.capacity, 'ratio': o.ratio,
                                           'low': o.is_low})
        if o.is_low and not self.low_warned:
            self.events.emit('oxygen:low', {'ratio': o.ratio})
        self.low_warned = o.is_low
