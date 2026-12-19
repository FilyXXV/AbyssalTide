"""Catalogo degli eventi pubblicati sull'EventBus (contratto dell'Observer).

Nome evento → contenuto del payload:

 'game:stateChanged'          {'from', 'to'}
 'run:started'                {'run'}
 'run:failed'                 {'run', 'reason', 'duration_sec'}
 'zone:entered'               {'zone': ZoneDefinition}
 'oxygen:changed'             {'level', 'capacity', 'ratio'}
 'oxygen:low'                 {'ratio'}
 'hull:changed'               {'current', 'max', 'ratio'}
 'hull:low'                   {'ratio'}
 'pressure:danger'            {'active', 'safe_depth'}
 'submarine:stateChanged'     {'from', 'to'}
"""
