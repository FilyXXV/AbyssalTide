"""Piccolo adattatore 3D sopra Panda3D (il motore usato da Ursina).

I modelli del gioco sono stati progettati con le convenzioni di Three.js
(asse Y in alto, prua verso −Z, sistema destrorso). Ursina/Panda3D usa invece un
sistema sinistrorso con +Z in avanti. Questo modulo permette di descrivere geometrie
e trasformazioni con le convenzioni originali e le converte in un unico punto
(specchiando l'asse Z): così i modelli procedurali restano identici all'originale.

Contiene:
 - ``Geo``: geometria indicizzata (posizioni, normali, triangoli) con generatori
   equivalenti a quelli di Three.js (box, sphere, cylinder, cone, torus, lathe, ...);
 - ``Mat``: descrizione del materiale (colore, emissione, trasparenza, additivo);
 - ``Obj``: nodo della scena con posizione, rotazione (Euler) e scala.
"""
import math
from dataclasses import dataclass

from panda3d.core import (
    ColorBlendAttrib,
    Geom,
    GeomLines,
    GeomNode,
    GeomPoints,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    LMatrix4f,
    Material,
    NodePath,
    PandaNode,
    TransparencyAttrib,
)

from .shading import fog_off, set_lit, set_unlit

TAU = math.pi * 2


def hex_rgb(color):
    return ((color >> 16) & 255) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255


def lerp_rgb(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


# --------------------------------------------------------------------- matrici
# Matrici 4x4 in convenzione "vettore colonna" (come Three.js), memorizzate per righe.

def mat_mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def _rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return [[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]]


def _rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]]


def _rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def euler_matrix(x, y, z, order='XYZ'):
    """Rotazione di Eulero con la stessa semantica di THREE.Euler."""
    mats = {'X': _rot_x(x), 'Y': _rot_y(y), 'Z': _rot_z(z)}
    m = mats[order[0]]
    m = mat_mul(m, mats[order[1]])
    return mat_mul(m, mats[order[2]])


def compose(pos, rot, order, scale):
    r = euler_matrix(rot[0], rot[1], rot[2], order)
    sx, sy, sz = scale
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, pos[0]],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, pos[1]],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, pos[2]],
        [0, 0, 0, 1],
    ]


_FLIP = (1, 1, -1, 1)


def to_panda(m):
    """Matrice Three.js → matrice Panda3D (specchio su Z e convenzione a vettore riga)."""
    return LMatrix4f(*[m[c][r] * _FLIP[r] * _FLIP[c] for r in range(4) for c in range(4)])


def to_world(p):
    """Punto in coordinate Three.js → coordinate Ursina."""
    return p[0], p[1], -p[2]


def _transform_point(m, p):
    return (m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2] + m[0][3],
            m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2] + m[1][3],
            m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2] + m[2][3])


def _normal_matrix(m):
    """Inversa trasposta della parte lineare (corretta anche con scale non uniformi)."""
    a = [row[:3] for row in m[:3]]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
           - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    if abs(det) < 1e-12:
        return a
    inv_det = 1 / det
    cof = [[(a[(r + 1) % 3][(c + 1) % 3] * a[(r + 2) % 3][(c + 2) % 3]
             - a[(r + 1) % 3][(c + 2) % 3] * a[(r + 2) % 3][(c + 1) % 3]) * inv_det for c in range(3)] for r in range(3)]
    return cof  # cofattori / det = (inversa)^T


def _norm(v):
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return v[0] / length, v[1] / length, v[2] / length


def _cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


# ------------------------------------------------------------------- geometrie

