class OxygenTank:
    """Riserva d'ossigeno del sottomarino (sempre tra 0 e capacity).

    Sott'acqua si consuma, in superficie si ricarica. Sotto la soglia ``low_threshold_ratio``
    è "bassa" (avviso al giocatore); a zero la partita finisce.
    """

    def __init__(self, capacity, drain_per_sec, low_threshold_ratio=0.25):
        if not capacity > 0:
            raise ValueError('capacity deve essere > 0')
        if drain_per_sec < 0:
            raise ValueError('drain_per_sec non può essere negativo')
        self.capacity = float(capacity)
        self.level = float(capacity)
        self.drain_per_sec = drain_per_sec
        self.low_threshold_ratio = low_threshold_ratio

    @property
    def ratio(self):
        return self.level / self.capacity

    @property
    def is_depleted(self):
        return self.level <= 0

    @property
    def is_low(self):
        return self.ratio <= self.low_threshold_ratio

    def drain(self, dt):
        """Consuma ossigeno per ``dt`` secondi; restituisce quanto ne è stato consumato."""
        if dt <= 0 or self.is_depleted:
            return 0.0
        amount = min(self.level, self.drain_per_sec * dt)
        self.level -= amount
        return amount

    def add(self, amount):
        """Aggiunge ossigeno; restituisce quanto ne è davvero entrato."""
        if amount <= 0:
            return 0.0
        added = min(self.capacity - self.level, amount)
        self.level += added
        return added

    def set(self, level):
        self.level = min(self.capacity, max(0.0, level))

    def refill(self):
        self.level = self.capacity
