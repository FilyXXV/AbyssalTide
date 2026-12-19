"""Stati del gioco (pattern State), come nel diagramma docs/uml/game-states.puml.

TITLE     schermata iniziale
PLAYING   fase esterna: si guida, si esplora, si raccoglie
PAUSED    tutto fermo
RUN_OVER  lo scafo ha ceduto o l'ossigeno è finito: partita finita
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


# Lo stato "attivo" chiede alla sessione di simulare il mondo.

class PlayingState(State):
    name = PLAYING

    def update(self, session, dt):
        session.simulate(dt)


GAME_STATES = {
    TITLE: SimpleState(TITLE),
    PLAYING: PlayingState(),
    PAUSED: SimpleState(PAUSED),
    RUN_OVER: SimpleState(RUN_OVER),
}
