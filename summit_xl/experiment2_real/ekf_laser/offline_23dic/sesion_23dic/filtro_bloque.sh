#!/bin/bash
# filtro_bloque.sh · 23-dic-2026 (v2b, tras la revisión en contra y el ensayo por ssh) · lo que filtro_tras_reloj.sh corre EN EL ROBOT
# (variables ACC = mira|hazlo|sonda, FUERZA, G = reloj del laboratorio).
# mira y hazlo: sólo /proc y Docker, ninguna orden de ROS. hazlo sólo toca el contenedor del filtro. sonda usa el lector del propio kit del filtro.
# Salidas: 0 bien · 3 falta el reloj · 4 no quedó bien o no se puede decidir · 5 hay que reiniciarlo (en mira) · 6 travesía en marcha · 7 sonda: pose no sana
# v2: (1) mide cuánto ha saltado el reloj DESDE que arrancó el filtro (su edad por el reloj de pared menos su edad por el reloj monótono):
#     caza el salto de cada mañana y también un segundo cambio de hora o un cambio hacia atrás; (2) falla cerrado si no puede leer cuándo
#     arrancó, si hay más de un contenedor con su etiqueta, o si AMCL espera al filtro y no hay contenedor; (3) la sonda lleva la entrada
#     cerrada (este guion llega por la entrada estándar: nada de lo que lanza puede comerse el resto).
di() { echo "[$(date +%H:%M:%S)] $*"; }
E='\[ERROR\]|\[FATAL\]|process has died|FILTRO CAIDO|ha salido|arranca.sh: falta|no enlaza'
SALTO_MAX=15     # s; en la prueba aislada hasta 15 s de salto no hacen daño (1 cm y 1°) y desde 30 s empieza a notarse
AHORA=$(date +%s); UP=$(cut -d. -f1 /proc/uptime); UP=${UP:-0}; BOOT=$((AHORA-UP))
d=$(( AHORA - ${G:-0} )); [ $d -lt 0 ] && d=$(( -d ))
if [ "$d" -gt 120 ]; then di "PARO: el reloj del robot va $d s distinto del de la máquina del laboratorio. Primero el reloj; después, esto."; exit 3; fi
# v2b: si Docker no contesta, o no hay contenedor del filtro NI se encuentra el de AMCL, no se dice «nada que hacer»: se para sin decidir.
if ! docker ps -q > /dev/null 2>&1; then di "PARO: Docker no responde en el robot (¿recién encendido?): no puedo mirar el filtro. Repetir en un minuto; si sigue, pegar a Claude."; exit 4; fi
FIL='--filter label=com.docker.compose.project=ekf-laser --filter label=com.docker.compose.service=ekf-laser'
IDS=$(docker ps -aq $FIL 2>/dev/null); N=$(echo "$IDS" | grep -c .)
OF=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' nav-loc-localization-1 2>/dev/null | sed -n 's/^ODOM_FRAME=//p' | head -1)
if [ "$N" = 0 ]; then
  if [ "$OF" = robot_odom_ekf ]; then di "PARO: AMCL espera al filtro (robot_odom_ekf) y no encuentro el contenedor del filtro: el robot no se localiza. Vuelta atrás: cd ~/kit_ekf_laser && bash guiones/quita.sh --hazlo  y la pose en A."; exit 4; fi
  if ! docker inspect nav-loc-localization-1 > /dev/null 2>&1; then di "PARO: no hay contenedor del filtro y tampoco encuentro el de AMCL (nav-loc-localization-1): no puedo decidir. Repetir en un minuto; si sigue, pegar a Claude."; exit 4; fi
  di "no hay contenedor del filtro y AMCL va sobre «${OF:-robot_odom}»: nada que hacer."; exit 0
