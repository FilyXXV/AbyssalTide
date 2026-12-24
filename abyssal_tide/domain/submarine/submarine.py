from ...core.state_machine import StateMachine
from ..physics.submarine_body import NO_INPUT, SubmarineBody
from .hull import Hull
from .submarine_states import DIVING, EJECTED, SUBMARINE_STATES, SUBMARINE_TRANSITIONS, SURFACED


class Submarine:
    """Il sottomarino: corpo fisico + scafo + macchina a stati.

    Cosa fa a ogni passo dipende dallo stato corrente (pattern State).
    """

    def __init__(self, config, world, hull, start, on_surfaced=None, on_state_changed=None):
        self.body = SubmarineBody(config, world, start)
        self.hull = Hull(hull.max_hull)
        self.surface_tolerance = config.surface_tolerance
        self.surface_repair_per_sec = hull.surface_repair_per_sec
        self.input = NO_INPUT
        self.on_surfaced = on_surfaced
        self.on_state_changed = on_state_changed

        if self.body.depth <= config.surface_tolerance:
            initial = SURFACED
        else:
            initial = DIVING
        self.fsm = StateMachine(self, SUBMARINE_STATES, SUBMARINE_TRANSITIONS, initial, self.state_changed)

    @property
    def state(self):
        return self.fsm.state

    @property
    def is_diving(self):
        """Si raccoglie e si spara solo in immersione."""
        return self.fsm.is_(DIVING)

    @property
    def is_ejected(self):
        return self.fsm.is_(EJECTED)

    def update(self, inp, dt):
        self.input = inp
        self.fsm.update(dt)

    def eject(self):
        """Lancia la capsula di emergenza (fine della run)."""
        if not self.fsm.is_(EJECTED):
            self.fsm.transition(EJECTED)

    def notify_surfaced(self):
        if self.on_surfaced:
            self.on_surfaced()

    def state_changed(self, old, new):
        if self.on_state_changed:
            self.on_state_changed(old, new)
