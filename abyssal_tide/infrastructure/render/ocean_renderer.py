"""Adapter di presentazione 3D (livello Infrastructure): l'oceano dello Sprint 1.

Legge lo stato della GameSession e lo traduce in una scena 3D: cielo, superficie del mare,
fondale, neve marina e il sottomarino con il suo faro anteriore. I modelli 3D arrivano
dalle Factory (``models.py`` e ``meshes.py``).
"""
import math
import random

from panda3d.core import Fog, PerspectiveLens, Spotlight

from ...domain.math.vec3 import clamp
from .meshes import create_marine_snow, create_seabed, create_water_surface
from .models import create_submarine
from .shading import enable_lighting, set_fog
from .sky_view import SkyView
from .three3d import hex_rgb, lerp_rgb, to_world

SHALLOW_WATER = hex_rgb(0x1F7FA6)  # colore dell'acqua vicino alla superficie
DEEP_WATER = hex_rgb(0x0A2F4A)  # colore dell'acqua vicino al fondale
SEABED = hex_rgb(0x3A6B6A)
AMBIENT_TINT = hex_rgb(0x9ADFFF)


class CameraRig:
    """Posizione e punto di mira della camera, in coordinate del dominio."""

    def __init__(self):
        self.position = [0.0, 10.0, 30.0]
        self.target = [0.0, 0.0, 0.0]


class OceanRenderer:
    def __init__(self, parent, world):
        self.world = world
        self.root = parent.attachNewNode('oceano')
        enable_lighting(self.root)
        self.fog = Fog('nebbia')
        self.fog.setMode(Fog.MExponentialSquared)
        self.root.setFog(self.fog)
        self.background = SHALLOW_WATER
        self.camera = CameraRig()
        self.sky = SkyView(self.root)

        # Sottomarino con il faro anteriore (spotlight agganciato allo scafo).
        self.sub = create_submarine()
        self.sub.root.attach_to(self.root)
        spot = Spotlight('faro-anteriore')
        lens = PerspectiveLens()
        lens.setFov(52)
        spot.setLens(lens)
        spot.setColor((1.6, 1.75, 1.8, 1))
        spot.setAttenuation((1, 0.015, 0.0008))
        self.spot_np = self.sub.root.np.attachNewNode(spot)
        self.spot_np.setPos(*to_world((0, 0.2, -2.6)))
        self.spot_np.lookAt(*to_world((0, -0.5, -20)))
        self.root.setLight(self.spot_np)

        self.seabed = create_seabed(world)
        self.seabed.np.setColor(*SEABED, 1)
        self.water = create_water_surface(world)
        self.seabed.attach_to(self.root)
        self.water.attach_to(self.root)
        rand = random.Random(42)
        self.snow = create_marine_snow(world, 2500, rand.random)
        self.snow.attach_to(self.root)
        self.time = 0.0
        self.camera_ready = False

    def render(self, session, frame_dt):
        """Disegna un fotogramma. Fuori dallo stato PLAYING la scena è ferma (pausa, menu, fine partita)."""
        dt = frame_dt if session.state == 'PLAYING' else 0.0
        self.time += dt
        body = session.submarine.body

        sub = self.sub
        sub.root.set_transform((body.position.x, body.position.y, body.position.z),
                               (clamp(body.velocity.y * 0.06, -0.4, 0.4), body.heading, 0), 'YXZ')
        for i, p in enumerate(sub.propellers):
            sub.spin[i] += dt * (2 + body.speed * 1.5)
            p.rot(0, 0, sub.spin[i])
        sub.beacon.np.setColorScale(*((3, 3, 3, 1) if math.sin(self.time * 5) > 0.6 else (0.5, 0.5, 0.5, 1)))

        self.update_camera(session, frame_dt)
        self.update_atmosphere(session)

    def update_atmosphere(self, session):
        """Sopra l'acqua si vede il cielo; sott'acqua una nebbia più scura man mano che si scende."""
        underwater = self.camera.position[1] < self.world.surface_y + 0.6
        self.sky.update(tuple(self.camera.position), not underwater, 0.7, AMBIENT_TINT)
        if underwater:
            depth_ratio = session.submarine.body.depth_ratio
            fog = lerp_rgb(SHALLOW_WATER, DEEP_WATER, depth_ratio ** 0.7)
            density = 0.01 + depth_ratio * 0.012
            self.background = fog
        else:
            fog = self.sky.horizon_color
            density = 0.0022
            self.background = fog
        self.fog.setColor(*fog)
        self.fog.setExpDensity(density)
        set_fog(self.root, fog, density)
        water = lerp_rgb(SHALLOW_WATER, self.sky.horizon_color, 0.2 if underwater else 0.45)
        self.water.np.setColor(water[0] * 1.05, water[1] * 1.05, water[2] * 1.05, 0.35 if underwater else 0.88)
        self.snow.pos(0, math.sin(self.time * 0.1) * 1.5, 0)

    def update_camera(self, session, frame_dt):
        """Camera in terza persona che segue il sottomarino con un inseguimento morbido."""
        body = session.submarine.body
        f = body.forward()
        want = [body.position.x - f.x * 13, body.position.y + 4.5, body.position.z - f.z * 13]
        if not self.camera_ready:
            self.camera.position = want
            self.camera_ready = True
        else:
            k = 1 - math.exp(-4 * frame_dt)
            self.camera.position = [c + (w - c) * k for c, w in zip(self.camera.position, want)]
        self.camera.target = [body.position.x + f.x * 6, body.position.y + 0.5, body.position.z + f.z * 6]
