import math


class Collectible:
    """Una risorsa da raccogliere nell'oceano.

    Tutte le risorse dello stesso tipo condividono la stessa LootDefinition (pattern Flyweight).
    Dopo essere stata raccolta, la risorsa ricompare dopo un po': il mondo non si svuota.
    """

    def __init__(self, cid, definition, position):
        self.id = cid
        self.definition = definition
        self.position = position
        self.active = True          # False mentre aspetta di ricomparire
        self.respawn_timer = None   # secondi alla ricomparsa (None = non ricompare)

    @property
    def kind(self):
        return self.definition.kind

    @property
    def radius(self):
        return self.definition.radius

    def collect(self, respawn_sec=math.inf):
        """Toglie la risorsa dal mondo. Restituisce False se era già stata raccolta."""
        if not self.active:
            return False
        self.active = False
        if math.isfinite(respawn_sec):
            self.respawn_timer = max(0.0, respawn_sec)
        else:
            self.respawn_timer = None
        return True

    def tick(self, dt):
        if self.respawn_timer is None:
            return
        self.respawn_timer -= dt
        if self.respawn_timer <= 0:
            self.respawn()

    def respawn(self):
        self.active = True
        self.respawn_timer = None
