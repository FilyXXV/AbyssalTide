from abyssal_tide.domain.physics.submarine_body import ControlInput
from abyssal_tide.infrastructure.input.control_mapping import DEFAULT_BINDINGS, GAME_ACTIONS, resolve_control_input


def resolve(*actions: str) -> ControlInput:
    return resolve_control_input(set(actions))


class TestResolveControlInput:
    def test_nessun_tasto_comandi_nulli(self):
        assert resolve() == ControlInput(0, 0, 0)

    def test_mappa_ogni_azione_sul_proprio_asse(self):
        assert resolve('thrustForward', 'turnLeft', 'descend') == ControlInput(1, 1, -1)
        assert resolve('thrustBackward', 'turnRight', 'ascend') == ControlInput(-1, -1, 1)

    def test_direzioni_opposte_si_annullano(self):
        assert resolve('turnLeft', 'turnRight').turn == 0

    def test_ogni_tasto_e_associato_a_un_azione_valida(self):
        assert set(DEFAULT_BINDINGS.values()) <= set(GAME_ACTIONS)
