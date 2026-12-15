"""Stati del gioco (pattern State), come nel diagramma degli stati dello Sprint 1.

TITLE     schermata iniziale
PLAYING   si gioca: il sottomarino si muove e l'ossigeno cambia
PAUSED    tutto fermo
RUN_OVER  l'ossigeno è finito: partita finita
"""
from ...core.state_machine import SimpleState, State

TITLE = 'TITLE'
PLAYING = 'PLAYING'
PAUSED = 'PAUSED'
RUN_OVER = 'RUN_OVER'

GAME_TRANSITIONS = {
    TITLE: (PLAYING,),
    PLAYING: (PAUSED, RUN_OVER),
    PAUSED: (PLAYING,),
    RUN_OVER: (PLAYING,),
}


class PlayingState(State):
    """L'unico stato "attivo": chiede alla sessione di far avanzare il mondo."""
    name = PLAYING

    def update(self, session, dt):
        session.simulate(dt)


GAME_STATES = {
    TITLE: SimpleState(TITLE),
    PLAYING: PlayingState(),
    PAUSED: SimpleState(PAUSED),
    RUN_OVER: SimpleState(RUN_OVER),
}
