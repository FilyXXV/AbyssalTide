"""Configurazione centralizzata del gioco (data-driven design).

Tutti i parametri di bilanciamento stanno qui: il game designer può
calibrarli senza toccare la logica, e i test possono iniettarne di propri
(con ``dataclasses.replace``).

Convenzioni: unità in metri e secondi; l'asse Y punta verso l'alto.
La profondità "reale" mostrata al giocatore è calcolata dalla zona (vedi descent/zones.py).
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
class HullConfig:
    max_hull: float = 100
    surface_repair_per_sec: float = 4  # riparazione lenta al Faro, in superficie
    low_threshold_ratio: float = 0.3
    safe_depth: float = 70  # metri: più giù la pressione danneggia lo scafo
    pressure_damage_per_meter: float = 0.25  # danno/s per ogni metro oltre la profondità sicura


@dataclass(frozen=True)
class VitalsConfig:
    max_food: float = 100
    food_drain_per_sec: float = 0.3  # ~5,5 minuti da pieno a vuoto
    max_health: float = 100
    health_regen_per_sec: float = 0.4
    starvation_damage_per_sec: float = 1.2
    stress_damage_per_sec: float = 0.6  # danno alla salute quando lo stress supera la soglia critica
    stress_critical_threshold: float = 80
    stress_base_per_sec: float = 0.12  # stress da isolamento al secondo
    base_ration_capacity: int = 3
    ration_food: float = 40
    ration_stress_relief: float = 5
    medbay_heal: float = 35
    medbay_cooldown_sec: float = 45
    recreation_relief: float = 35
    recreation_cooldown_sec: float = 40
    scrap_repair: float = 25
    starting_scrap: int = 1


@dataclass(frozen=True)
class SpawnConfig:
    collectible_count: int = 60
    margin: float = 6  # distanza minima dai bordi e dalla superficie per gli oggetti generati
    respawn_sec: float = 45  # tempo dopo cui un oggetto raccolto ricompare


@dataclass(frozen=True)
class OxygenConfig:
    capacity: float = 100
    drain_per_sec: float = 0.55  # in immersione: circa 3 minuti da pieno a vuoto
    surface_refill_per_sec: float = 30  # ricarica in superficie al Faro
    suffocation_damage_per_sec: float = 8  # danno alla salute per asfissia
    low_threshold_ratio: float = 0.25


@dataclass(frozen=True)
class GameConfig:
    world: WorldConfig = field(default_factory=WorldConfig)
    submarine: SubmarineConfig = field(default_factory=SubmarineConfig)
    hull: HullConfig = field(default_factory=HullConfig)
    vitals: VitalsConfig = field(default_factory=VitalsConfig)
    spawn: SpawnConfig = field(default_factory=SpawnConfig)
    oxygen: OxygenConfig = field(default_factory=OxygenConfig)


DEFAULT_CONFIG = GameConfig()
