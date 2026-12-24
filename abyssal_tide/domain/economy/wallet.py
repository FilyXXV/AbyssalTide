import math


def check_amount(n):
    """Un importo deve essere un numero finito e non negativo."""
    if not isinstance(n, (int, float)) or not math.isfinite(n) or n < 0:
        raise ValueError(f'Importo non valido: {n}')


class Wallet:
    """Crediti del collaudatore. Restano anche se la run fallisce. Il saldo non va mai sotto zero."""

    def __init__(self, credits=0):
        check_amount(credits)
        self.credits = credits

    def earn(self, amount):
        check_amount(amount)
        self.credits += amount

    def can_afford(self, cost):
        return self.credits >= cost

    def spend(self, cost):
        """Spende ``cost`` crediti. Restituisce False (e non cambia nulla) se non bastano."""
        check_amount(cost)
        if not self.can_afford(cost):
            return False
        self.credits -= cost
        return True
