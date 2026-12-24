from abyssal_tide.core.rng import create_seeded_random, math_random, random_range
from tests.helpers import sequence_random


class TestRandom:
    def test_lo_stesso_seme_produce_la_stessa_sequenza(self):
        a = create_seeded_random(123)
        b = create_seeded_random(123)
        assert [a.next() for _ in range(20)] == [b.next() for _ in range(20)]

    def test_semi_diversi_producono_sequenze_diverse(self):
        assert create_seeded_random(1).next() != create_seeded_random(2).next()

    def test_i_valori_sono_in_0_1(self):
        rng = create_seeded_random(7)
        for _ in range(10_000):
            v = rng.next()
            assert 0 <= v < 1
        assert 0 <= math_random.next() < 1

    def test_random_range_mappa_nell_intervallo_richiesto(self):
        assert random_range(sequence_random(0.5), 10, 20) == 15

    def test_stessa_sequenza_della_versione_web(self):
        """Mulberry32 identico alla versione TypeScript: stessi semi → stessi mondi."""
        rng = create_seeded_random(42)
        assert [rng.next() for _ in range(3)] == [0.6011037519201636, 0.44829055899754167, 0.8524657934904099]
