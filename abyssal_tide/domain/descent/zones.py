"""Zone dell'oceano di Gliese 1214 b (data-driven).

Ogni zona descrive un pezzo di oceano: profondità e colori.
Per ora c'è una sola zona, le Acque Superficiali sotto il Faro di collaudo.
"""
import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ZonePalette:
    """Colori della zona (in esadecimale, es. 0x1F7FA6)."""
    shallow: int
    deep: int
    seabed: int
    glow: int


@dataclass(frozen=True)
class ZoneDefinition:
    index: int
    name: str
    description: str
    start_km: float       # profondità reale (km) all'inizio della zona
    end_km: float         # ... e alla fine
    palette: ZonePalette = field(hash=False)


ZONES = (
    ZoneDefinition(
        1, 'Acque Superficiali',
        'Un oceano caldo e denso sotto un cielo viola. Il Faro di collaudo galleggia in superficie.',
        0, 0.11,
        ZonePalette(0x1F7FA6, 0x0A2F4A, 0x3A6B6A, 0x5CFFD8)),
)


def real_depth_km(zone, depth_ratio):
    """Profondità "vera" in km: il volume di gioco (0..1) viene mappato sull'intervallo della zona."""
    r = min(1.0, max(0.0, depth_ratio))
    return zone.start_km + (zone.end_km - zone.start_km) * r


def js_round(x):
    """Arrotonda come Math.round di JavaScript (0.5 va sempre in su)."""
    return math.floor(x + 0.5)


def group_thousands(n):
    """Separatore delle migliaia all'italiana, anche per i numeri a 4 cifre (1.234)."""
    return f'{js_round(n):,}'.replace(',', '.')


def format_depth(km):
    """"650 m" sotto il chilometro, "1.234 km" oltre."""
    if km < 1:
        return f'{js_round(km * 1000)} m'
    return f'{group_thousands(km)} km'
