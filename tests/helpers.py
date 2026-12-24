"""Strumenti condivisi dai test."""
from collections.abc import Callable
from dataclasses import replace

from abyssal_tide.config.game_config import DEFAULT_CONFIG, GameConfig, SpawnConfig


class SequenceRandom:
    """RNG fittizio che restituisce in ciclo i valori indicati (test deterministici)."""

    def __init__(self, *values: float) -> None:
        self._values = values
        self._i = 0

    def next(self) -> float:
        v = self._values[self._i % len(self._values)]
        self._i += 1
        return v


def sequence_random(*values):
    return SequenceRandom(*values)


def test_config(**overrides: object) -> GameConfig:
    """Configurazione per i test d'integrazione: nessuna risorsa generata casualmente."""
    base = replace(DEFAULT_CONFIG, spawn=SpawnConfig(collectible_count=0, margin=6, respawn_sec=10))
    return replace(base, **overrides)


test_config.__test__ = False  # non è un test per pytest


def run_for(step: Callable[[float], None], seconds: float, dt: float = 1 / 60) -> None:
    """Esegue ``seconds`` di simulazione a 60 Hz."""
    steps = round(seconds / dt)
    for _ in range(steps):
        step(dt)
