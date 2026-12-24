"""Vettore 3D e piccole funzioni matematiche.

Il dominio non usa i vettori di Ursina: così la logica del gioco si può testare con pytest
senza aprire nessuna finestra (regola di dipendenza della Clean Architecture).
"""
import math
from dataclasses import dataclass


@dataclass
class Vec3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def copy(self):
        return Vec3(self.x, self.y, self.z)

    def set(self, other):
        self.x, self.y, self.z = other.x, other.y, other.z


def distance_sq(a, b):
    """Distanza al quadrato: per confrontare distanze non serve la radice quadrata."""
    return (a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2


def clamp(value, lo, hi):
    return min(hi, max(lo, value))


def clamp01(value):
    return clamp(value, 0.0, 1.0)


def wrap_angle(angle):
    """Riporta un angolo nell'intervallo (-π, π]."""
    a = math.fmod(angle, 2 * math.pi)
    if a <= -math.pi:
        a += 2 * math.pi
    if a > math.pi:
        a -= 2 * math.pi
    return a