class Geo:
    """Geometria indicizzata in coordinate Three.js."""

    def __init__(self, pos=None, nor=None, idx=None):
        self.pos = pos or []
        self.nor = nor or []
        self.idx = idx or []

    def copy(self):
        return Geo(list(self.pos), list(self.nor), list(self.idx))

    def transform(self, m):
        nm = _normal_matrix(m)
        self.pos = [_transform_point(m, p) for p in self.pos]
        self.nor = [_norm((nm[0][0] * n[0] + nm[0][1] * n[1] + nm[0][2] * n[2],
                           nm[1][0] * n[0] + nm[1][1] * n[1] + nm[1][2] * n[2],
                           nm[2][0] * n[0] + nm[2][1] * n[1] + nm[2][2] * n[2])) for n in self.nor]
        return self

    def rotate_x(self, a):
        return self.transform(_rot_x(a))

    def scale(self, x, y, z):
        return self.transform([[x, 0, 0, 0], [0, y, 0, 0], [0, 0, z, 0], [0, 0, 0, 1]])

    def inverted(self):
        """Normali rivolte verso l'interno (equivalente di side: BackSide)."""
        self.nor = [(-n[0], -n[1], -n[2]) for n in self.nor]
        return self

    def flat(self):
        """Ombreggiatura piatta (stile low-poly): un vertice per triangolo e normale di faccia."""
        pos = []
        nor = []
        for t in range(0, len(self.idx), 3):
            a, b, c = (self.pos[self.idx[t]], self.pos[self.idx[t + 1]], self.pos[self.idx[t + 2]])
            n = _norm(_cross(_sub(b, a), _sub(c, a)))
            pos += [a, b, c]
            nor += [n, n, n]
        return Geo(pos, nor, list(range(len(pos))))


def _grid(rows):
    idx = []
    for j in range(len(rows) - 1):
        for i in range(len(rows[j]) - 1):
            a, b = rows[j][i], rows[j + 1][i]
            c, d = rows[j + 1][i + 1], rows[j][i + 1]
            idx += [a, b, d, b, c, d]
    return idx


def box(w, h, d):
    g = Geo()
    hw, hh, hd = w / 2, h / 2, d / 2
    faces = [
        ((1, 0, 0), [(hw, -hh, hd), (hw, -hh, -hd), (hw, hh, -hd), (hw, hh, hd)]),
        ((-1, 0, 0), [(-hw, -hh, -hd), (-hw, -hh, hd), (-hw, hh, hd), (-hw, hh, -hd)]),
        ((0, 1, 0), [(-hw, hh, hd), (hw, hh, hd), (hw, hh, -hd), (-hw, hh, -hd)]),
        ((0, -1, 0), [(-hw, -hh, -hd), (hw, -hh, -hd), (hw, -hh, hd), (-hw, -hh, hd)]),
        ((0, 0, 1), [(-hw, -hh, hd), (hw, -hh, hd), (hw, hh, hd), (-hw, hh, hd)]),
        ((0, 0, -1), [(hw, -hh, -hd), (-hw, -hh, -hd), (-hw, hh, -hd), (hw, hh, -hd)]),
    ]
    for n, quad in faces:
        b = len(g.pos)
        g.pos += quad
        g.nor += [n] * 4
        g.idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return g


def sphere(r, ws=16, hs=12, phi_start=0, phi_len=TAU, theta_start=0, theta_len=math.pi):
    g = Geo()
    rows = []
    for y in range(hs + 1):
        v = y / hs
        th = theta_start + v * theta_len
        row = []
        for x in range(ws + 1):
            u = x / ws
            ph = phi_start + u * phi_len
            p = (-r * math.cos(ph) * math.sin(th), r * math.cos(th), r * math.sin(ph) * math.sin(th))
            row.append(len(g.pos))
            g.pos.append(p)
            g.nor.append(_norm(p) if r else (0, 1, 0))
        rows.append(row)
    g.idx = _grid(rows)
    return g


def lathe(points, segments=12, phi_start=0, phi_len=TAU):
    """Solido di rotazione attorno all'asse Y (come THREE.LatheGeometry)."""
    g = Geo()
    rows = []
    n = len(points)
    # normali del profilo (perpendicolari ai segmenti, mediate sui vertici interni)
    prof_n = []
    for i in range(n):
        if i == 0:
            dx, dy = points[1][0] - points[0][0], points[1][1] - points[0][1]
        elif i == n - 1:
            dx, dy = points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]
        else:
            dx, dy = points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1]
        length = math.hypot(dx, dy) or 1
        prof_n.append((dy / length, -dx / length))
    for s in range(segments + 1):
        phi = phi_start + s / segments * phi_len
        sn, cs = math.sin(phi), math.cos(phi)
        col = []
        for (px, py), (nx, ny) in zip(points, prof_n):
            col.append(len(g.pos))
            g.pos.append((px * sn, py, px * cs))
            g.nor.append(_norm((nx * sn, ny, nx * cs)))
        rows.append(col)
    # righe = segmenti, colonne = punti del profilo
    for s in range(segments):
        for i in range(n - 1):
            a, b = rows[s][i], rows[s + 1][i]
            c, d = rows[s + 1][i + 1], rows[s][i + 1]
            g.idx += [a, b, d, b, c, d]
    return g


