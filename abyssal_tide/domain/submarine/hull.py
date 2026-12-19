class Hull:
    """Integrità dello scafo (i "punti vita" del sottomarino). Resta sempre tra 0 e max."""

    def __init__(self, max_hull):
        if not max_hull > 0:
            raise ValueError('max deve essere > 0')
        self.max = float(max_hull)
        self.current = float(max_hull)

    @property
    def ratio(self):
        return self.current / self.max

    @property
    def is_destroyed(self):
        return self.current <= 0

    def damage(self, amount):
        """Toglie punti allo scafo; restituisce il danno davvero subito."""
        if amount <= 0 or self.is_destroyed:
            return 0.0
        applied = min(self.current, amount)
        self.current -= applied
        return applied

    def repair(self, amount):
        """Ripara lo scafo; restituisce i punti davvero riparati."""
        if amount <= 0:
            return 0.0
        applied = min(self.max - self.current, amount)
        self.current += applied
        return applied

    def reset(self):
        self.current = self.max
