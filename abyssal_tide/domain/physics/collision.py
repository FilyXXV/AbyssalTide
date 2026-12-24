"""Collisioni tra sfere (sottomarino, risorse e nemici sono tutti trattati come sfere)."""
from ..math.vec3 import distance_sq


def spheres_overlap(a, ra, b, rb):
    """Due sfere si toccano se la distanza tra i centri è <= somma dei raggi."""
    return distance_sq(a, b) <= (ra + rb) ** 2


def find_overlapping(center, radius, candidates):
    """Restituisce gli oggetti attivi che toccano la sfera (center, radius).

    Ogni candidato deve avere ``position``, ``radius`` e ``active``. Controllarli tutti uno per uno
    va benissimo per il centinaio di oggetti del gioco.
    """
    return [c for c in candidates if c.active and spheres_overlap(center, radius, c.position, c.radius)]
