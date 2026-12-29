#!/usr/bin/env python3
"""manifiesto_corte.py DE MENTIRA: contesta lo que tras_travesia.sh espera leer. No valida nada."""
import json, sys
if '--lote' in sys.argv:
    print('manifiesto de palo: lote %s · intentadas %s' % (sys.argv[sys.argv.index('--lote') + 1], sys.argv[sys.argv.index('--intentadas') + 1] if '--intentadas' in sys.argv else '?'))
else:
    print(json.dumps({'estado': {'valido': True, 'de_palo': True}, 'comprobaciones': {'palo': {'una': True}}}))
