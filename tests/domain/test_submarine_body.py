import math

import pytest

from abyssal_tide.config.game_config import DEFAULT_CONFIG
from abyssal_tide.domain.math.vec3 import Vec3, wrap_angle
from abyssal_tide.domain.physics.submarine_body import NO_INPUT, ControlInput, SubmarineBody
from tests.helpers import run_for

cfg = DEFAULT_CONFIG.submarine
world = DEFAULT_CONFIG.world


def make(y: float = -50) -> SubmarineBody:
    return SubmarineBody(cfg, world, Vec3(0, y, 0))


class TestSubmarineBody:
    """SubmarineBody — movimento e fisica base."""

    def test_con_heading_0_la_spinta_in_avanti_muove_verso_meno_z(self):
        b = make()
        run_for(lambda dt: b.step(ControlInput(1, 0, 0), dt), 1)
        assert b.position.z < 0
        assert abs(b.position.x) < 1e-9

    def test_la_velocita_orizzontale_non_supera_il_massimo(self):
        b = make()
        run_for(lambda dt: b.step(ControlInput(1, 0, 0), dt), 30)
        assert math.hypot(b.velocity.x, b.velocity.z) <= cfg.max_horizontal_speed + 1e-9

    def test_senza_comandi_l_attrito_dell_acqua_ferma_il_sottomarino(self):
        b = make()
        run_for(lambda dt: b.step(ControlInput(1, 0, 0), dt), 3)
        run_for(lambda dt: b.step(NO_INPUT, dt), 10)
        assert b.speed < 0.01

    def test_l_attrito_e_indipendente_dal_passo_di_integrazione(self):
        a, b = make(), make()
        a.velocity.x = b.velocity.x = 10
        run_for(lambda dt: a.step(NO_INPUT, dt), 1, 1 / 30)
        run_for(lambda dt: b.step(NO_INPUT, dt), 1, 1 / 120)
        assert a.velocity.x == pytest.approx(b.velocity.x, abs=1e-6)

    def test_virata_a_sinistra_aumenta_la_rotta_e_l_angolo_resta_in_range(self):
        b = make()
        b.step(ControlInput(0, 1, 0), 0.5)
        assert b.heading == pytest.approx(cfg.turn_rate * 0.5)
        run_for(lambda dt: b.step(ControlInput(0, 1, 0), dt), 10)
        assert -math.pi < b.heading <= math.pi
        assert wrap_angle(3 * math.pi) == pytest.approx(math.pi)

    def test_non_puo_superare_la_superficie_ne_il_fondale(self):
        up = make(-2)
        run_for(lambda dt: up.step(ControlInput(0, 0, 1), dt), 5)
        assert up.position.y == world.surface_y
        assert up.depth == 0

        down = make(-100)
        run_for(lambda dt: down.step(ControlInput(0, 0, -1), dt), 10)
        assert down.position.y == world.seabed_y + cfg.radius
        assert down.depth_ratio <= 1

    def test_resta_entro_i_confini_orizzontali_del_mondo(self):
        b = make()
        run_for(lambda dt: b.step(ControlInput(1, 0, 0), dt), 60)
        assert b.position.z == pytest.approx(-(world.half_extent - cfg.radius))
        assert b.velocity.z == 0

    def test_gli_input_sono_saturati_e_i_nan_ignorati(self):
        a, b = make(), make()
        a.step(ControlInput(50, math.nan, 0), 0.1)
        b.step(ControlInput(1, 0, 0), 0.1)
        assert a.position == b.position

    def test_dt_non_positivo_non_modifica_lo_stato(self):
        b = make()
        b.step(ControlInput(1, 1, 1), 0)
        assert b.position == Vec3(0, -50, 0)
