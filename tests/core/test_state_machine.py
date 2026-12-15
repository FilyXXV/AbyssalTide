from unittest.mock import Mock

import pytest

from abyssal_tide.core.state_machine import IllegalTransitionError, SimpleState, State, StateMachine


class Ctx:
    def __init__(self, go_to_b: bool = False) -> None:
        self.log: list[str] = []
        self.go_to_b = go_to_b


class A(State):
    name = 'A'

    def enter(self, ctx, previous):
        ctx.log.append(f'enter A from {previous}')

    def exit(self, ctx, to):
        ctx.log.append(f'exit A to {to}')

    def update(self, ctx, dt):
        return 'B' if ctx.go_to_b else None


class B(State):
    name = 'B'

    def enter(self, ctx, previous):
        ctx.log.append(f'enter B from {previous}')


STATES = {'A': A(), 'B': B(), 'C': SimpleState('C')}
TRANSITIONS = {'A': ('B',), 'B': ('A', 'C'), 'C': ()}


class TestStateMachine:
    """StateMachine (State Pattern)."""

    def test_invoca_enter_dello_stato_iniziale_con_from_none(self):
        ctx = Ctx()
        fsm = StateMachine(ctx, STATES, TRANSITIONS, 'A')
        assert fsm.state == 'A'
        assert ctx.log == ['enter A from None']

    def test_una_transizione_lecita_esegue_exit_enter_on_change(self):
        ctx = Ctx()
        on_change = Mock()
        fsm = StateMachine(ctx, STATES, TRANSITIONS, 'A', on_change)
        fsm.transition('B')
        assert ctx.log == ['enter A from None', 'exit A to B', 'enter B from A']
        on_change.assert_called_with('A', 'B')

    def test_update_applica_la_transizione_richiesta_dallo_stato(self):
        fsm = StateMachine(Ctx(go_to_b=True), STATES, TRANSITIONS, 'A')
        fsm.update(0.016)
        assert fsm.is_('B')

    def test_una_transizione_non_prevista_solleva_illegal_transition_error(self):
        fsm = StateMachine(Ctx(), STATES, TRANSITIONS, 'A')
        assert not fsm.can_transition('C')
        with pytest.raises(IllegalTransitionError):
            fsm.transition('C')
        assert fsm.state == 'A'

    def test_transition_verso_lo_stato_corrente_e_un_no_op(self):
        on_change = Mock()
        fsm = StateMachine(Ctx(), STATES, TRANSITIONS, 'A', on_change)
        fsm.transition('A')
        on_change.assert_not_called()
