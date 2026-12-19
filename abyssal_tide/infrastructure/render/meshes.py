"""Factory dei modelli 3D dell'ambiente (nessun asset esterno: build leggera,
nessun problema di licenze). Ogni funzione restituisce un nodo pronto."""
import math

from panda3d.core import TransparencyAttrib

from .shading import auto_shader_enabled, set_unlit
from .three3d import Mat, Obj, build_points, height_grid, mesh, plane, std

PI = math.pi


def create_seabed(world):
    """Fondale procedurale: somma di sinusoidi, sempre sotto il limite fisico seabed_y."""
    size = world.half_extent * 2.6

    def height(x, z):
        n = (math.sin(x * 0.045) * math.cos(z * 0.05) + 0.5 * math.sin(x * 0.13 + z * 0.09)
             + 0.25 * math.cos(z * 0.21 - x * 0.07))
        edge = max(0.0, max(abs(x), abs(z)) - world.half_extent) * 0.35  # pareti oltre i confini
        return world.seabed_y - 1.5 - abs(n) * 5 + edge

    return Obj(height_grid(size, 90, height), std(0x3A6B6A, flat=True), name='fondale')


def create_water_surface(world):
    size = world.half_extent * 3
    water = mesh(plane(size, size), Mat(color=0x6FD3FF, opacity=0.35, depth_write=False, metal=0.3),
                 pos=(0, world.surface_y + 0.6, 0), rot=(-PI / 2, 0, 0))
    return water


def create_points(points, color, size, opacity, dynamic=False, name='punti'):
    """Nuvola di punti (neve marina)."""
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


