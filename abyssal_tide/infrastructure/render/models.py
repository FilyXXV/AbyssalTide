"""Factory dei modelli 3D: il sottomarino Ondina con il collaudatore nella cupola.

Nessun asset esterno: tutte le forme sono costruite con geometrie generate dal codice
(solidi di rotazione per i corpi affusolati, estrusioni per le pinne).
Le coordinate seguono questa convenzione: prua verso -Z.
"""
import math
from dataclasses import dataclass, field

from .three3d import Mat, Obj, box, capsule, cone, cylinder, fin, glow, lathe, mesh, sphere, std, torus

PI = math.pi


def spindle(profile, segments=24):
    """Corpo affusolato lungo l'asse Z (prua verso -Z) da un profilo [raggio, posizione]."""
    return lathe(profile, segments).rotate_x(-PI / 2)


# ------------------------------------------------------------ sottomarino

@dataclass
class SubmarineModel:
    root: Obj
    propellers: list[Obj]  # eliche da far ruotare
    beacon: Obj  # luce di posizione sulla torretta (lampeggia)
    spin: list[float] = field(default_factory=list)


def propeller(blades, radius, mat):
    g = Obj()
    g.add(mesh(cone(radius * 0.28, radius * 0.7, 10), mat, rot=(PI / 2, 0, 0)))
    for i in range(blades):
        blade = mesh(box(radius * 0.32, radius, 0.04), mat, pos=(0, radius * 0.5, 0), rot=(0, 0.5, 0))
        arm = Obj().add(blade)
        arm.rot(0, 0, i / blades * PI * 2)
        g.add(arm)
    return g


def create_submarine():
    root = Obj(name='ondina')
    hull_mat = std(0xFFB703, metal=0.35)
    dark_mat = std(0x23303A, metal=0.6)
    steel_mat = std(0xB8C4CF, metal=0.8)
    stripe_mat = std(0x1B232B, metal=0.4)
    hazard_mat = std(0xFF5D3D)
    propellers = []

    # Scafo principale affusolato; la prua è aperta per la cupola di vetro.
    root.add(mesh(spindle([(0, -3.1), (0.35, -3.0), (0.72, -2.6), (1.0, -1.8), (1.16, -0.8), (1.2, 0.4),
                           (1.16, 1.3), (1.05, 2.0), (0.98, 2.25)]), hull_mat))
    # Anelli di giunzione e fascia di segnalazione.
    for z, r, m in ((-0.9, 1.17, stripe_mat), (0.6, 1.2, stripe_mat), (1.55, 1.05, hazard_mat)):
        root.add(mesh(torus(r, 0.05, 6, 32), m, pos=(0, 0, z)))

    # Cupola di vetro con il collaudatore ai comandi.
    glass = Mat(color=0x9BE7FF, opacity=0.32, emissive=0x1C6E8C, ei=0.25, depth_write=False)
    root.add(mesh(sphere(0.98, 24, 14, 0, PI * 2, 0, PI / 2), glass, pos=(0, 0, -2.25), rot=(-PI / 2, 0, 0)))
    root.add(mesh(torus(0.99, 0.07, 8, 32), steel_mat, pos=(0, 0, -2.25)))
    for i in range(2):
        root.add(mesh(torus(0.99, 0.035, 4, 24, PI), steel_mat, pos=(0, 0, -2.25), rot=(0, PI / 2, i * PI / 2)))
    pilot = create_pilot()
    pilot.set_transform((0, -0.62, -2.15), scale=(0.5, 0.5, 0.5))
    root.add(pilot)
    root.add(mesh(box(0.5, 0.5, 0.15), dark_mat, pos=(0, -0.35, -1.85)))

    # Torretta con periscopio, antenna e luce di posizione.
    root.add(mesh(cylinder(0.42, 0.55, 0.8, 16), hull_mat, pos=(0, 1.35, 0.1), scale=(1, 1, 2)))
    root.add(mesh(cylinder(0.43, 0.42, 0.08, 16), dark_mat, pos=(0, 1.78, 0.1), scale=(1, 1, 2)))
    root.add(mesh(cylinder(0.05, 0.05, 0.7, 8), steel_mat, pos=(0, 2.1, -0.35)))
    root.add(mesh(box(0.12, 0.12, 0.22), steel_mat, pos=(0, 2.45, -0.42)))
    root.add(mesh(cylinder(0.015, 0.02, 0.9, 6), steel_mat, pos=(0, 2.2, 0.55)))
    beacon = mesh(sphere(0.07, 10, 8), glow(0xFF3B3B, 2), pos=(0, 2.67, 0.55))
    root.add(beacon)

    # Timoni di profondità anteriori e impennaggi posteriori (pinne estruse).
    bow_plane = fin([(0, 0), (0.7, 0.12), (0.7, 0.32), (0, 0.42)], 0.05)
    for side in (-1, 1):
        root.add(mesh(bow_plane, dark_mat, pos=(side * 0.95, 0.1, -1.35), rot=(PI / 2, 0, 0), scale=(side, 1, 1)))
    tail_fin = fin([(0, 0), (1.05, 0.35), (1.05, 0.75), (0, 0.9)], 0.06)
    for i in range(4):
        f = mesh(tail_fin, dark_mat if i % 2 else hull_mat, pos=(0.55, 0, 0), rot=(PI / 2, 0, 0))
        pivot = Obj().add(f)
        pivot.set_transform((0, 0, 1.75), (0, 0, i * PI / 2))
        root.add(pivot)
    # Luci di navigazione: rossa a sinistra, verde a destra.
    root.add(mesh(sphere(0.06, 8, 6), glow(0xFF3030, 2.5), pos=(-1.62, 0, 2.15)))
    root.add(mesh(sphere(0.06, 8, 6), glow(0x30FF70, 2.5), pos=(1.62, 0, 2.15)))

    # Elica principale intubata.
    root.add(mesh(torus(0.62, 0.09, 8, 28), dark_mat, pos=(0, 0, 3.15)))
    main_prop = propeller(5, 0.55, steel_mat)
    main_prop.pos(0, 0, 3.15)
    root.add(main_prop)
    propellers.append(main_prop)

    # Propulsori laterali e serbatoi di zavorra.
    for side in (-1, 1):
        root.add(mesh(capsule(0.26, 1.3, 6, 14), dark_mat, pos=(side * 1.32, -0.45, 0.7), rot=(PI / 2, 0, 0)))
        root.add(mesh(box(0.35, 0.08, 0.6), dark_mat, pos=(side * 1.12, -0.32, 0.7)))
        root.add(mesh(sphere(0.1, 10, 8), glow(0xE6F7FF, 2), pos=(side * 1.32, -0.45, -0.2)))
        pod_prop = propeller(3, 0.25, steel_mat)
        pod_prop.pos(side * 1.32, -0.45, 1.65)
        propellers.append(pod_prop)
        root.add(pod_prop)
        root.add(mesh(capsule(0.2, 2.4, 6, 12), steel_mat, pos=(side * 0.55, -1.08, 0.1), rot=(PI / 2, 0, 0)))
    # Fari anteriori sotto la cupola.
    for side in (-1, 1):
        root.add(mesh(sphere(0.11, 10, 8), glow(0xFFF4D6, 3), pos=(side * 0.45, -0.75, -2.35)))

    return SubmarineModel(root, propellers, beacon, [0.0] * len(propellers))