def cylinder(rt, rb, h, radial=16, open_ended=False, theta_start=0, theta_len=TAU):
    g = Geo()
    hh = h / 2
    slope = (rb - rt) / h if h else 0
    rows = []
    for y, r in ((hh, rt), (-hh, rb)):
        row = []
        for x in range(radial + 1):
            th = theta_start + x / radial * theta_len
            sn, cs = math.sin(th), math.cos(th)
            row.append(len(g.pos))
            g.pos.append((r * sn, y, r * cs))
            g.nor.append(_norm((sn, slope, cs)))
        rows.append(row)
    g.idx = _grid(rows)
    if not open_ended:
        for y, r, ny in ((hh, rt, 1), (-hh, rb, -1)):
            if r <= 0:
                continue
            center = len(g.pos)
            g.pos.append((0, y, 0))
            g.nor.append((0, ny, 0))
            ring = []
            for x in range(radial + 1):
                th = theta_start + x / radial * theta_len
                ring.append(len(g.pos))
                g.pos.append((r * math.sin(th), y, r * math.cos(th)))
                g.nor.append((0, ny, 0))
            for x in range(radial):
                if ny > 0:
                    g.idx += [center, ring[x], ring[x + 1]]
                else:
                    g.idx += [center, ring[x + 1], ring[x]]
    return g


def cone(r, h, radial=12, open_ended=False):
    return cylinder(0, r, h, radial, open_ended)


def torus(radius, tube, radial=8, tubular=24, arc=TAU):
    """Toro nel piano XY (come THREE.TorusGeometry)."""
    g = Geo()
    rows = []
    for j in range(radial + 1):
        v = j / radial * TAU
        row = []
        for i in range(tubular + 1):
            u = i / tubular * arc
            cx, cy = radius * math.cos(u), radius * math.sin(u)
            p = ((radius + tube * math.cos(v)) * math.cos(u), (radius + tube * math.cos(v)) * math.sin(u),
                 tube * math.sin(v))
            row.append(len(g.pos))
            g.pos.append(p)
            g.nor.append(_norm((p[0] - cx, p[1] - cy, p[2])))
        rows.append(row)
    g.idx = _grid(rows)
    return g


def ring(inner, outer, segments=32):
    """Corona circolare nel piano XY, normale +Z."""
    g = Geo()
    rows = []
    for r in (inner, outer):
        row = []
        for i in range(segments + 1):
            a = i / segments * TAU
            row.append(len(g.pos))
            g.pos.append((r * math.cos(a), r * math.sin(a), 0))
            g.nor.append((0, 0, 1))
        rows.append(row)
    g.idx = _grid(rows)
    return g


def circle(r, segments=24):
    """Disco nel piano XY, normale +Z."""
    g = Geo([(0, 0, 0)], [(0, 0, 1)])
    for i in range(segments + 1):
        a = i / segments * TAU
        g.pos.append((r * math.cos(a), r * math.sin(a), 0))
        g.nor.append((0, 0, 1))
    for i in range(1, segments + 1):
        g.idx += [0, i, i + 1]
    return g


def plane(w, h, ws=1, hs=1):
    """Piano nel piano XY, normale +Z."""
    g = Geo()
    rows = []
    for j in range(hs + 1):
        row = []
        for i in range(ws + 1):
            row.append(len(g.pos))
            g.pos.append((-w / 2 + w * i / ws, h / 2 - h * j / hs, 0))
            g.nor.append((0, 0, 1))
        rows.append(row)
    g.idx = _grid(rows)
    return g


def capsule(r, length, cap_segments=4, radial=12):
    """Capsula lungo Y (come THREE.CapsuleGeometry)."""
    pts = []
    half = length / 2
    for i in range(cap_segments + 1):
        a = -math.pi / 2 + i / cap_segments * (math.pi / 2)
        pts.append((r * math.cos(a), -half + r * math.sin(a)))
    for i in range(cap_segments + 1):
        a = i / cap_segments * (math.pi / 2)
        pts.append((r * math.cos(a), half + r * math.sin(a)))
    pts[0] = (0.0, pts[0][1])
    pts[-1] = (0.0, pts[-1][1])
    return lathe(pts, radial)


