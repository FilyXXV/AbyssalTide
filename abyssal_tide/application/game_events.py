"""Catalogo degli eventi pubblicati sull'EventBus (contratto dell'Observer).

Nome evento → contenuto del payload:

 'game:stateChanged'        {'from', 'to'}
 'run:started'              {'run'}
 'run:failed'               {'run', 'reason': 'oxygen', 'duration_sec'}
 'oxygen:changed'           {'level', 'capacity', 'ratio', 'low'}
 'oxygen:low'               {'ratio'}     (una sola volta, quando scende sotto la soglia)
 'submarine:stateChanged'   {'from', 'to'}   ('SURFACED' / 'DIVING')
"""
