"""EventBus: il pattern Observer.

Chi genera un evento (per esempio GameSession quando si raccoglie un oggetto) chiama ``emit``.
Chi è interessato (l'HUD, il salvataggio...) si iscrive con ``on``.
Così la logica del gioco non deve conoscere chi la osserva.
"""


class EventBus:
    def __init__(self):
        # nome dell'evento -> lista delle funzioni da chiamare
        self.listeners = {}

    def on(self, event, listener):
        """Iscrive ``listener`` all'evento. Restituisce una funzione che annulla l'iscrizione."""
        self.listeners.setdefault(event, []).append(listener)
        return lambda: self.off(event, listener)

    def once(self, event, listener):
        """Come ``on``, ma il listener viene chiamato una sola volta."""
        def wrapper(payload):
            self.off(event, wrapper)
            listener(payload)
        return self.on(event, wrapper)

    def off(self, event, listener):
        if listener in self.listeners.get(event, []):
            self.listeners[event].remove(listener)

    def emit(self, event, payload=None):
        # si scorre una copia della lista: un listener può disiscriversi mentre viene chiamato
        for listener in list(self.listeners.get(event, [])):
            listener(payload)

    def listener_count(self, event):
        return len(self.listeners.get(event, []))

    def clear(self):
        self.listeners.clear()
