from abyssal_tide.domain.descent.zones import ZONES, format_depth, real_depth_km


class TestZones:
    """Zones — l'oceano di Gliese 1214 b."""

    def test_la_zona_1_parte_dalla_superficie(self):
        z = ZONES[0]
        assert z.index == 1
        assert z.start_km == 0
        assert z.end_km > z.start_km

    def test_real_depth_km_interpola_nella_zona(self):
        z = ZONES[0]
        assert real_depth_km(z, 0) == z.start_km
        assert real_depth_km(z, 1) == z.end_km
        assert real_depth_km(z, 0.5) == (z.start_km + z.end_km) / 2

    def test_format_depth_usa_i_metri_sotto_il_chilometro(self):
        assert format_depth(0.65) == '650 m'
        assert format_depth(1234) == '1.234 km'
        assert format_depth(10500) == '10.500 km'
