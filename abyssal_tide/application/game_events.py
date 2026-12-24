"""Catalogo degli eventi pubblicati sull'EventBus (contratto dell'Observer).

Nome evento → contenuto del payload (dizionario o dataclass):

 'game:stateChanged'          {'from', 'to'}
 'run:started'                {'run'}
 'run:failed'                 RunSummary
 'zone:entered'               {'zone': ZoneDefinition}
 'oxygen:changed'             {'level', 'capacity', 'ratio'}
 'oxygen:low'                 {'ratio'}
 'hull:changed'               {'current', 'max', 'ratio'}
 'hull:low'                   {'ratio'}
 'pressure:danger'            {'active', 'safe_depth'}
 'vitals:changed'             VitalsSnapshot
 'vitals:warning'             {'kind': 'food' | 'health' | 'stress'}
 'submarine:stateChanged'     {'from', 'to'}
 'collectible:collected'      {'collectible', 'amount'}
 'wallet:changed'             {'credits'}
 'station:used'               {'station', 'result'}
 'progress:changed'           {}   (qualcosa di permanente è cambiato)
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class RunSummary:
    outcome: str  # la causa: 'structural' | 'pressure' | 'health' | 'mental' | 'oxygen'
    run: int
    max_depth_km: float
    credits_earned: float
    duration_sec: float


@dataclass
class MetaStats:
    """Statistiche di tutte le partite."""
    runs: int = 0
    play_time_sec: float = 0.0


@dataclass
class RunStats:
    """Statistiche della run corrente."""
    credits_earned: float = 0.0
    duration_sec: float = 0.0


@dataclass(frozen=True)
class VitalsSnapshot:
    food: float
    health: float
    stress: float
    rations: int
    ration_capacity: int
    scrap: int