fi
if [ "$N" != 1 ]; then di "PARO: hay $N contenedores con la etiqueta del filtro y no elijo yo: $(docker ps -a $FIL --format '{{.Names}} ({{.Status}})' 2>/dev/null | tr '\n' ';') → pegar a Claude."; exit 4; fi
id=$IDS
vivos() { docker top "$id" 2>/dev/null | grep -c -E 'ekf_node|rf2o_laser_odometry_node'; }
# Deja STF/STE (arranque del contenedor según Docker; STE = 0 si no se puede leer) y SAL (segundos que ha saltado el reloj desde ese
# arranque; «?» si no se puede medir). Edad de pared = ahora − StartedAt; edad monótona = tiempo encendido − arranque de su proceso 1.
mide_salto() {
  local pid tck st
  STF=$(docker inspect -f '{{.State.StartedAt}}' "$id" 2>/dev/null); STE=0
  [ -n "$STF" ] && STE=$(date -d "$STF" +%s 2>/dev/null); STE=${STE:-0}
  pid=$(docker inspect -f '{{.State.Pid}}' "$id" 2>/dev/null); tck=$(getconf CLK_TCK 2>/dev/null); tck=${tck:-100}; st=""
  case "$pid" in ''|0|*[!0-9]*) ;; *) st=$(sed -E 's/^.*\) //' "/proc/$pid/stat" 2>/dev/null | awk '{print $20}');; esac
  SAL="?"
  if [ "$STE" -gt 0 ] && [ -n "$st" ]; then
    SAL=$(awk -v a="$(date +%s)" -v s="$STE" -v u="$(cut -d' ' -f1 /proc/uptime)" -v t="$st" -v k="$tck" 'BEGIN { x = (a - s) - (u - t / k); printf "%d", (x >= 0 ? x + 0.5 : x - 0.5) }')
  fi
}
# Deja en MOTIVO por qué hay que reiniciarlo, o vacío si su arranque es bueno.
juzga_arranque() {
  MOTIVO=""
  if [ "$STE" -le 0 ]; then MOTIVO="no puedo leer cuándo arrancó (lo seguro es reiniciarlo)"
  elif [ "$SAL" != "?" ] && { [ "$SAL" -gt $SALTO_MAX ] || [ "$SAL" -lt -$SALTO_MAX ]; }; then
    if [ "$SAL" -gt 86400 ]; then MOTIVO="arrancó ANTES de poner el reloj en hora"; else MOTIVO="el reloj ha saltado $SAL s desde que arrancó"; fi
  elif [ "$STE" -lt $((BOOT-20)) ]; then MOTIVO="arrancó ANTES de poner el reloj en hora"
  elif [ "$STE" -gt $(( $(date +%s) + 5 )) ]; then MOTIVO="su arranque figura en el futuro (el reloj se movió hacia atrás)"
  fi
}
RUN=$(docker inspect -f '{{.State.Running}}' "$id" 2>/dev/null)
ACT=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$id" 2>/dev/null | grep -cx 'EKF_PUBLISH_TF=true')
mide_salto; NP=$(vivos)
# v2b: si el salto no se pudo medir, el veredicto «bien» lo dice (queda juzgado sólo por la fecha de arranque)
nota() { [ "$SAL" = "?" ] && echo " (OJO: no he podido medir el salto del reloj; juzgado sólo por su fecha de arranque)"; }
di "filtro: en marcha=$RUN · modo $([ "$ACT" = 1 ] && echo ACTIVO || echo sombra) · su arranque figura el $(echo "$STF" | cut -c1-19) · programas vivos $NP de 2 · robot encendido hace $((UP/60)) min · el reloj ha saltado desde que arrancó: $SAL s"
if [ "$RUN" != true ]; then di "el contenedor del filtro está PARADO y esto no lo arranca. Si AMCL lo espera: cd ~/kit_ekf_laser && bash guiones/quita.sh --hazlo  (o activa.sh --hazlo), y la pose en A."; exit 4; fi

