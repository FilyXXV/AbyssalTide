from unittest.mock import Mock

import pytest

from abyssal_tide.core.game_loop import GameLoop


def make(fixed_dt=1 / 60, max_frame=0.25):
    cb = Mock()
    loop = GameLoop(cb, fixed_dt, max_frame)
    return loop, cb


class TestGameLoop:
    """GameLoop (passo fisso con accumulatore)."""

    def test_esegue_un_numero_di_update_proporzionale_al_tempo_trascorso(self):
        loop, cb = make()
        assert loop.advance(0.1) == 6  # 100 ms a 60 Hz
        assert cb.update.call_count == 6
        cb.update.assert_called_with(1 / 60)

    def test_accumula_i_residui_tra_frame(self):
        loop, _ = make(0.01)
        assert loop.advance(0.015) == 1
        assert loop.advance(0.005) == 1  # 0.005 residuo + 0.005 = 1 passo

    def test_render_riceve_alpha_uguale_alla_frazione_di_passo_residua(self):
        loop, cb = make(0.01)
        loop.advance(0.025)
        alpha = cb.render.call_args_list[0].args[0]
        assert alpha == pytest.approx(0.5, abs=1e-5)

    def test_limita_i_frame_troppo_lunghi(self):
        loop, _ = make(1 / 60, 0.25)
        assert loop.advance(5) == 15  # 0.25 s limitati

    def test_ignora_delta_negativi(self):
        loop, cb = make()
        loop.advance(-1)
        cb.update.assert_not_called()

    def test_start_stop_pilotano_l_esecuzione_dei_frame(self):
        loop, cb = make(0.01)
        assert loop.on_frame(0.05) == 0  # fermo: il frame viene ignorato
        loop.start()
        assert loop.running
        assert loop.on_frame(0.05) == 5
        loop.stop()
        assert not loop.running
        assert loop.on_frame(0.05) == 0
        assert cb.update.call_count == 5

    def test_rifiuta_parametri_non_validi(self):
        with pytest.raises(ValueError):
            GameLoop(Mock(), 0)
        with pytest.raises(ValueError):
            GameLoop(Mock(), 0.1, 0.05)
