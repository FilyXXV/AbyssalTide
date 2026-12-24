"""Numeri casuali con seme.

Il gioco non usa direttamente ``random``: riceve un oggetto con il metodo ``next()`` che restituisce
un numero tra 0 e 1. Nei test si passa un generatore con seme fisso, così il mondo generato
è sempre lo stesso e i test sono ripetibili.

L'algoritmo è Mulberry32, lo stesso della versione JavaScript del gioco:
con lo stesso seme le due versioni generano gli stessi numeri.
"""
import random

MASK_32 = 0xFFFFFFFF  # per tenere i numeri a 32 bit, come gli interi di JavaScript


class SeededRandom:
    def __init__(self, seed):
        self.state = seed & MASK_32

    def next(self):
        self.state = (self.state + 0x6D2B79F5) & MASK_32
        t = self.state
        t = ((t ^ (t >> 15)) * (t | 1)) & MASK_32
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & MASK_32)) & MASK_32
        return ((t ^ (t >> 14)) & MASK_32) / 4294967296


def create_seeded_random(seed):
    return SeededRandom(seed)


class PythonRandom:
    """Generatore senza seme (usa il modulo random di Python)."""

    def next(self):
        return random.random()


math_random = PythonRandom()


def random_range(rng, lo, hi):
    """Numero casuale tra ``lo`` e ``hi``."""
    return lo + (hi - lo) * rng.next()
