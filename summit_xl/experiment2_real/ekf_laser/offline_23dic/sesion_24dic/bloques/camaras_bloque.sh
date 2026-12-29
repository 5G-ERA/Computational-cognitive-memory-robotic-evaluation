#!/bin/bash
# camaras_bloque.sh · 24-dic-2026 · lo que arranca.sh corre EN EL ROBOT por la entrada estándar (ssh … 'CAM="a b" bash -s').
# Para los contenedores de las cámaras, que vuelven a encenderse en cada arranque (se paran en cada sesión desde el 21-dic
# para bajar la carga; la navegación no las usa). Sólo acepta nombres con forma de cámara: sensors-…-camera-N.
# Salidas: 0 paradas · 4 algo no quedó parado o un nombre no vale · 6 travesía en marcha
di() { echo "CAM $*"; }
NT=$(pgrep -f '[s]ummit_ab_robusto.sh corre' | wc -l | tr -d ' ')
[ "${NT:-0}" = 0 ] || { di "PARO: hay una travesía en marcha ($NT procesos): no se toca nada"; exit 6; }
[ -n "${CAM:-}" ] || { di "PARO: no me han dicho qué cámaras"; exit 4; }
for c in $CAM; do
  case "$c" in sensors-*-camera-[0-9]) ;; *) di "PARO: «${c}» no tiene nombre de cámara: no paro nada"; exit 4;; esac
done
docker stop $CAM > /dev/null 2>&1
Q=0
for c in $CAM; do
  r=$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null)
  [ "$r" = false ] && di "$c parada" || { di "$c NO quedó parada (Running=${r:-?})"; Q=1; }
done
di "carga ahora: $(cut -d' ' -f1-3 /proc/loadavg 2>/dev/null)"
[ $Q = 0 ] && exit 0 || exit 4
