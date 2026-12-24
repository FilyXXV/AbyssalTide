from unittest.mock import Mock

import pytest

from abyssal_tide.application.game_session import GameSession
from abyssal_tide.core.rng import create_seeded_random
from abyssal_tide.core.state_machine import IllegalTransitionError
from abyssal_tide.domain.collectibles.collectible_factory import CollectibleFactory
from abyssal_tide.domain.economy.wallet import Wallet
from abyssal_tide.domain.math.vec3 import Vec3
from abyssal_tide.domain.physics.submarine_body import NO_INPUT, ControlInput
from tests.helpers import run_for, test_config

DOWN = ControlInput(0, 0, -1)


def career(credits=100_000) -> dict:
    """Crediti con cui far partire una sessione di prova."""
    return {'credits': credits}


def playing(data: dict | None = None, config=None) -> GameSession:
    s = GameSession(config or test_config(), create_seeded_random(1))
    if data:
        prepare(s, data)
    s.start()
    return s


def prepare(s: GameSession, data: dict) -> None:
    s.wallet = Wallet(data['credits'])


def place_loot(s: GameSession, kind: str, y: float = -15):
    p = s.submarine.body.position
    item = CollectibleFactory(create_seeded_random(2)).create(kind, Vec3(p.x, y, p.z))
    s.collectibles.append(item)
    return item


class TestCicloRoguelike:
    """GameSession — ciclo roguelike."""

    def test_parte_dal_titolo_con_la_run_1_in_superficie(self):
        s = GameSession(test_config(), create_seeded_random(1))
        assert s.state == 'TITLE'
        assert s.run_number == 1
        assert s.zone.index == 1
        assert s.submarine.state == 'SURFACED'
        s.start()
        with pytest.raises(IllegalTransitionError):
            s.start()

    def test_collasso_strutturale_la_capsula_chiude_la_run_e_i_crediti_restano(self):
        s = playing(career(credits=120))
        failed = Mock()
        s.events.on('run:failed', failed)
        run_for(lambda dt: s.update(dt, DOWN), 2)
        s.submarine.hull.damage(1e6)
        s.update(1 / 60, NO_INPUT)
        assert s.state == 'RUN_OVER'
        assert s.submarine.is_ejected
        summary = failed.call_args.args[0]
        assert (summary.outcome, summary.run) == ('structural', 1)
        assert s.wallet.credits == 120

    def test_nuova_run_si_riparte_con_i_crediti(self):
        s = playing(career(credits=500))
        s.fail_run('mental')
        s.new_run()
        assert s.state == 'PLAYING'
        assert s.run_number == 2
        assert s.wallet.credits == 500
        assert s.vitals.stress == 0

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
        assert s.last_run_summary.outcome == 'pressure'

    def test_collasso_vitale_per_fame(self):
        s = playing()
        s.vitals.food = 0
        s.vitals.health = 0.5
        run_for(lambda dt: s.update(dt, NO_INPUT), 2)
        assert s.state == 'RUN_OVER'
        assert s.last_run_summary.outcome == 'health'

    def test_collasso_vitale_per_stress_da_isolamento(self):
        s = playing()
        s.vitals.stress = 99.99
        run_for(lambda dt: s.update(dt, NO_INPUT), 1)
        assert s.last_run_summary.outcome == 'mental'

class TestFaseEsterna:
    """GameSession — fase esterna."""

    def test_la_raccolta_fornisce_razioni_rottami_e_crediti(self):
        s = playing()
        s.vitals.rations = 0
        place_loot(s, 'ration', -10)
        place_loot(s, 'scrap', -14)
        place_loot(s, 'credits', -18)
        credits = s.wallet.credits
        run_for(lambda dt: s.update(dt, DOWN), 4)
        assert s.vitals.rations == 1
        assert s.vitals.scrap == 2
        assert s.wallet.credits - credits == 12

class TestTempo:
    """GameSession — tempo."""

    def test_in_superficie_al_faro_l_ossigeno_si_ricarica(self):
        s = playing()
        s.oxygen.set(20)
        run_for(lambda dt: s.update(dt, NO_INPUT), 2)
        assert s.oxygen.level > 70

    def test_a_ossigeno_esaurito_si_muore_per_asfissia(self):
        s = playing()
        s.submarine.body.teleport(Vec3(0, -40, 30))
        s.oxygen.set(0)
        run_for(lambda dt: s.update(dt, NO_INPUT), 15)
        assert s.state == 'RUN_OVER'
        assert s.last_run_summary.outcome == 'oxygen'

    def test_dentro_il_sottomarino_il_mondo_esterno_e_fermo_ma_il_cibo_cala(self):
        s = playing()
        run_for(lambda dt: s.update(dt, DOWN), 2)
        s.toggle_interior()
        y = s.submarine.body.position.y
        food = s.vitals.food
        run_for(lambda dt: s.update(dt, ControlInput(1, 0, -1)), 3)
        assert s.submarine.body.position.y == y
        assert s.vitals.food < food


class TestFaseInterna:
    """GameSession — fase interna (terminali di gestione)."""

    def test_cambusa_infermeria_svago_e_banco_riparazioni(self):
        s = playing()
        s.toggle_interior()
        s.vitals.food = 20
        assert s.use_station('galley') == 'ok'
        s.vitals.health = 40
        assert s.use_station('medbay') == 'ok'
        assert s.use_station('medbay') == 'cooldown'
        s.vitals.stress = 50
        assert s.use_station('recreation') == 'ok'
        assert s.use_station('repair') == 'full'
        s.submarine.hull.damage(40)
        assert s.use_station('repair') == 'ok'
        assert s.use_station('repair') == 'empty'
        s.toggle_interior()
        assert s.use_station('galley') == 'not-allowed'