if [ "$ACC" = sonda ]; then
  NT=$(pgrep -f '[s]ummit_ab_robusto.sh corre' | wc -l | tr -d ' ')
  [ "$NT" = 0 ] || { di "PARO: hay una travesía en marcha; la sonda gasta procesador y no se lanza con el robot navegando."; exit 6; }
  K=${KIT_EKF:-$HOME/kit_ekf_laser}
  [ -r "$K/guiones/lee.sh" ] || { di "PARO: no encuentro $K/guiones/lee.sh"; exit 4; }
  L1=$(cd "$K" && bash guiones/lee.sh sonda1 2.5 < /dev/null 2>&1 | tail -n 1); sleep 2
  L2=$(cd "$K" && bash guiones/lee.sh sonda2 2.5 < /dev/null 2>&1 | tail -n 1)
  echo "    $L1" | cut -c1-320; echo "    $L2" | cut -c1-320
  P1=$(echo "$L1" | sed -n -E 's/.*filtro x ([-+0-9.]+) y ([-+0-9.]+) rumbo ([-+0-9.]+).*/\1 \2 \3/p')
  P2=$(echo "$L2" | sed -n -E 's/.*filtro x ([-+0-9.]+) y ([-+0-9.]+) rumbo ([-+0-9.]+).*/\1 \2 \3/p')
  if [ -z "$P1" ] || [ -z "$P2" ]; then di "SONDA: el filtro NO da dato (SIN DATO o lectura vacía) → no publica: reiniciarlo (FUERZA=1 … hazlo) o quita.sh --hazlo, y la pose en A."; exit 7; fi
  echo "$P1 $P2" | awk '{ r = sqrt($1*$1 + $2*$2); m = sqrt(($4-$1)^2 + ($5-$2)^2); g = $6 - $3; if (g > 180) g -= 360; if (g < -180) g += 360; if (g < 0) g = -g;
       printf "    filtro: a %.2f m de su origen · entre las dos lecturas se movió %.3f m y %.2f grados (robot quieto: debe ser ~0)\n", r, m, g;
       exit !(r < 50 && m < 0.05 && g < 1.0) }'
  if [ $? = 0 ]; then
    juzga_arranque
    if [ -n "$MOTIVO" ]; then di "SONDA: la pose parece sana, PERO $MOTIVO → con el robot QUIETO:  bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo  y la pose en A."; exit 7; fi
    di "SONDA BIEN: la pose del filtro es de metros y está quieta, y el reloj no ha saltado desde que arrancó.$(nota)"; exit 0
  fi
  di "SONDA MAL: la pose del filtro no es sana (lejos de su origen, o se mueve con el robot quieto) → con el robot QUIETO:  FUERZA=1 bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo  y la pose en A."
  exit 7
fi

juzga_arranque
[ "$NP" != 2 ] && MOTIVO="${MOTIVO:+$MOTIVO y }tiene $NP de sus 2 programas vivos"
[ "${FUERZA:-0}" = 1 ] && MOTIVO="${MOTIVO:-pedido a mano (FUERZA=1)}"
if [ -z "$MOTIVO" ]; then di "BIEN: el reloj no ha saltado desde que arrancó y sus dos programas están vivos. No hace falta reiniciarlo. (Si su pose es sana lo dice la sonda.)$(nota)"; exit 0; fi
if [ "$ACC" != hazlo ]; then di "HAY QUE REINICIARLO: $MOTIVO. Con el robot QUIETO:  bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo   (después, la sonda y la pose en A)"; exit 5; fi
NT=$(pgrep -f '[s]ummit_ab_robusto.sh corre' | wc -l | tr -d ' ')
[ "$NT" = 0 ] || { di "PARO: hay una travesía en marcha ($NT procesos). El filtro no se reinicia con el robot navegando."; exit 6; }
CB=$(docker inspect -f '{{.State.StartedAt}}' mobile-base-base-hw-1 2>/dev/null | cut -c1-19)
di "reinicio el contenedor del filtro ($MOTIVO) · sólo ése: ni el controlador de la base ni Nav2"
docker restart -t 10 "$id" >/dev/null 2>&1 || { di "PARO: «docker restart» ha fallado"; exit 4; }
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sleep 2.5; NP=$(vivos); [ "$NP" = 2 ] && break; done
sleep 4
mide_salto; juzga_arranque; NP=$(vivos)
LG=$(docker logs --tail 400 "$id" 2>&1 | awk '/arranca.sh: dominio/ {b=""} {b=b $0 "\n"} END {printf "%s", b}')
ER=$(echo "$LG" | grep -a -c -E "$E")
CB2=$(docker inspect -f '{{.State.StartedAt}}' mobile-base-base-hw-1 2>/dev/null | cut -c1-19)
di "tras reiniciar: su arranque figura el $(echo "$STF" | cut -c1-19) · el reloj ha saltado desde entonces: $SAL s · programas vivos $NP de 2 · líneas de error $ER · controlador de la base $([ "$CB" = "$CB2" ] && echo 'sin tocar' || echo "CAMBIÓ ($CB → $CB2)")"
if [ "$NP" = 2 ] && [ "$ER" = 0 ] && [ -z "$MOTIVO" ]; then
  di "HECHO.$(nota) Que no haya errores a los pocos segundos NO dice que la pose sea sana: eso lo dice la sonda. Ahora: 1) bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh sonda  2) la pose en A, como siempre (al menos 10 s después de este reinicio)"
  exit 0
fi
di "NO HA QUEDADO BIEN${MOTIVO:+ ($MOTIVO)} → pegar a Claude:  docker logs --tail 40 $id   · vuelta atrás: cd ~/kit_ekf_laser && bash guiones/quita.sh --hazlo  y la pose en A"
exit 4
