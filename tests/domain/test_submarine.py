import math
from unittest.mock import Mock

import pytest

from abyssal_tide.config.game_config import DEFAULT_CONFIG
from abyssal_tide.core.state_machine import IllegalTransitionError
from abyssal_tide.domain.economy.wallet import Wallet
from abyssal_tide.domain.math.vec3 import Vec3
from abyssal_tide.domain.physics.submarine_body import NO_INPUT, ControlInput
from abyssal_tide.domain.submarine.hull import Hull
from abyssal_tide.domain.submarine.submarine import Submarine
from tests.helpers import run_for

cfg = DEFAULT_CONFIG.submarine
world = DEFAULT_CONFIG.world
HULL = DEFAULT_CONFIG.hull
DOWN = ControlInput(0, 0, -1)
UP = ControlInput(0, 0, 1)


def make(y: float = 0):
    on_surfaced, on_state_changed = Mock(), Mock()
    sub = Submarine(cfg, world, HULL, Vec3(0, y, 0), on_surfaced, on_state_changed)
    return sub, on_surfaced, on_state_changed


class TestSubmarineMacchinaAStati:
    def test_parte_in_surfaced_se_in_superficie_diving_altrimenti(self):
        assert make(0)[0].state == 'SURFACED'
        assert make(-40)[0].state == 'DIVING'

    def test_immersione_ed_emersione_notificano_i_cambi_di_stato(self):
        sub, on_surfaced, on_state_changed = make(0)
        run_for(lambda dt: sub.update(DOWN, dt), 2)
        assert sub.is_diving
        run_for(lambda dt: sub.update(UP, dt), 4)
        assert sub.state == 'SURFACED'
        on_surfaced.assert_called_once()
        on_state_changed.assert_called_with('DIVING', 'SURFACED')

    def test_al_faro_lo_scafo_si_ripara_lentamente(self):
        sub, *_ = make(0)
        sub.hull.damage(30)
        run_for(lambda dt: sub.update(NO_INPUT, dt), 2)
        assert sub.hull.current == pytest.approx(70 + HULL.surface_repair_per_sec * 2, abs=0.5)

    def test_eject_lancia_la_capsula_stato_terminale_comandi_ignorati(self):
        sub, *_ = make(-30)
        sub.eject()
        assert sub.is_ejected
        y = sub.body.position.y
        run_for(lambda dt: sub.update(DOWN, dt), 1)
        assert sub.body.position.y == y
        sub.eject()  # idempotente
        with pytest.raises(IllegalTransitionError):
            sub.fsm.transition('DIVING')

    def test_danno_e_riparazione_restano_nei_limiti(self):
        h = Hull(100)
        assert h.damage(30) == 30
        assert h.repair(50) == 30
        assert h.damage(500) == 100
        assert h.is_destroyed
        h.reset()
        assert h.current == 100


class TestWallet:
    def test_i_crediti_non_vanno_mai_in_negativo(self):
        w = Wallet(50)
        assert w.spend(80) is False
        assert w.credits == 50
        assert w.spend(50) is True
        with pytest.raises(ValueError):
            w.earn(-1)
        with pytest.raises(ValueError):
            Wallet(math.nan)
