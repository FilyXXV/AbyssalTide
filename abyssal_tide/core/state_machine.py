"""Macchina a stati: il pattern State.

Ogni stato è un oggetto con tre metodi (``enter``, ``update``, ``exit``) che le sottoclassi ridefiniscono.
Le transizioni permesse sono scritte in una tabella (un dizionario) identica al diagramma degli stati UML:
se si prova a fare una transizione non prevista viene sollevato un errore.
"""


class State:
    name = ''

    def enter(self, ctx, previous):
        """Chiamato quando si entra nello stato (``previous`` è None all'inizio)."""

    def exit(self, ctx, to):
        """Chiamato quando si esce dallo stato."""

    def update(self, ctx, dt):
        """Restituisce il nome di un altro stato per cambiare stato, altrimenti None."""
        return None


class SimpleState(State):
    """Stato che ha solo un nome e nessun comportamento."""

    def __init__(self, name):
        self.name = name


class IllegalTransitionError(Exception):
    def __init__(self, from_state, to_state):
        super().__init__(f'Transizione non consentita: {from_state} -> {to_state}')
        self.from_state = from_state
        self.to_state = to_state


class StateMachine:
    def __init__(self, ctx, states, transitions, initial, on_change=None):
        """
        ctx: l'oggetto che gli stati controllano (es. il sottomarino)
        states: dizionario nome -> oggetto State
        transitions: dizionario nome -> lista degli stati raggiungibili
        on_change: funzione chiamata con (vecchio, nuovo) a ogni cambio di stato
        """
        self.ctx = ctx
        self.states = states
        self.transitions = transitions
        self.on_change = on_change
        self.current = states[initial]
        self.current.enter(ctx, None)

    @property
    def state(self):
        return self.current.name

    def is_(self, name):
        return self.current.name == name

    def can_transition(self, to):
        return to in self.transitions[self.current.name]

    def transition(self, to):
        old = self.current.name
        if old == to:
            return
        if not self.can_transition(to):
            raise IllegalTransitionError(old, to)
        self.current.exit(self.ctx, to)
        self.current = self.states[to]
        self.current.enter(self.ctx, old)
        if self.on_change:
            self.on_change(old, to)

    def update(self, dt):
        next_state = self.current.update(self.ctx, dt)
        if next_state and next_state != self.current.name:
            self.transition(next_state)
