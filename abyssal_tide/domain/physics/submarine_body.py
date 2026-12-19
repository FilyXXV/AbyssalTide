"""Fisica del sottomarino.

A ogni passo:
    velocità += accelerazione · dt
    velocità *= e^(-attrito · dt)        (rallenta da solo quando non si spinge)
    la velocità viene limitata al massimo
    posizione += velocità · dt, poi si applicano i limiti: superficie, fondale e bordi del mondo

Con heading = 0 la prua punta verso -Z.
"""
import math
from dataclasses import dataclass

from ..math.vec3 import Vec3, clamp, clamp01, wrap_angle


@dataclass(frozen=True)
class ControlInput:
    """Comandi del giocatore, ognuno tra -1 e 1 (non dipendono dalla tastiera)."""
    thrust: float = 0.0    # +1 avanti, -1 indietro
    turn: float = 0.0      # +1 virata a sinistra, -1 a destra
    vertical: float = 0.0  # +1 sale, -1 scende


NO_INPUT = ControlInput()


def to_unit(value):
    """Limita un comando a [-1, 1] (e trasforma valori non validi in 0)."""
    if not math.isfinite(value):
        return 0.0
    return clamp(value, -1.0, 1.0)


class SubmarineBody:
    def __init__(self, config, world, start):
        self.config = config
        self.world = world
        self.position = start.copy()
        self.velocity = Vec3()
        self.heading = 0.0  # angolo di rotta in radianti
        self.radius = config.radius
        self.apply_limits()

    @property
    def depth(self):
        """Profondità in metri (0 in superficie, positiva verso il basso)."""
        return self.world.surface_y - self.position.y

    @property
    def max_depth(self):
        return self.world.surface_y - self.world.seabed_y

    @property
    def depth_ratio(self):
        return clamp01(self.depth / self.max_depth)

    @property
    def speed(self):
        v = self.velocity
        return math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2)

    def teleport(self, p):
        """Sposta il sottomarino (usato dai test) e lo ferma."""
        self.position.set(p)
        self.velocity.set(Vec3())
        self.apply_limits()

    def forward(self):
        return Vec3(-math.sin(self.heading), 0.0, -math.cos(self.heading))

    def step(self, inp, dt, vertical_scale=1.0):
        """Avanza la simulazione di ``dt`` secondi con i comandi ``inp``."""
        if dt <= 0:
            return
        c = self.config
        v = self.velocity
        thrust, turn, vertical = to_unit(inp.thrust), to_unit(inp.turn), to_unit(inp.vertical)

        self.heading = wrap_angle(self.heading + turn * c.turn_rate * dt)

        # spinta in avanti nella direzione della prua, spinta verticale con la zavorra
        f = self.forward()
        v.x += f.x * thrust * c.forward_acceleration * dt
        v.z += f.z * thrust * c.forward_acceleration * dt
        v.y += vertical * c.vertical_acceleration * vertical_scale * dt

        # attrito dell'acqua
        damping = math.exp(-c.linear_drag * dt)
        v.x *= damping
        v.y *= damping
        v.z *= damping

        # velocità massime
        horizontal = math.hypot(v.x, v.z)
        if horizontal > c.max_horizontal_speed:
            k = c.max_horizontal_speed / horizontal
            v.x *= k
            v.z *= k
        max_vertical = c.max_vertical_speed * vertical_scale
        v.y = clamp(v.y, -max_vertical, max_vertical)

        self.position.x += v.x * dt
        self.position.y += v.y * dt
        self.position.z += v.z * dt
        self.apply_limits()

    def apply_limits(self):
        """Tiene il sottomarino dentro il mondo e ferma la velocità che lo spinge fuori."""
        p, v, r = self.position, self.velocity, self.radius

        if p.y > self.world.surface_y:  # non si vola fuori dall'acqua
            p.y = self.world.surface_y
            v.y = min(v.y, 0.0)
        floor = self.world.seabed_y + r
        if p.y < floor:                  # non si attraversa il fondale
            p.y = floor
            v.y = max(v.y, 0.0)

        limit = self.world.half_extent - r
        if p.x > limit:
            p.x, v.x = limit, min(v.x, 0.0)
        elif p.x < -limit:
            p.x, v.x = -limit, max(v.x, 0.0)
        if p.z > limit:
            p.z, v.z = limit, min(v.z, 0.0)
        elif p.z < -limit:
            p.z, v.z = -limit, max(v.z, 0.0)