def _polyhedron(verts, faces, r):
    v = [tuple(c * r for c in _norm(p)) for p in verts]
    g = Geo()
    for f in faces:
        for k in range(1, len(f) - 1):
            g.pos += [v[f[0]], v[f[k]], v[f[k + 1]]]
    g.nor = [(0, 1, 0)] * len(g.pos)
    g.idx = list(range(len(g.pos)))
    return g.flat()


def octahedron(r):
    verts = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = [(0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2), (1, 2, 5), (1, 5, 3), (1, 3, 4), (1, 4, 2)]
    return _polyhedron(verts, faces, r)


def icosahedron(r):
    t = (1 + math.sqrt(5)) / 2
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
             (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
             (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    return _polyhedron(verts, faces, r)


def dodecahedron(r):
    t = (1 + math.sqrt(5)) / 2
    q = 1 / t
    verts = [(-1, -1, -1), (-1, -1, 1), (-1, 1, -1), (-1, 1, 1), (1, -1, -1), (1, -1, 1), (1, 1, -1), (1, 1, 1),
             (0, -q, -t), (0, -q, t), (0, q, -t), (0, q, t), (-q, -t, 0), (-q, t, 0), (q, -t, 0), (q, t, 0),
             (-t, 0, -q), (t, 0, -q), (-t, 0, q), (t, 0, q)]
    faces = [(3, 11, 7, 15, 13), (7, 19, 17, 6, 15), (17, 4, 8, 10, 6), (8, 0, 16, 2, 10), (0, 12, 1, 18, 16),
             (6, 10, 2, 13, 15), (2, 16, 18, 3, 13), (18, 1, 9, 11, 3), (4, 14, 12, 0, 8), (11, 9, 5, 19, 7),
             (19, 5, 14, 4, 17), (1, 12, 14, 5, 9)]
    return _polyhedron(verts, faces, r)


def _triangulate(poly):
    """Ear clipping per poligoni semplici (anche concavi)."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    order = list(range(n)) if area > 0 else list(reversed(range(n)))
    tris = []

    def inside(p, a, b, c):
        def s(p1, p2, p3):
            return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
        d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

    guard = 0
    while len(order) > 3 and guard < 500:
        guard += 1
        for k in range(len(order)):
            i0, i1, i2 = order[k - 1], order[k], order[(k + 1) % len(order)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 0:
                continue
            if any(inside(poly[j], a, b, c) for j in order if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            order.pop(k)
            break
    if len(order) == 3:
        tris.append((order[0], order[1], order[2]))
    return tris


def fin(points, thickness):
    """Pinna piatta estrusa da un contorno 2D nel piano XY (come la ExtrudeGeometry originale)."""
    t = thickness * 1.8 / 2  # spessore + smusso dell'originale
    pts = list(points)
    tris = _triangulate(pts)
    g = Geo()
    for z, nz in ((t, 1), (-t, -1)):
        base = len(g.pos)
        g.pos += [(x, y, z) for x, y in pts]
        g.nor += [(0, 0, nz)] * len(pts)
        for a, b, c in tris:
            g.idx += [base + a, base + b, base + c] if nz > 0 else [base + a, base + c, base + b]
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        nrm = _norm((y1 - y0, -(x1 - x0), 0))
        b = len(g.pos)
        g.pos += [(x0, y0, t), (x1, y1, t), (x1, y1, -t), (x0, y0, -t)]
        g.nor += [nrm] * 4
        g.idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return g


def _catmull(points, samples):
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    segs = len(points) - 1
    for s in range(samples + 1):
        f = s / samples * segs
        i = min(int(f), segs - 1)
        t = f - i
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        t2, t3 = t * t, t * t * t
        out.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in range(3)))
    return out


def tube(points, segments, radius, radial):
    """Tubo lungo una curva Catmull-Rom (come THREE.TubeGeometry)."""
    path = _catmull(points, segments)
    g = Geo()
    rows = []
    prev_n = None
    for i, p in enumerate(path):
        tangent = _norm(_sub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)]))
        if prev_n is None:
            helper = (1, 0, 0) if abs(tangent[0]) < 0.9 else (0, 0, 1)
            prev_n = _norm(_cross(tangent, helper))
        n = _norm(_cross(_cross(tangent, prev_n), tangent))
        b = _cross(tangent, n)
        prev_n = n
        row = []
        for j in range(radial + 1):
            a = j / radial * TAU
            d = tuple(math.cos(a) * n[k] + math.sin(a) * b[k] for k in range(3))
            row.append(len(g.pos))
            g.pos.append((p[0] + radius * d[0], p[1] + radius * d[1], p[2] + radius * d[2]))
            g.nor.append(d)
        rows.append(row)
    g.idx = _grid(rows)
    return g


def height_grid(size, segments, height_fn):
    """Griglia orizzontale (piano XZ) con altezza calcolata da ``height_fn(x, z)``."""
    g = Geo()
    rows = []
    for j in range(segments + 1):
        row = []
        z = -size / 2 + size * j / segments
        for i in range(segments + 1):
            x = -size / 2 + size * i / segments
            row.append(len(g.pos))
            g.pos.append((x, height_fn(x, z), z))
            g.nor.append((0, 1, 0))
        rows.append(row)
    for j in range(segments):
        for i in range(segments):
            a, b, c, d = rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]
            g.idx += [a, b, d, b, c, d]
    return g


# -------------------------------------------------------------------- materiali

@dataclass
class Mat:
    color: int = 0xFFFFFF
    emissive: int | None = None
    ei: float = 1.0  # intensità dell'emissione
    opacity: float = 1.0
    unlit: bool = False  # come MeshBasicMaterial
    additive: bool = False  # fusione additiva (aloni, fiamme)
    depth_write: bool = True
    wireframe: bool = False
    flat: bool = False
    fog: bool = True
    metal: float = 0.0  # lucentezza approssimata (riflesso speculare)


def std(color, emissive=None, ei=1.0, **kw):
    return Mat(color=color, emissive=emissive, ei=ei, **kw)


def glow(color, intensity=1.5):
    return Mat(color=color, emissive=color, ei=intensity)


def basic(color, opacity=1.0, additive=False, **kw):
    return Mat(color=color, opacity=opacity, unlit=True, additive=additive,
               depth_write=not (additive or opacity < 1), **kw)


def panda_material(mat, emission_scale=1.0):
    m = Material()
    r, g, b = hex_rgb(mat.color)
    m.setDiffuse((r, g, b, mat.opacity))
    m.setAmbient((r, g, b, 1))
    if mat.metal > 0:
        m.setSpecular((0.6 * mat.metal, 0.6 * mat.metal, 0.6 * mat.metal, 1))
        m.setShininess(40)
    if mat.emissive is not None:
        er, eg, eb = hex_rgb(mat.emissive)
        k = mat.ei * emission_scale * 0.55
        m.setEmission((er * k, eg * k, eb * k, 1))
    return m


def apply_material(np, mat):
    r, g, b = hex_rgb(mat.color)
    np.setColor(r, g, b, mat.opacity)
    np.setTwoSided(True)  # lo specchio su Z inverte l'ordine dei vertici: si disegnano entrambe le facce
    if mat.unlit:
        set_unlit(np)
    else:
        np.setMaterial(panda_material(mat), 1)
        set_lit(np)
    if mat.additive:
        np.setTransparency(TransparencyAttrib.MAlpha)
        np.setAttrib(ColorBlendAttrib.make(ColorBlendAttrib.MAdd, ColorBlendAttrib.OIncomingAlpha,
                                           ColorBlendAttrib.OOne))
        np.setDepthWrite(False)
        np.setBin('fixed', 20)
    elif mat.opacity < 1:
        np.setTransparency(TransparencyAttrib.MAlpha)
        np.setBin('transparent', 10)
    if not mat.depth_write:
        np.setDepthWrite(False)
    if mat.wireframe:
        np.setRenderModeWireframe()
    if not mat.fog:
        fog_off(np)


def build_geom(geo, name='geo'):
    fmt = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData(name, fmt, Geom.UHStatic)
    vdata.setNumRows(len(geo.pos))
    vw = GeomVertexWriter(vdata, 'vertex')
    nw = GeomVertexWriter(vdata, 'normal')
    for (x, y, z), (nx, ny, nz) in zip(geo.pos, geo.nor):
        vw.addData3(x, y, -z)
        nw.addData3(nx, ny, -nz)
    prim = GeomTriangles(Geom.UHStatic)
    idx = geo.idx
    for t in range(0, len(idx), 3):
        prim.addVertices(idx[t], idx[t + 2], idx[t + 1])  # specchio: si inverte l'ordine
    geom = Geom(vdata)
    geom.addPrimitive(prim)
    node = GeomNode(name)
    node.addGeom(geom)
    return node


def build_points(points, name='points', dynamic=False):
    fmt = GeomVertexFormat.getV3()
    vdata = GeomVertexData(name, fmt, Geom.UHDynamic if dynamic else Geom.UHStatic)
    vw = GeomVertexWriter(vdata, 'vertex')
    count = 0
    for x, y, z in points:
        vw.addData3(x, y, -z)
        count += 1
    prim = GeomPoints(Geom.UHStatic)
    prim.addConsecutiveVertices(0, count)
    geom = Geom(vdata)
    geom.addPrimitive(prim)
    node = GeomNode(name)
    node.addGeom(geom)
    return node


def build_line(a, b, name='line'):
    vdata = GeomVertexData(name, GeomVertexFormat.getV3(), Geom.UHStatic)
    vw = GeomVertexWriter(vdata, 'vertex')
    vw.addData3(a[0], a[1], -a[2])
    vw.addData3(b[0], b[1], -b[2])
    prim = GeomLines(Geom.UHStatic)
    prim.addVertices(0, 1)
    geom = Geom(vdata)
    geom.addPrimitive(prim)
    node = GeomNode(name)
    node.addGeom(geom)
    return node


# ---------------------------------------------------------------------- nodi

class Obj:
    """Nodo della scena con trasformazioni in convenzione Three.js."""

    def __init__(self, geo=None, mat=None, name='obj', node=None):
        if node is not None:
            self.np = NodePath(node)
        elif geo is not None:
            g = geo.flat() if mat is not None and mat.flat else geo
            self.np = NodePath(build_geom(g, name))
        else:
            self.np = NodePath(PandaNode(name))
        if mat is not None:
            apply_material(self.np, mat)
        self.mat = mat
        self._pos = (0.0, 0.0, 0.0)
        self._rot = (0.0, 0.0, 0.0)
        self.order = 'XYZ'
        self._scale = (1.0, 1.0, 1.0)

    # --- gerarchia ---
    def add(self, *children):
        for c in children:
            c.np.reparentTo(self.np)
        return self

    def attach_to(self, parent):
        self.np.reparentTo(parent)
        return self

    def remove(self):
        self.np.removeNode()

    # --- trasformazioni ---
    def apply(self):
        self.np.setMat(to_panda(compose(self._pos, self._rot, self.order, self._scale)))

    def pos(self, x, y, z):
        self._pos = (x, y, z)
        self.apply()
        return self

    def rot(self, x=0.0, y=0.0, z=0.0, order='XYZ'):
        self._rot = (x, y, z)
        self.order = order
        self.apply()
        return self

    def scl(self, x, y=None, z=None):
        self._scale = (x, x if y is None else y, x if z is None else z)
        self.apply()
        return self

    def set_transform(self, pos, rot=(0, 0, 0), order='XYZ', scale=None):
        self._pos, self._rot, self.order = pos, rot, order
        if scale is not None:
            self._scale = scale
        self.apply()
        return self

    @property
    def position(self):
        return self._pos

    @property
    def rotation(self):
        return self._rot

    @property
    def scale(self):
        return self._scale

    @property
    def visible(self):
        return not self.np.isHidden()

    @visible.setter
    def visible(self, value):
        if value:
            self.np.show()
        else:
            self.np.hide()


def mesh(geo, mat, pos=(0, 0, 0), rot=None, scale=None,
         order='XYZ'):
    """Scorciatoia: crea un nodo con geometria e materiale già posizionato."""
    o = Obj(geo, mat)
    o.set_transform(pos, rot or (0, 0, 0), order, scale)
    return o


def group(*children, pos=(0, 0, 0)):
    g = Obj()
    g.add(*children)
    g.pos(*pos)
    return g
