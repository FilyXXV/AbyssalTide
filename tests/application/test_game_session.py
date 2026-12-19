import pytest

from abyssal_tide.application.game_session import GameSession
from abyssal_tide.core.state_machine import IllegalTransitionError
from abyssal_tide.domain.game.game_states import PAUSED, PLAYING, RUN_OVER, TITLE
from abyssal_tide.domain.physics.submarine_body import NO_INPUT, ControlInput
from abyssal_tide.domain.submarine.submarine_states import DIVING, SURFACED
from tests.helpers import run_for

DOWN = ControlInput(0, 0, -1)
FORWARD = ControlInput(1, 0, 0)


def playing():
    s = GameSession()
    s.start()
    return s


def record(session, name):
    got = []
    session.events.on(name, got.append)
    return got


class TestFlussoDiGioco:
    """Schermata iniziale, partita, pausa (US-16), fine partita."""

    def test_parte_dalla_schermata_iniziale(self):
        s = GameSession()
        assert s.state == TITLE
        assert s.run_number == 1

    def test_start_avvia_la_partita(self):
        s = GameSession()
        started = record(s, 'run:started')
        s.start()
        assert s.state == PLAYING
        assert started == [{'run': 1}]

    def test_start_fuori_dal_titolo_e_vietato(self):
        s = playing()
        with pytest.raises(IllegalTransitionError):
            s.start()

    def test_pausa_e_ripresa(self):
        s = playing()
        s.toggle_pause()
        assert s.state == PAUSED
        s.toggle_pause()
        assert s.state == PLAYING

    def test_in_pausa_il_gioco_e_fermo(self):
        s = playing()
        s.toggle_pause()
        z = s.submarine.body.position.z
        run_for(lambda dt: s.update(dt, FORWARD), 2)
        assert s.submarine.body.position.z == z
        assert s.run_seconds == 0

    def test_la_pausa_dal_titolo_non_fa_niente(self):
        s = GameSession()
        s.toggle_pause()
        assert s.state == TITLE

    def test_new_run_funziona_solo_a_fine_partita(self):
        s = playing()
        s.new_run()
        assert s.run_number == 1


class TestMovimento:
    """US-01 — il sottomarino si muove."""

    def test_avanti_sposta_il_sottomarino(self):
        s = playing()
        run_for(lambda dt: s.update(dt, FORWARD), 1)
        assert s.submarine.body.position.z < 20

    def test_scendere_aumenta_la_profondita(self):
        s = playing()
        changes = record(s, 'submarine:stateChanged')
        run_for(lambda dt: s.update(dt, DOWN), 3)
        assert s.depth_m > 5
        assert s.submarine.state == DIVING
        assert changes == [{'from': SURFACED, 'to': DIVING}]


class TestOssigeno:
    """US-02 — ossigeno."""

    def test_in_superficie_non_cala(self):
        s = playing()
        run_for(lambda dt: s.update(dt, NO_INPUT), 5)
        assert s.oxygen.level == s.oxygen.capacity

    def test_in_immersione_cala(self):
        s = playing()
        run_for(lambda dt: s.update(dt, DOWN), 5)
        assert s.oxygen.level < s.oxygen.capacity

    def test_in_superficie_si_ricarica(self):
        s = playing()
        s.oxygen.set(50)
        run_for(lambda dt: s.update(dt, NO_INPUT), 1)
        assert s.oxygen.level > 50

    def test_pubblica_il_livello(self):
        s = playing()
        changed = record(s, 'oxygen:changed')
        s.update(1 / 60, NO_INPUT)
        assert changed[-1]['ratio'] == 1
        assert changed[-1]['low'] is False

    def test_avviso_basso_una_sola_volta(self):
        s = playing()
        low = record(s, 'oxygen:low')
        run_for(lambda dt: s.update(dt, DOWN), 2)
        s.oxygen.set(20)
        run_for(lambda dt: s.update(dt, DOWN), 1)
        assert len(low) == 1

    def test_a_zero_la_partita_finisce(self):
        s = playing()
        failed = record(s, 'run:failed')
        run_for(lambda dt: s.update(dt, DOWN), 2)
        s.oxygen.set(0.001)
        s.update(1 / 60, DOWN)
        assert s.state == RUN_OVER
        assert failed[0]['reason'] == 'oxygen'
        assert failed[0]['run'] == 1

    def test_nuova_partita_dopo_la_fine(self):
        s = playing()
        run_for(lambda dt: s.update(dt, DOWN), 2)
        s.oxygen.set(0)
        s.update(1 / 60, DOWN)
        s.new_run()
        assert s.state == PLAYING
        assert s.run_number == 2
        assert s.oxygen.level == s.oxygen.capacity
        assert s.submarine.state == SURFACED
