"""Stati del sottomarino (pattern State), come nel diagramma docs/uml/submarine-states.puml.

SURFACED  in superficie al Faro: lo scafo si ripara lentamente
DIVING    in immersione: si raccoglie, si scende
EJECTED   è stata lanciata la capsula di emergenza: la run è finita
"""
from ...core.state_machine import State

SURFACED = 'SURFACED'
DIVING = 'DIVING'
EJECTED = 'EJECTED'

SUBMARINE_TRANSITIONS = {
    SURFACED: (DIVING, EJECTED),
    DIVING: (SURFACED, EJECTED),
    EJECTED: (),
}


def is_at_surface(sub):
    return sub.body.depth <= sub.surface_tolerance


class SurfacedState(State):
    name = SURFACED

    def enter(self, sub, previous):
        if previous is not None:  # non all'avvio, solo quando si riemerge
            sub.notify_surfaced()

    def update(self, sub, dt):
        sub.body.step(sub.input, dt)
        sub.hull.repair(sub.surface_repair_per_sec * dt)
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


class EjectedState(State):
    """Stato finale: il sottomarino non risponde più ai comandi."""
    name = EJECTED


SUBMARINE_STATES = {
    SURFACED: SurfacedState(),
    DIVING: DivingState(),
    EJECTED: EjectedState(),
}
