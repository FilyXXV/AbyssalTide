"""Risorse raccoglibili nell'oceano (data-driven).

Ogni tipo alimenta una parte diversa del ciclo di gioco:
 razioni → cibo · rottami → riparazioni · cristalli → crediti.
"""
from dataclasses import dataclass

LOOT_KINDS = ('ration', 'scrap', 'credits')

@dataclass(frozen=True)
class LootDefinition:
    kind: str
    display_name: str
    description: str
    amount: float  # quantità che si ottiene
    radius: float
    color: int
    shape: str     # forma 3D: 'icosahedron', 'box', 'octahedron', 'dodecahedron', 'sphere', 'crystal'


LOOT_TABLE = {
    'ration': LootDefinition('ration', 'Alghe Commestibili', 'Una razione di cibo per la Cambusa.',
                             1, 1.3, 0x5CFFB0, 'icosahedron'),
    'scrap': LootDefinition('scrap', 'Rottami di Sonda',
                            'Materiale per riparare lo scafo al Banco Riparazioni.', 1, 1.4, 0xFFA94D, 'box'),
    'credits': LootDefinition('credits', 'Cristallo di Credito',
                              'Minerale prezioso: vale crediti.', 12, 1.5, 0x7FE7FF, 'octahedron'),
}
