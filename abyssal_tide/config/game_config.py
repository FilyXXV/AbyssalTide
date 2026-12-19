"""Configurazione centralizzata del gioco (data-driven design).

Tutti i parametri di bilanciamento stanno qui: si possono calibrare senza toccare la logica,
e i test possono iniettarne di propri (con ``dataclasses.replace``).

Convenzioni: unità in metri e secondi; l'asse Y punta verso l'alto.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class WorldConfig:
    half_extent: float = 180  # metà del lato dell'area esplorabile (quadrato centrato nell'origine)
    surface_y: float = 0
    seabed_y: float = -110


@dataclass(frozen=True)
class SubmarineConfig:
    radius: float = 2.2
    forward_acceleration: float = 16
    turn_rate: float = 1.7  # velocità angolare di virata (rad/s)
    vertical_acceleration: float = 11
    max_horizontal_speed: float = 15
    max_vertical_speed: float = 8
    linear_drag: float = 1.2  # coefficiente di attrito viscoso dell'acqua (1/s)
    surface_tolerance: float = 1  # profondità entro cui il sottomarino è "in superficie"


@dataclass(frozen=True)
class OxygenConfig:
    capacity: float = 100
    drain_per_sec: float = 0.55  # in immersione: circa 3 minuti da pieno a vuoto
    surface_refill_per_sec: float = 30  # ricarica in superficie
    low_threshold_ratio: float = 0.25  # sotto il 25% compare l'avviso


@dataclass(frozen=True)
class GameConfig:
    world: WorldConfig = field(default_factory=WorldConfig)
    submarine: SubmarineConfig = field(default_factory=SubmarineConfig)
    oxygen: OxygenConfig = field(default_factory=OxygenConfig)


DEFAULT_CONFIG = GameConfig()
