"""Catalogo degli eventi pubblicati sull'EventBus (contratto dell'Observer).

Nome evento → contenuto del payload (dizionario o dataclass):

 'game:stateChanged'          {'from', 'to'}
 'run:started'                {'run'}
 'run:failed'                 {'run', 'reason', 'duration_sec'}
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
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class VitalsSnapshot:
    food: float
    health: float
    stress: float
    rations: int
    ration_capacity: int
    scrap: int
