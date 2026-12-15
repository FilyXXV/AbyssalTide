from abyssal_tide.config.game_config import DEFAULT_CONFIG
from abyssal_tide.domain.math.vec3 import Vec3
from abyssal_tide.domain.physics.submarine_body import ControlInput
from abyssal_tide.domain.submarine.submarine import Submarine
from abyssal_tide.domain.submarine.submarine_states import DIVING, SURFACED
from tests.helpers import run_for

DOWN = ControlInput(0, 0, -1)
UP = ControlInput(0, 0, 1)


def make(y=0.0, changes=None):
    cb = (lambda a, b: changes.append((a, b))) if changes is not None else None
    return Submarine(DEFAULT_CONFIG.submarine, DEFAULT_CONFIG.world, Vec3(0, y, 0), cb)


class TestSubmarineStates:
    """Pattern State: in superficie / in immersione."""

    def test_parte_in_superficie(self):
        assert make().state == SURFACED
        assert not make().is_diving

    def test_parte_in_immersione_se_creato_in_profondita(self):
        assert make(-30).state == DIVING

    def test_scendendo_passa_in_immersione(self):
        changes = []
        sub = make(changes=changes)
        run_for(lambda dt: sub.update(DOWN, dt), 2)
        assert sub.is_diving
        assert changes == [(SURFACED, DIVING)]

    def test_risalendo_torna_in_superficie(self):
        sub = make(-10)
        run_for(lambda dt: sub.update(UP, dt), 5)
        assert sub.state == SURFACED

    def test_senza_callback_non_si_rompe(self):
        sub = make()
        run_for(lambda dt: sub.update(DOWN, dt), 2)
        assert sub.is_diving
