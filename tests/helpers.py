"""Strumenti condivisi dai test."""
from collections.abc import Callable
from dataclasses import replace

from abyssal_tide.config.game_config import DEFAULT_CONFIG, GameConfig


def test_config(**overrides: object) -> GameConfig:
    """Configurazione per i test d'integrazione (con eventuali valori cambiati)."""
    return replace(DEFAULT_CONFIG, **overrides)


test_config.__test__ = False  # non è un test per pytest


def run_for(step: Callable[[float], None], seconds: float, dt: float = 1 / 60) -> None:
    """Esegue ``seconds`` di simulazione a 60 Hz."""
    steps = round(seconds / dt)
    for _ in range(steps):
        step(dt)