# ------------------------------------------------------------- collaudatore

def create_pilot():
    """Collaudatore in tuta pressurizzata: usato nella cupola del sottomarino."""
    g = Obj(name='pilota')
    suit = std(0xFF9F1C)
    dark = std(0x2B3640)
    metal = std(0xDFE7EE, metal=0.7)
    visor = Mat(color=0x0F3A4A, emissive=0x3CC8FF, ei=0.9, metal=0.8)
    g.add(
        mesh(capsule(0.36, 0.5, 6, 14), suit, pos=(0, 1.25, 0), scale=(1, 1, 0.8)),
        mesh(box(0.4, 0.25, 0.08), dark, pos=(0, 1.38, -0.3)),
        mesh(sphere(0.04, 8, 6), glow(0x5CFFB0, 2), pos=(0.12, 1.42, -0.35)),
        mesh(torus(0.28, 0.06, 8, 20), metal, pos=(0, 1.72, 0), rot=(PI / 2, 0, 0)),
        mesh(sphere(0.32, 20, 16), metal, pos=(0, 1.98, 0)),
        mesh(sphere(0.25, 20, 14), visor, pos=(0, 1.98, -0.12), scale=(1, 0.72, 0.75)),
        mesh(cylinder(0.05, 0.05, 0.08, 8), glow(0xFFF4D6, 2), pos=(0.2, 2.18, -0.18), rot=(PI / 2, 0, 0)),
        # Zaino con due bombole.
        mesh(box(0.5, 0.6, 0.2), dark, pos=(0, 1.3, 0.32)),
    )
    for side in (-1, 1):
        g.add(mesh(capsule(0.09, 0.45, 4, 10), metal, pos=(side * 0.14, 1.32, 0.46)))
    # Braccia e gambe.
    for side in (-1, 1):
        g.add(
            mesh(capsule(0.1, 0.55, 4, 10), suit, pos=(side * 0.47, 1.25, -0.08), rot=(-0.6, 0, side * 0.15)),
            mesh(sphere(0.11, 10, 8), dark, pos=(side * 0.5, 0.98, -0.32)),
            mesh(capsule(0.13, 0.6, 4, 10), dark, pos=(side * 0.17, 0.5, 0)),
            mesh(box(0.22, 0.14, 0.34), metal, pos=(side * 0.17, 0.08, -0.05)),
        )
    return g
