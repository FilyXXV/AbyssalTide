from ...core.state_machine import StateMachine
from ..physics.submarine_body import NO_INPUT, SubmarineBody
from .submarine_states import DIVING, SUBMARINE_STATES, SUBMARINE_TRANSITIONS, SURFACED


class Submarine:
    """Il sottomarino: corpo fisico + macchina a stati (in superficie / in immersione).

    Cosa fa a ogni passo dipende dallo stato corrente (pattern State).
    """

    def __init__(self, config, world, start, on_state_changed=None):
        self.body = SubmarineBody(config, world, start)
        self.surface_tolerance = config.surface_tolerance
        self.input = NO_INPUT
        self.on_state_changed = on_state_changed
        initial = SURFACED if self.body.depth <= config.surface_tolerance else DIVING
        self.fsm = StateMachine(self, SUBMARINE_STATES, SUBMARINE_TRANSITIONS, initial, self.state_changed)

    @property
    def state(self):
        return self.fsm.state

    @property
    def is_diving(self):
        return self.fsm.is_(DIVING)

    def update(self, inp, dt):
        self.input = inp
        self.fsm.update(dt)

    def state_changed(self, old, new):
        if self.on_state_changed:
            self.on_state_changed(old, new)
