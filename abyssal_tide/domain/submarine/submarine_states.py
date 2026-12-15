"""Stati del sottomarino (pattern State).

SURFACED  in superficie: l'ossigeno si ricarica
DIVING    in immersione: l'ossigeno cala
"""
from ...core.state_machine import State

SURFACED = 'SURFACED'
DIVING = 'DIVING'

SUBMARINE_TRANSITIONS = {
    SURFACED: (DIVING,),
    DIVING: (SURFACED,),
}


def is_at_surface(sub):
    return sub.body.depth <= sub.surface_tolerance


class SurfacedState(State):
    name = SURFACED

    def update(self, sub, dt):
        sub.body.step(sub.input, dt)
        if not is_at_surface(sub):
            return DIVING
        return None


class DivingState(State):
    name = DIVING

    def update(self, sub, dt):
        sub.body.step(sub.input, dt)
        if is_at_surface(sub):
            return SURFACED
        return None


SUBMARINE_STATES = {
    SURFACED: SurfacedState(),
    DIVING: DivingState(),
}
