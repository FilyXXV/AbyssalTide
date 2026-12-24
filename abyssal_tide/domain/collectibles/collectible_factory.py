from ...core.rng import random_range
from ..math.vec3 import Vec3
from .collectible import Collectible
from .loot import LOOT_KINDS, LOOT_TABLE


def weighted_pick(entries, r):
    """Sceglie un elemento in base al peso. ``entries`` è una lista di (elemento, peso), ``r`` è tra 0 e 1.

    Esempio: [('a', 1), ('b', 3)] → 'a' esce il 25% delle volte, 'b' il 75%.
    """
    total = sum(max(0.0, weight) for _, weight in entries)
    if not entries or total <= 0:
        raise ValueError('weighted_pick: nessun elemento con peso positivo')
    target = r * total
    cumulative = 0.0
    for item, weight in entries:
        cumulative += max(0.0, weight)
        if target < cumulative:
            return item
    return entries[-1][0]


class CollectibleFactory:
    """Pattern Factory: tutte le risorse vengono create qui.

    Assegna un id diverso a ogni risorsa e sceglie il tipo con le probabilità della zona.
    """

    def __init__(self, rng, table=None):
        self.rng = rng
        self.table = table if table is not None else LOOT_TABLE
        self.next_id = 1

    def create(self, kind, position):
        c = Collectible(self.next_id, self.table[kind], position.copy())
        self.next_id += 1
        return c

    def roll_kind(self, weights):
        return weighted_pick([(kind, weights[kind]) for kind in LOOT_KINDS], self.rng.next())

    def create_field(self, world, spawn, weights):
        """Crea tutte le risorse di una zona in posizioni casuali."""
        limit = world.half_extent - spawn.margin
        result = []
        for _ in range(spawn.collectible_count):
            kind = self.roll_kind(weights)
            pos = Vec3(random_range(self.rng, -limit, limit),
                       random_range(self.rng, world.seabed_y + spawn.margin, world.surface_y - spawn.margin),
                       random_range(self.rng, -limit, limit))
            result.append(self.create(kind, pos))
        return result
