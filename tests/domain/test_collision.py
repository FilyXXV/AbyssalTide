from dataclasses import dataclass

from abyssal_tide.domain.math.vec3 import Vec3
from abyssal_tide.domain.physics.collision import find_overlapping, spheres_overlap

O = Vec3(0, 0, 0)


@dataclass
class Item:
    id: int
    position: Vec3
    radius: float
    active: bool


class TestCollisioniSferaSfera:
    def test_rileva_sovrapposizione_contatto_e_separazione(self):
        assert spheres_overlap(O, 1, Vec3(1.5, 0, 0), 1)
        assert spheres_overlap(O, 1, Vec3(2, 0, 0), 1)  # contatto
        assert not spheres_overlap(O, 1, Vec3(2.01, 0, 0), 1)

    def test_funziona_in_tutte_e_tre_le_dimensioni(self):
        assert spheres_overlap(O, 1, Vec3(1, 1, 1), 1)  # dist ≈ 1.73
        assert not spheres_overlap(O, 1, Vec3(2, 2, 0), 0.5)

    def test_find_overlapping_ignora_gli_oggetti_non_attivi(self):
        items = [
            Item(1, Vec3(1, 0, 0), 1, True),
            Item(2, Vec3(1, 0, 0), 1, False),
            Item(3, Vec3(50, 0, 0), 1, True),
        ]
        assert [i.id for i in find_overlapping(O, 1, items)] == [1]
