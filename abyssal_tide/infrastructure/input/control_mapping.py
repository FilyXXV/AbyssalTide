"""Command Pattern (leggero): tasti → azioni astratte di gioco.

Il dominio non conosce tasti né gamepad: lavora solo con le azioni.
I nomi dei tasti sono quelli di Ursina (es. 'w', 'left shift', 'up arrow').
"""

from ...domain.physics.submarine_body import ControlInput

GAME_ACTIONS: tuple[str, ...] = (
    'thrustForward', 'thrustBackward', 'turnLeft', 'turnRight', 'ascend', 'descend',
    'interior', 'pause', 'confirm',
)

# Mappa tasto -> azione. Rimappabile senza toccare altro codice.
DEFAULT_BINDINGS: dict[str, str] = {
    'w': 'thrustForward',
    'up arrow': 'thrustForward',
    's': 'thrustBackward',
    'down arrow': 'thrustBackward',
    'a': 'turnLeft',
    'left arrow': 'turnLeft',
    'd': 'turnRight',
    'right arrow': 'turnRight',
    'space': 'ascend',
    'e': 'ascend',
    'left shift': 'descend',
    'q': 'descend',
    'i': 'interior',
    'tab': 'interior',
    'p': 'pause',
    'escape': 'pause',
    'enter': 'confirm',
}


def _axis(held, positive, negative):
    return (1 if positive in held else 0) - (1 if negative in held else 0)


def resolve_control_input(held):
    """Funzione pura: insieme di azioni premute -> comandi normalizzati."""
    return ControlInput(
        thrust=_axis(held, 'thrustForward', 'thrustBackward'),
        turn=_axis(held, 'turnLeft', 'turnRight'),
        vertical=_axis(held, 'ascend', 'descend'),
    )
