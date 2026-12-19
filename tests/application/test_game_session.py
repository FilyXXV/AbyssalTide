from unittest.mock import Mock

import pytest

from abyssal_tide.application.game_session import GameSession
from abyssal_tide.core.state_machine import IllegalTransitionError
from abyssal_tide.domain.math.vec3 import Vec3
from abyssal_tide.domain.physics.submarine_body import NO_INPUT, ControlInput
from tests.helpers import run_for, test_config

DOWN = ControlInput(0, 0, -1)


def playing(config=None) -> GameSession:
    s = GameSession(config or test_config())
    s.start()
    return s


class TestCicloRoguelike:
    """GameSession — ciclo roguelike."""

    def test_parte_dal_titolo_con_la_run_1_in_superficie(self):
        s = GameSession(test_config())
        assert s.state == 'TITLE'
        assert s.run_number == 1
        assert s.zone.index == 1
        assert s.submarine.state == 'SURFACED'
        s.start()
        with pytest.raises(IllegalTransitionError):
            s.start()

    def test_collasso_strutturale_chiude_la_partita(self):
        s = playing()
        failed = Mock()
        s.events.on('run:failed', failed)
        run_for(lambda dt: s.update(dt, DOWN), 2)
        s.submarine.hull.damage(1e6)
        s.update(1 / 60, NO_INPUT)
        assert s.state == 'RUN_OVER'
        e = failed.call_args.args[0]
        assert (e['reason'], e['run']) == ('structural', 1)

    def test_nuova_partita_si_riparte_da_capo(self):
        s = playing()
        s.oxygen.set(10)
        s.fail_run('oxygen')
        s.new_run()
        assert s.state == 'PLAYING'
        assert s.run_number == 2
        assert s.oxygen.level == s.oxygen.capacity

    def test_sotto_la_profondita_sicura_la_pressione_schiaccia_lo_scafo(self):
        s = playing()
        danger = Mock()
        s.events.on('pressure:danger', danger)
        safe = s.config.hull.safe_depth
        s.submarine.body.teleport(Vec3(0, -(safe - 5), 30))
        run_for(lambda dt: s.update(dt, NO_INPUT), 1)
        assert s.submarine.hull.current == s.submarine.hull.max
        s.submarine.body.teleport(Vec3(0, -(safe + 30), 30))
        s.update(1 / 60, NO_INPUT)
        assert danger.call_args.args[0]['active'] is True
        run_for(lambda dt: s.update(dt, NO_INPUT), 30)
        assert s.state == 'RUN_OVER'
        assert s.failure == 'pressure'


class TestTempo:
    """GameSession — tempo."""

    def test_in_superficie_al_faro_l_ossigeno_si_ricarica(self):
        s = playing()
        s.oxygen.set(20)
        run_for(lambda dt: s.update(dt, NO_INPUT), 2)
        assert s.oxygen.level > 70

    def test_a_ossigeno_esaurito_la_partita_finisce(self):
        s = playing()
        s.submarine.body.teleport(Vec3(0, -40, 30))
        s.oxygen.set(0)
        s.update(1 / 60, NO_INPUT)
        assert s.state == 'RUN_OVER'
        assert s.failure == 'oxygen'
