"""Adapter di presentazione 3D della fase esterna (livello Infrastructure).

Legge lo stato della GameSession e lo traduce in una scena 3D; i modelli di risorse,
e nemici vengono creati e rimossi sincronizzandosi con il dominio
(così il cambio di zona non richiede notifiche esplicite).
"""
import math
import random

from panda3d.core import Fog, PerspectiveLens, Spotlight

from ...core.rng import create_seeded_random
from ...domain.math.vec3 import clamp
from .meshes import (
    create_beacon, create_collectible, create_colony_ruins, create_marine_snow,
    create_seabed, create_water_surface,
)
from .models import create_submarine
from .sky_view import SkyView
from .shading import enable_lighting, set_fog
from .three3d import hex_rgb, lerp_rgb, to_world

PI = math.pi
HEMI_SKY = hex_rgb(0x9ADFFF)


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
        self.background = hex_rgb(0x1F7FA6)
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

        rand = create_seeded_random(42)
        seabed = create_seabed(world)
        self.seabed = seabed
        self.water = create_water_surface(world)
        for o in (seabed, self.water, create_colony_ruins(world, rand.next)):
            o.attach_to(self.root)
        self.beacon, self.lamp = create_beacon(world)
        self.beacon.attach_to(self.root)
        self.snow = create_marine_snow(world, 2500, rand.next)
        self.snow.attach_to(self.root)
        self.collectibles = {}
        self.time = 0.0
        self.camera_ready = False
        self.zone_index = -1
        self.shallow = (0.0, 0.0, 0.0)
        self.deep = (0.0, 0.0, 0.0)
        self.snow_offset = [0.0, 0.0]
        self.rng = random.Random(3)

    # ----------------------------------------------------------- visibilità

    def show(self, visible):
        if visible:
            self.root.show()
        else:
            self.root.hide()

    # -------------------------------------------------------------- render

    def render(self, session, frame_dt):
        frozen = session.state != 'PLAYING'
        dt = 0.0 if frozen else frame_dt
        self.time += dt
        body = session.submarine.body
        zone = session.zone

        if zone.index != self.zone_index:
            self.zone_index = zone.index
            self.shallow = hex_rgb(zone.palette.shallow)
            self.deep = hex_rgb(zone.palette.deep)
            self.seabed.np.setColor(*hex_rgb(zone.palette.seabed), 1)
            self.camera_ready = False

        sub = self.sub
        sub.root.visible = not session.submarine.is_ejected
        sub.root.set_transform((body.position.x, body.position.y, body.position.z),
                               (clamp(body.velocity.y * 0.06, -0.4, 0.4), body.heading, 0), 'YXZ')
        for i, p in enumerate(sub.propellers):
            sub.spin[i] += dt * (2 + body.speed * 1.5)
            p.rot(0, 0, sub.spin[i])
        sub.beacon.np.setColorScale(*((3, 3, 3, 1) if math.sin(self.time * 5) > 0.6 else (0.5, 0.5, 0.5, 1)))

        self.sync_collectibles(session)
        self.update_camera(session, frame_dt)
        self.update_atmosphere(session)
        self.lamp.np.setColorScale(1.2 + 0.4 * math.sin(self.time * 4), 1, 1, 1)

    # ------------------------------------------------------- sincronizzazione

    def sync_collectibles(self, session):
        present = set()
        for c in session.collectibles:
            present.add(c.id)
            obj = self.collectibles.get(c.id)
            if obj is None:
                obj = create_collectible(c.definition)
                obj.attach_to(self.root)
                self.collectibles[c.id] = obj
            obj.visible = c.active
            if not c.active:
                continue
            obj.set_transform((c.position.x, c.position.y + math.sin(self.time * 1.5 + c.id) * 0.4, c.position.z),
                              (0, self.time * 0.7 + c.id, 0))
        self.prune(self.collectibles, present)

    def prune(self, objs, present):
        """Rimuove dalla scena gli oggetti che nel dominio non esistono più."""
        for oid in list(objs):
            if oid not in present:
                objs.pop(oid).remove()

    # ------------------------------------------------------------ atmosfera

    def update_atmosphere(self, session):
        """Sopra l'acqua si vede il cielo; sott'acqua la nebbia della zona, più scura man mano che si scende."""
        underwater = self.camera.position[1] < self.world.surface_y + 0.6
        self.sky.update(tuple(self.camera.position), not underwater, 0.7, HEMI_SKY)

        if underwater:
            depth_ratio = session.submarine.body.depth_ratio
            fog = lerp_rgb(self.shallow, self.deep, depth_ratio ** 0.7)
            density = 0.01 + depth_ratio * 0.012
            self.fog.setColor(*fog)
            self.fog.setExpDensity(density)
            set_fog(self.root, fog, density)
            self.background = fog
        else:
            density = 0.0022
            self.fog.setColor(*self.sky.horizon_color)
            self.fog.setExpDensity(density)
            set_fog(self.root, self.sky.horizon_color, density)
            self.background = self.sky.horizon_color
        water_color = lerp_rgb(self.shallow, self.sky.horizon_color, 0.2 if underwater else 0.45)
        self.water.np.setColor(water_color[0] * 1.05, water_color[1] * 1.05, water_color[2] * 1.05,
                                0.35 if underwater else 0.88)
        self.snow.pos(self.snow_offset[0], math.sin(self.time * 0.1) * 1.5, self.snow_offset[1])

    # --------------------------------------------------------------- camera

    def update_camera(self, session, frame_dt):
        """Camera in terza persona con inseguimento smorzato."""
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
