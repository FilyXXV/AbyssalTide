import pytest

from abyssal_tide.config.game_config import DEFAULT_CONFIG
from abyssal_tide.core.rng import create_seeded_random
from abyssal_tide.domain.collectibles.collectible_factory import CollectibleFactory, weighted_pick
from abyssal_tide.domain.collectibles.loot import LOOT_TABLE
from abyssal_tide.domain.descent.zones import ZONES, format_depth, real_depth_km
from abyssal_tide.domain.math.vec3 import Vec3
from tests.helpers import sequence_random

world = DEFAULT_CONFIG.world
spawn = DEFAULT_CONFIG.spawn


class TestZones:
    """Zones — l'oceano di Gliese 1214 b."""

    def test_la_zona_1_parte_dalla_superficie(self):
        z = ZONES[0]
        assert z.index == 1
        assert z.start_km == 0
        assert z.end_km > z.start_km
        assert z.credit_scale == 1

    def test_real_depth_km_interpola_nella_zona(self):
        z = ZONES[0]
        assert real_depth_km(z, 0) == z.start_km
        assert real_depth_km(z, 1) == z.end_km
        assert real_depth_km(z, 0.5) == (z.start_km + z.end_km) / 2

    def test_format_depth_usa_i_metri_sotto_il_chilometro(self):
        assert format_depth(0.65) == '650 m'
        assert format_depth(1234) == '1.234 km'
        assert format_depth(10500) == '10.500 km'


class TestCollectibleFactory:
    """CollectibleFactory — risorse per zona."""

    def test_weighted_pick_rispetta_le_fette_cumulative_dei_pesi(self):
        entries = [('a', 1), ('b', 3)]
        assert weighted_pick(entries, 0.24) == 'a'
        assert weighted_pick(entries, 0.25) == 'b'
        with pytest.raises(ValueError):
            weighted_pick([], 0.5)

    def test_genera_solo_i_tipi_con_peso_positivo_e_dentro_i_confini(self):
        f = CollectibleFactory(create_seeded_random(5))
        field = f.create_field(world, spawn, {'ration': 1, 'scrap': 0, 'credits': 0})
        assert len(field) == spawn.collectible_count
        for c in field:
            assert c.kind == 'ration'
            assert abs(c.position.x) <= world.half_extent
            assert world.seabed_y < c.position.y < world.surface_y

    def test_id_univoci_e_definizione_corretta(self):
        f = CollectibleFactory(sequence_random(0.5))
        a = f.create('scrap', Vec3(0, -5, 0))
        b = f.create('credits', Vec3(0, -5, 0))
        assert b.id == a.id + 1
        assert b.definition is LOOT_TABLE['credits']

    def test_un_oggetto_raccolto_ricompare_dopo_l_intervallo(self):
        c = CollectibleFactory(sequence_random(0.5)).create('ration', Vec3(0, -5, 0))
        assert c.collect(10) is True
        assert c.collect(10) is False
        c.tick(9)
        assert not c.active
        c.tick(1)
        assert c.active
