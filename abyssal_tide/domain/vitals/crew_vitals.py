"""Parametri vitali del collaudatore.

- Cibo: cala col tempo; si recupera mangiando le razioni in Cambusa.
- Salute: cala con la fame o con lo stress altissimo; si rigenera se si è nutriti e tranquilli.
- Stress da isolamento: cresce col tempo passato da soli in fondo al mare.

Se la salute arriva a 0 o lo stress a 100 il collaudatore crolla e la run finisce.
I metodi delle postazioni restituiscono una stringa: 'ok', 'cooldown', 'empty' o 'full'.
"""


def limit(value, maximum):
    """Tiene ``value`` tra 0 e ``maximum``."""
    return min(maximum, max(0.0, value))


class CrewVitals:
    def __init__(self, config):
        self.config = config
        ration_capacity = config.base_ration_capacity
        self.food = config.max_food
        self.health = config.max_health
        self.stress = 0.0
        self.ration_capacity = ration_capacity
        self.rations = ration_capacity
        self.scrap = config.starting_scrap  # rottami per riparare lo scafo
        self.medbay_cooldown = 0.0          # secondi prima di poter usare di nuovo l'infermeria
        self.recreation_cooldown = 0.0      # secondi prima di poter usare di nuovo lo svago

    @property
    def morale(self):
        """Felicità: il contrario dello stress."""
        return 100 - self.stress

    @property
    def collapse(self):
        """Motivo del crollo ('health' o 'mental'), oppure None se il collaudatore sta bene."""
        if self.health <= 0:
            return 'health'
        if self.stress >= 100:
            return 'mental'
        return None

    def tick(self, dt):
        """Fa passare ``dt`` secondi."""
        if dt <= 0:
            return
        c = self.config
        self.medbay_cooldown = max(0.0, self.medbay_cooldown - dt)
        self.recreation_cooldown = max(0.0, self.recreation_cooldown - dt)

        self.food = limit(self.food - c.food_drain_per_sec * dt, c.max_food)
        self.stress = limit(self.stress + c.stress_base_per_sec * dt, 100)

        health_change = 0.0
        if self.food <= 0:
            health_change -= c.starvation_damage_per_sec
        if self.stress >= c.stress_critical_threshold:
            health_change -= c.stress_damage_per_sec
        if health_change == 0 and self.food > 30 and self.stress < 60:
            health_change += c.health_regen_per_sec
        self.health = limit(self.health + health_change * dt, c.max_health)

    def eat(self):
        """Cambusa: mangia una razione."""
        if self.rations <= 0:
            return 'empty'
        if self.food >= self.config.max_food:
            return 'full'
        self.rations -= 1
        self.food = limit(self.food + self.config.ration_food, self.config.max_food)
        self.stress = limit(self.stress - self.config.ration_stress_relief, 100)
        return 'ok'

    def heal(self):
        """Infermeria: cura veloce, poi bisogna aspettare la ricarica."""
        if self.medbay_cooldown > 0:
            return 'cooldown'
        if self.health >= self.config.max_health:
            return 'full'
        self.health = limit(self.health + self.config.medbay_heal, self.config.max_health)
        self.medbay_cooldown = self.config.medbay_cooldown_sec
        return 'ok'

    def relax(self):
        """Postazione Svago: abbassa lo stress."""
        if self.recreation_cooldown > 0:
            return 'cooldown'
        if self.stress <= 0:
            return 'full'
        self.stress = limit(self.stress - self.config.recreation_relief, 100)
        self.recreation_cooldown = self.config.recreation_cooldown_sec
        return 'ok'

    def use_scrap(self):
        """Usa un rottame (per una riparazione). False se non ce ne sono."""
        if self.scrap <= 0:
            return False
        self.scrap -= 1
        return True

    def add_rations(self, n):
        """Aggiunge razioni senza superare la capienza; restituisce quante ne sono entrate."""
        before = self.rations
        self.rations = min(self.ration_capacity, self.rations + max(0, n))
        return self.rations - before

    def add_scrap(self, n):
        self.scrap += max(0, n)

    def suffocate(self, dt, damage_per_sec):
        """Senza ossigeno la salute crolla."""
        if dt > 0:
            self.health = limit(self.health - damage_per_sec * dt, self.config.max_health)

    def add_stress(self, n):
        self.stress = limit(self.stress + n, 100)

    def refill(self):
        """Tutto al massimo (nuova run o dashboard)."""
        self.food = self.config.max_food
        self.health = self.config.max_health
        self.stress = 0.0
        self.rations = self.ration_capacity
        self.medbay_cooldown = 0.0
        self.recreation_cooldown = 0.0
