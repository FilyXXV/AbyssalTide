from unittest.mock import Mock

from abyssal_tide.core.event_bus import EventBus


class TestEventBus:
    """EventBus (Observer)."""

    def test_notifica_tutti_i_listener_registrati_con_il_payload(self):
        bus = EventBus()
        a, b = Mock(), Mock()
        bus.on('ping', a)
        bus.on('ping', b)
        bus.emit('ping', {'n': 1})
        a.assert_called_with({'n': 1})
        b.assert_called_once()

    def test_non_notifica_listener_di_altri_eventi(self):
        bus = EventBus()
        spy = Mock()
        bus.on('pong', spy)
        bus.emit('ping', {'n': 1})
        spy.assert_not_called()

    def test_la_funzione_restituita_da_on_annulla_la_sottoscrizione(self):
        bus = EventBus()
        spy = Mock()
        off = bus.on('ping', spy)
        off()
        bus.emit('ping', {'n': 2})
        spy.assert_not_called()
        assert bus.listener_count('ping') == 0

    def test_once_riceve_una_sola_notifica(self):
        bus = EventBus()
        spy = Mock()
        bus.once('pong', spy)
        bus.emit('pong', 'a')
        bus.emit('pong', 'b')
        assert spy.call_count == 1
        spy.assert_called_with('a')

    def test_un_listener_che_si_disiscrive_durante_emit_non_altera_la_notifica_corrente(self):
        bus = EventBus()
        second = Mock()
        off = bus.on('ping', lambda _: off())
        bus.on('ping', second)
        bus.emit('ping', {'n': 3})
        second.assert_called_once()

    def test_clear_rimuove_tutti_i_listener(self):
        bus = EventBus()
        bus.on('ping', Mock())
        bus.clear()
        assert bus.listener_count('ping') == 0

    def test_off_rimuove_un_listener_specifico(self):
        bus = EventBus()
        spy = Mock()
        bus.on('ping', spy)
        bus.off('ping', spy)
        bus.off('altro', spy)  # evento sconosciuto: nessun errore
        bus.emit('ping', 1)
        spy.assert_not_called()
