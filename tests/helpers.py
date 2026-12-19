"""Strumenti condivisi dai test."""


def run_for(step, seconds, dt=1 / 60):
    """Esegue ``seconds`` di simulazione a 60 Hz."""
    for _ in range(round(seconds / dt)):
        step(dt)
