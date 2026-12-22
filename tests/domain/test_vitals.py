import pytest

from abyssal_tide.config.game_config import DEFAULT_CONFIG
from abyssal_tide.domain.vitals.crew_vitals import CrewVitals
from tests.helpers import run_for

V = DEFAULT_CONFIG.vitals


def make() -> CrewVitals:
    return CrewVitals(V)


class TestCrewVitals:
    """CrewVitals — parametri vitali del collaudatore."""

    def test_parte_nutrito_sano_sereno_e_con_la_dispensa_piena(self):
        v = make()
        assert [v.food, v.health, v.stress] == [100, 100, 0]
        assert v.rations == V.base_ration_capacity
        assert v.scrap == V.starting_scrap
        assert v.morale == 100
        assert v.collapse is None

    def test_il_cibo_cala_nel_tempo(self):
        v = make()
        run_for(lambda dt: v.tick(dt), 10)
        assert v.food == pytest.approx(100 - V.food_drain_per_sec * 10)

    def test_lo_stress_da_isolamento_cresce_nel_tempo(self):
        v = make()
        run_for(lambda dt: v.tick(dt), 10)
        assert v.stress == pytest.approx(V.stress_base_per_sec * 10)

    def test_a_stomaco_vuoto_la_salute_cala_fino_al_collasso_vitale(self):
        v = make()
        v.food = 0
        run_for(lambda dt: v.tick(dt), 200)
        assert v.health == 0
        assert v.collapse == 'health'

    def test_lo_stress_al_100_e_un_collasso_mentale(self):
        v = make()
        v.add_stress(100)
        assert v.collapse == 'mental'

    def test_nutriti_e_sereni_la_salute_si_rigenera(self):
        v = make()
        v.health = 50
        run_for(lambda dt: v.tick(dt), 10)
        assert v.health == pytest.approx(50 + V.health_regen_per_sec * 10)

    def test_cambusa_mangiare_consuma_una_razione_e_riduce_lo_stress(self):
        v = make()
        v.food = 30
        v.stress = 20
        assert v.eat() == 'ok'
        assert v.food == 30 + V.ration_food
        assert v.stress == 20 - V.ration_stress_relief
        assert v.rations == V.base_ration_capacity - 1
        v.rations = 0
        assert v.eat() == 'empty'
        v.rations = 1
        v.food = 100
        assert v.eat() == 'full'

    def test_infermeria_e_svago_hanno_un_tempo_di_ricarica(self):
        v = make()
        v.health = 40
        v.stress = 60
        assert v.heal() == 'ok'
        assert v.health == 40 + V.medbay_heal
        assert v.heal() == 'cooldown'
        assert v.relax() == 'ok'
        assert v.stress == 60 - V.recreation_relief
        assert v.relax() == 'cooldown'
        run_for(lambda dt: v.tick(dt), V.recreation_cooldown_sec + 0.1)
        assert v.recreation_cooldown == 0

    def test_le_scorte_rispettano_la_capienza_della_dispensa(self):
        v = make()
        v.rations = 0
        assert v.add_rations(10) == V.base_ration_capacity
        assert v.rations == V.base_ration_capacity
        assert v.use_scrap() is True
        assert v.use_scrap() is False

    def test_refill_ripristina_tutto(self):
        v = make()
        v.food = 1
        v.health = 1
        v.stress = 99
        v.refill()
        assert [v.food, v.health, v.stress] == [100, 100, 0]
