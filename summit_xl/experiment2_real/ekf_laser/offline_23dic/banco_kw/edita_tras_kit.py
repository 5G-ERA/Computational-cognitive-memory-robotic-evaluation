#!/usr/bin/env python3
"""Hace kitbanco/tras_kit_kw.sh a partir de kitbanco/tras_kit.sh (que no se toca): pone el ajuste k_w al empezar y añade a
cada FILA el error de localización al acabar, los «sin alinear» y el k_w."""
import sys
o, d = sys.argv[1], sys.argv[2]
t = open(o).read()
a = 'sleep 5; echo "latido:'
assert t.count(a) == 1, "ancla 1"
i = t.index(a); j = t.index("\n", i) + 1
blo = ('KW=${KW:-1.0}; KV=${KV:-1.0}; LAT_S=${LAT_S:-0.07}; SEM=${SEM:-20261223}\n'
       '( cd $B && nice -n 10 python3 $B/pon_ajuste.py $KW $KV $LAT_S $SEM ) 2>&1 | tail -n 1\n'
       '[ -n "${MIDE_KW:-}" ] && ( cd $B && nice -n 10 python3 $B/mide_kw.py ) 2>&1 | tail -n 2\n')
t = t[:j] + blo + t[j:]
b = 'verdad al acabar $V"'
assert t.count(b) == 1, "ancla 2"
k = t.rindex("\n", 0, t.index(b)) + 1          # principio de la línea del echo FILA
pre = ('  E=$( cd $B && nice -n 10 python3 $B/lee_estado.py 2 2>&1 | tail -n 1 | sed -E "s/.*error map->base frente a la verdad: ([0-9.]+ m -?[0-9.]+°).*/\\1/" | cut -c1-60 )\n'
       '  SA=$(grep -c "sin alinear" $RUN/log.txt 2>/dev/null)\n')
t = t[:k] + pre + t[k:]
t = t.replace(b, 'verdad al acabar $V · loc $E · sin_alinear $SA · kw $KW"')
t = t.replace("KIT=${KIT:-nuevo}", "KIT=${KIT:-nuevo2}")
open(d, "w").write(t); print("escrito", d)
