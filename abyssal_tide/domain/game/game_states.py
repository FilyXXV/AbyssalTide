"""Stati del gioco (pattern State), come nel diagramma docs/uml/game-states.puml.

TITLE     schermata iniziale
PLAYING   fase esterna: si guida, si esplora, si raccoglie
INTERIOR  fase interna, alla plancia (il tempo e i parametri vitali scorrono)
PAUSED    tutto fermo
RUN_OVER  la capsula di emergenza ha riportato il collaudatore in superficie
"""
from ...core.state_machine import SimpleState, State

TITLE = 'TITLE'
PLAYING = 'PLAYING'
INTERIOR = 'INTERIOR'
PAUSED = 'PAUSED'
RUN_OVER = 'RUN_OVER'

GAME_TRANSITIONS = {
    TITLE: (PLAYING,),
    PLAYING: (PAUSED, INTERIOR, RUN_OVER),
    INTERIOR: (PLAYING, PAUSED, RUN_OVER),
    PAUSED: (PLAYING, INTERIOR),
    RUN_OVER: (PLAYING,),
}


# Gli stati "attivi" chiedono alla sessione di simulare il mondo nel modo giusto.

class PlayingState(State):
    name = PLAYING

    def update(self, session, dt):
        session.simulate(dt)


class InteriorState(State):
    name = INTERIOR

    def update(self, session, dt):
        session.simulate_interior(dt)


GAME_STATES = {
    TITLE: SimpleState(TITLE),
    PLAYING: PlayingState(),
    INTERIOR: InteriorState(),
    PAUSED: SimpleState(PAUSED),
    RUN_OVER: SimpleState(RUN_OVER),
}
