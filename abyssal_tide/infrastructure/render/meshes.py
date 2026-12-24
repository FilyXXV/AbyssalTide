"""Factory dei modelli 3D dell'ambiente (nessun asset esterno: build leggera,
nessun problema di licenze). Ogni funzione restituisce un nodo pronto."""
import math

from panda3d.core import TransparencyAttrib

from .shading import auto_shader_enabled, set_unlit
from .three3d import (
    Mat, Obj, basic, box, build_points, cylinder, dodecahedron, height_grid, icosahedron, mesh,
    octahedron, plane, sphere, std,
)

PI = math.pi


def create_collectible(d):
    r = d.radius
    shape = d.shape
    if shape == 'icosahedron':
        geo = icosahedron(r)
    elif shape == 'box':
        geo = box(r * 1.2, r * 0.7, r * 1.2)
    elif shape == 'octahedron':
        geo = octahedron(r)
    elif shape == 'dodecahedron':
        geo = dodecahedron(r)
    elif shape == 'sphere':
        geo = sphere(r * 0.8, 16, 12)
    else:  # crystal
        geo = octahedron(r).scale(0.55, 1.4, 0.55)
    g = Obj(name=f'loot-{d.kind}')
    g.add(Obj(geo, Mat(color=d.color, emissive=d.color, ei=0.9, flat=True, metal=0.2)))
    # Alone additivo: rende visibili gli oggetti nella nebbia senza costose luci dinamiche.
    g.add(Obj(sphere(r * 1.9, 12, 8), basic(d.color, 0.12, additive=True)))
    return g


def create_seabed(world):
    """Fondale procedurale: somma di sinusoidi, sempre sotto il limite fisico seabed_y."""
    size = world.half_extent * 2.6

    def height(x, z):
        n = (math.sin(x * 0.045) * math.cos(z * 0.05) + 0.5 * math.sin(x * 0.13 + z * 0.09)
             + 0.25 * math.cos(z * 0.21 - x * 0.07))
        edge = max(0.0, max(abs(x), abs(z)) - world.half_extent) * 0.35  # pareti oltre i confini
        return world.seabed_y - 1.5 - abs(n) * 5 + edge

    # il colore viene impostato dal renderer in base alla zona
    return Obj(height_grid(size, 90, height), std(0x3A6B6A, flat=True), name='fondale')


def create_water_surface(world):
    size = world.half_extent * 3
    water = mesh(plane(size, size), Mat(color=0x6FD3FF, opacity=0.35, depth_write=False, metal=0.3),
                 pos=(0, world.surface_y + 0.6, 0), rot=(-PI / 2, 0, 0))
    return water


def create_beacon(world):
    """Il Faro: piattaforma di supporto galleggiante nel punto di partenza."""
    metal = std(0xDFE7EE, metal=0.6)
    lamp = mesh(sphere(1, 16, 12), Mat(color=0xFF8A5C, emissive=0xFF6B3D, ei=2), pos=(0, 10, 0))
    root = Obj(name='faro').add(
        mesh(cylinder(6, 6.5, 1.2, 24), metal),
        mesh(cylinder(0.4, 0.6, 9, 12), metal, pos=(0, 5, 0)),
        lamp,
    )
    root.pos(0, world.surface_y + 0.6, 0)
    return root, lamp


def create_colony_ruins(world, rand):
    """Rovine della colonia Haven-Deep: moduli bassi adagiati sul fondale (solo decorativi)."""
    g = Obj(name='rovine')
    mat = std(0x55636E, metal=0.4)
    light = Mat(color=0x1C2A33, emissive=0x28E0C8, ei=0.6)
    for _ in range(26):
        w = 4 + rand() * 6
        body = mesh(cylinder(w * 0.5, w * 0.55, 1.6, 10, False, 0, PI * (1 + rand())), mat)
        strip = mesh(box(w * 0.9, 0.15, 0.3), light, pos=(0, 0.85, 0))
        module = Obj().add(body, strip)
        module.set_transform(((rand() * 2 - 1) * world.half_extent * 0.9, world.seabed_y - 0.6,
                              (rand() * 2 - 1) * world.half_extent * 0.9),
                             ((rand() - 0.5) * 0.3, rand() * PI * 2, (rand() - 0.5) * 0.3))
        g.add(module)
    return g


def create_points(points, color, size, opacity, dynamic=False, name='punti'):
    """Nuvola di punti (neve marina, bolle, stelle)."""
    o = Obj(node=build_points(points, name, dynamic))
    o.np.setColor(*_rgb(color), opacity)
    set_unlit(o.np)
    o.np.setTransparency(TransparencyAttrib.MAlpha)
    o.np.setDepthWrite(False)
    if auto_shader_enabled():
        o.np.setRenderModeThickness(size)
        o.np.setRenderModePerspective(True)
    else:  # senza shader i punti "prospettici" diventano quadrati enormi: meglio punti di pochi pixel
        o.np.setRenderModeThickness(2 if size >= 1 else 3)
        o.np.setRenderModePerspective(False)
    o.np.setBin('transparent', 5)
    return o


def _rgb(color):
    return ((color >> 16) & 255) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255


def create_marine_snow(world, count, rand):
    """"Neve marina": particelle in sospensione che danno il senso di velocità e profondità."""
    pts = [((rand() * 2 - 1) * world.half_extent, world.seabed_y + rand() * (world.surface_y - world.seabed_y),
            (rand() * 2 - 1) * world.half_extent) for _ in range(count)]
    return create_points(pts, 0xCFEFFF, 0.35, 0.55, name='neve')
