#!/bin/bash
# loc_bloque.sh · 24-dic-2026 · lo que arranca.sh corre EN EL ROBOT por la entrada estándar (ssh … 'ACC=mira bash -s').
# Contenedor de LOCALIZACIÓN (AMCL), nav-loc-localization-1. Sólo /proc y Docker: ninguna orden de ROS.
#   ACC=mira    sólo lee: ¿arrancó antes de poner el reloj en hora?, ¿hay una travesía en marcha?
#   ACC=hazlo   si arrancó antes del reloj (o está parado), lo REINICIA (docker restart -t 10). Robot QUIETO.
# Por qué: el 23-dic, al poner el reloj en hora con el filtro activo, AMCL murió en el salto (un solo arranque) y hubo
# que reiniciar a mano este contenedor además del filtro. No toca el filtro, el controlador de la base ni Nav2.
# Salidas: 0 bien o hecho · 4 no se puede decidir o no quedó bien · 5 hay que reiniciarlo (en mira) · 6 travesía en marcha
N=nav-loc-localization-1; ACC=${ACC:-mira}
di() { echo "LOC $*"; }
NT=$(pgrep -f '[s]ummit_ab_robusto.sh corre' | wc -l | tr -d ' ')
[ "${NT:-0}" = 0 ] || { di "PARO: hay una travesía en marcha ($NT procesos): no se toca nada"; exit 6; }
docker ps -q > /dev/null 2>&1 || { di "PARO: Docker no responde en el robot (¿recién encendido?)"; exit 4; }
S=$(docker inspect -f '{{.State.Running}} {{.State.StartedAt}}' "$N" 2>/dev/null) || { di "PARO: no encuentro el contenedor $N"; exit 4; }
set -- $S; RUN=${1:-}; INI=${2:-}
E=$(date -u -d "$INI" +%s 2>/dev/null); A=$(date -u +%s); U=$(cut -d. -f1 /proc/uptime 2>/dev/null); U=${U:-0}
case "$E" in ''|*[!0-9]*) di "PARO: no puedo leer cuándo arrancó $N («${INI}»)"; exit 4;; esac
CORTA=$(echo "$INI" | cut -c1-19)
MOT=""
[ "$RUN" = true ] || MOT="está PARADO"
[ -z "$MOT" ] && [ "$E" -lt $((A - U - 60)) ] && MOT="arrancó ANTES de poner el reloj en hora (figura el $CORTA)"
[ -z "$MOT" ] && [ "$E" -gt $((A + 60)) ] && MOT="su arranque figura en el futuro ($CORTA): el reloj se movió hacia atrás"
if [ -z "$MOT" ]; then di "BIEN: en marcha desde el $CORTA, después de poner el reloj (robot encendido hace $((U/60)) min)"; exit 0; fi
if [ "$ACC" != hazlo ]; then di "HAY QUE REINICIARLO: $MOT"; exit 5; fi
di "reinicio $N ($MOT) · sólo ése"
docker restart -t 10 "$N" > /dev/null 2>&1 || { di "PARO: «docker restart» ha fallado"; exit 4; }
sleep "${LOC_ESPERA:-6}"
S=$(docker inspect -f '{{.State.Running}} {{.State.StartedAt}}' "$N" 2>/dev/null); set -- $S
if [ "${1:-}" = true ]; then di "HECHO: reiniciado; en marcha desde el $(echo "${2:-}" | cut -c1-19)"; exit 0; fi
di "NO HA QUEDADO BIEN: $S"; exit 4
