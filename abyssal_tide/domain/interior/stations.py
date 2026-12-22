"""Interno del sottomarino (fase gestionale).

Dalla plancia il collaudatore sceglie un terminale di gestione:
parametri vitali e riparazioni.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class InteriorStation:
    id: str
    name: str
    kind: str  # 'management': cibo, cure, svago, riparazioni


INTERIOR_STATIONS = (
    InteriorStation('galley', 'Cambusa', 'management'),
    InteriorStation('repair', 'Banco Riparazioni', 'management'),
    InteriorStation('medbay', 'Infermeria', 'management'),
    InteriorStation('recreation', 'Postazione Svago', 'management'),
)

STATION_MAP = {s.id: s for s in INTERIOR_STATIONS}
