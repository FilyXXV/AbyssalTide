import pytest

from abyssal_tide.domain.vitals.oxygen_tank import OxygenTank


class TestOxygenTank:
    """US-02 — il serbatoio dell'ossigeno."""

    def test_parte_pieno(self):
        t = OxygenTank(100, 1)
        assert t.level == 100
        assert t.ratio == 1

    def test_si_consuma_nel_tempo(self):
        t = OxygenTank(100, 2)
        assert t.drain(5) == 10
        assert t.level == 90

    def test_non_scende_mai_sotto_zero(self):
        t = OxygenTank(10, 5)
        t.drain(100)
        assert t.level == 0
        assert t.is_depleted
        assert t.drain(1) == 0

    def test_la_ricarica_non_supera_la_capacita(self):
        t = OxygenTank(100, 1)
        t.set(95)
        assert t.add(20) == 5
        assert t.level == 100
        assert t.add(-3) == 0

    def test_e_basso_sotto_il_25_per_cento(self):
        t = OxygenTank(100, 1)
        t.set(26)
        assert not t.is_low
        t.set(25)
        assert t.is_low

    def test_set_e_refill(self):
        t = OxygenTank(100, 1)
        t.set(-5)
        assert t.level == 0
        t.refill()
        assert t.level == 100

    def test_dt_nullo_non_consuma(self):
        t = OxygenTank(100, 1)
        assert t.drain(0) == 0

    @pytest.mark.parametrize('capacity, drain', [(0, 1), (-1, 1), (10, -1)])
    def test_parametri_non_validi(self, capacity, drain):
        with pytest.raises(ValueError):
            OxygenTank(capacity, drain)
