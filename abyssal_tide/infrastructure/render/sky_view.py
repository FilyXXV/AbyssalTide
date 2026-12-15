"""Cielo di Gliese 1214 b, visto dalla superficie: viola in alto, rosa all'orizzonte, con il sole.

Nello Sprint 1 il cielo è fisso (pieno giorno): il ciclo giorno/notte arriverà con la sua user story.
Il gruppo segue la camera (cielo "all'infinito").
"""
import math

from panda3d.core import (
    AmbientLight, DirectionalLight, Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
    GeomVertexWriter, NodePath,
)

from .shading import fog_off, set_unlit
from .three3d import Obj, basic, hex_rgb, sphere, to_world

SKY_TOP = hex_rgb(0x6A3DF0)
SKY_HORIZON = hex_rgb(0xFF8FC0)
SUN_WHITE = hex_rgb(0xFFF1E0)
SKY_RADIUS = 450


def _normalized(x, y, z):
    length = math.sqrt(x * x + y * y + z * z)
    return x / length, y / length, z / length


SUN_DIRECTION = _normalized(0.48, 0.88, -0.9)  # sole alto, un po' davanti alla camera


class SkyView:
    def __init__(self, parent):
        self.root = Obj(name='cielo')
        self.root.attach_to(parent)
        self.horizon_color = SKY_HORIZON
        self.dome = self.build_dome()
        self.dome.reparentTo(self.root.np)
        set_unlit(self.dome)
        fog_off(self.dome)
        self.dome.setDepthWrite(False)
        self.dome.setTwoSided(True)
        self.dome.setBin('background', 0)

        d = SUN_DIRECTION
        self.sun = Obj(sphere(16, 24, 16), basic(0xFFF1C2, fog=False))
        self.sun.add(Obj(sphere(34, 24, 16), basic(0xFFB36B, 0.25, additive=True, fog=False)))
        self.sun.np.setBin('background', 2)
        self.sun.np.setDepthWrite(False)
        self.sun.pos(d[0] * SKY_RADIUS * 0.8, d[1] * SKY_RADIUS * 0.8, d[2] * SKY_RADIUS * 0.8)
        self.root.add(self.sun)

        # Luci della scena: il sole e una luce ambiente diffusa.
        self.sun_light = DirectionalLight('sole')
        self.sun_light.setColor((SUN_WHITE[0] * 1.15, SUN_WHITE[1] * 1.15, SUN_WHITE[2] * 1.15, 1))
        self.sun_np = parent.attachNewNode(self.sun_light)
        self.sun_np.setPos(*to_world((d[0] * 100, d[1] * 100, d[2] * 100)))
        self.sun_np.lookAt(0, 0, 0)
        parent.setLight(self.sun_np)
        self.ambient = AmbientLight('ambiente')
        self.ambient_np = parent.attachNewNode(self.ambient)
        parent.setLight(self.ambient_np)

    def build_dome(self):
        """Sfera colorata con un gradiente dall'orizzonte allo zenit e un alone attorno al sole."""
        g = sphere(SKY_RADIUS, 32, 16)
        vdata = GeomVertexData('cielo', GeomVertexFormat.getV3c4(), Geom.UHStatic)
        vw = GeomVertexWriter(vdata, 'vertex')
        cw = GeomVertexWriter(vdata, 'color')
        sx, sy, sz = SUN_DIRECTION
        for x, y, z in g.pos:
            vw.addData3(x, y, -z)
            dx, dy, dz = _normalized(x, y, z) if (x or y or z) else (0, 1, 0)
            t = max(0.0, min(1.0, dy)) ** 0.55
            r, gr, b = (SKY_HORIZON[i] + (SKY_TOP[i] - SKY_HORIZON[i]) * t for i in range(3))
            k = (max(dx * sx + dy * sy + dz * sz, 0.0) ** 18) * 0.55
            cw.addData4(min(1.0, r + k), min(1.0, gr + 0.75 * k), min(1.0, b + 0.55 * k), 1)
        prim = GeomTriangles(Geom.UHStatic)
        for t in range(0, len(g.idx), 3):
            prim.addVertices(g.idx[t], g.idx[t + 2], g.idx[t + 1])
        geom = Geom(vdata)
        geom.addPrimitive(prim)
        node = GeomNode('cielo')
        node.addGeom(geom)
        return NodePath(node)

    def update(self, camera_position, show_sky, ambient_level, ambient_tint):
        self.root.pos(*camera_position)
        self.root.visible = show_sky
        a = ambient_level
        self.ambient.setColor((ambient_tint[0] * a, ambient_tint[1] * a, ambient_tint[2] * a, 1))
