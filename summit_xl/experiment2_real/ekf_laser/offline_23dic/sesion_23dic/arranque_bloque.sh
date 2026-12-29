#!/bin/bash
# arranque_bloque.sh · 23-dic-2026 (v3, tras la revisión en contra) · lo que arranque_mira.sh corre EN EL ROBOT. SÓLO LECTURA: /proc y Docker, ninguna orden de ROS.
# No se lanza a mano: lo manda arranque_mira.sh por su única conexión (variables HOY = huella del guion del kit de hoy, G = reloj del laboratorio).
# v2: (1) dice si el filtro arrancó ANTES de poner el reloj en hora (entonces hay que reiniciarlo: filtro_tras_reloj.sh); (2) mira que sus dos
# programas estén vivos dentro del contenedor (un filtro caído deja el contenedor «en marcha»); (3) sólo lee las líneas del registro del
# arranque en curso; (4) no cuenta las cámaras entre las comprobaciones de salud.
# v3: mide cuánto ha saltado el reloj DESDE que arrancó el filtro (edad de pared menos edad monótona de su proceso 1): caza también un
# segundo cambio de hora o uno hacia atrás; dice «no lo sé» si no puede leer su arranque o si hay más de un contenedor con su etiqueta.
M=0; ok() { echo "  [ OK ] $*"; }; mira() { echo "  [MIRA] $*"; M=$((M+1)); }
F=/usr/local/bin/ros_healthcheck.sh
C1=$(cut -d' ' -f1 /proc/loadavg)
AHORA=$(date +%s); UP=$(cut -d. -f1 /proc/uptime); UP=${UP:-0}; BOOT=$((AHORA-UP))
echo "== Summit · $(date '+%F %T %Z') · encendido hace $(awk '{printf "%d min", $1/60}' /proc/uptime) · carga $(cut -d' ' -f1-3 /proc/loadavg) · $(nproc) núcleos"
d=$(( AHORA - ${G:-0} )); [ $d -lt 0 ] && d=$(( -d )); RELOJ=0
if [ "$d" -le 120 ]; then RELOJ=1; ok "reloj: va con el de la máquina del laboratorio (difieren $d s)"; else mira "reloj: va $d s distinto del de la máquina del laboratorio → ponerlo en hora ANTES de nada"; fi
NTP=$(timedatectl show -p NTP -p NTPSynchronized 2>/dev/null | tr '\n' ' ')
[ -n "$NTP" ] && echo "         hora automática del sistema: $NTP (si llegara a sincronizar movería el reloj sola; lo delataría el salto que se mide más abajo)"
if [ -n "$C1" ] && awk -v c="$C1" 'BEGIN{exit !(c+0<=9.0)}'; then ok "carga: $C1 (para lanzar, 9,0 como mucho)"; else mira "carga: $C1, por encima de 9,0 → esperar (recién encendido tarda unos minutos en bajar)"; fi
if ! docker ps -q > /dev/null 2>&1; then
  mira "Docker no responde en el robot (¿recién encendido?): no puedo mirar cámaras, salud ni filtro → repetir en un minuto; si sigue, pegar a Claude"
  echo "== RESUMEN: $M cosa(s) que arreglar o mirar antes de lanzar: las líneas [MIRA] de arriba."; exit 0
fi
NOMBRES=$(docker ps --format '{{.Names}}')
CAM=$(echo "$NOMBRES" | grep -i camera | tr '\n' ' ')
if [ -z "$CAM" ]; then ok "cámaras: paradas"; else mira "cámaras EN MARCHA: ${CAM}→ pararlas como el 22-dic:  docker stop $CAM"; fi
q=0; t=0; V=""
for c in $NOMBRES; do
  case "$c" in *[Cc]amera*) continue;; esac
  s=$(docker exec "$c" sh -c "if [ -f $F ]; then grep -c 'sin comprobacion' $F; else echo x; fi; true" 2>/dev/null | tr -d '\r\n ')
  case "$s" in x|"") ;; 0) t=$((t+1)); V="$V $c";; *) t=$((t+1)); q=$((q+1));; esac
done
if [ "$t" -gt 0 ] && [ "$q" = "$t" ]; then ok "comprobaciones de salud: quitadas en $q de $t contenedores"
elif [ "$t" = 0 ]; then mira "comprobaciones de salud: no encuentro su guion en ningún contenedor (¿Docker arrancando?) → repetir en un minuto"
else mira "comprobaciones de salud: quitadas en $q de $t · HAN VUELTO en:$V → quitarlas otra vez como el 22-dic (robot_salud_22dic.sh quita)"; fi
FIL='--filter label=com.docker.compose.project=ekf-laser --filter label=com.docker.compose.service=ekf-laser'
IDS=$(docker ps -aq $FIL 2>/dev/null); NF=$(echo "$IDS" | grep -c .); id=$(echo "$IDS" | head -1)
OF=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' nav-loc-localization-1 2>/dev/null | sed -n 's/^ODOM_FRAME=//p' | head -1)
if [ -z "$OF" ]; then if docker inspect nav-loc-localization-1 > /dev/null 2>&1; then OF=robot_odom; else OF='?'; fi; fi
if [ -z "$id" ]; then EST=ausente
elif [ "$NF" != 1 ]; then EST=varios
elif [ "$(docker inspect -f '{{.State.Running}}' "$id" 2>/dev/null)" != true ]; then EST=parado
elif docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$id" 2>/dev/null | grep -qx 'EKF_PUBLISH_TF=true'; then EST=activo; else EST=sombra; fi
case "$EST:$OF" in
  varios:*)              mira "hay $NF contenedores con la etiqueta del filtro: $(docker ps -a $FIL --format '{{.Names}} ({{.Status}})' 2>/dev/null | tr '\n' ';') → no se puede juzgar el filtro; pegar a Claude";;
  *:\?)                  mira "no encuentro el contenedor de AMCL (nav-loc-localization-1): no sé de qué cuelga AMCL ni puedo juzgar el filtro → repetir en un minuto; si sigue, pegar a Claude";;
  activo:robot_odom_ekf) ok "filtro (láser + Kalman): ACTIVO, y AMCL cuelga de él (robot_odom_ekf)";;
  activo:*)              mira "filtro ACTIVO pero AMCL usa «$OF»: dos fuentes para la misma transformada → NO mover; avisar a Claude";;
  *:robot_odom_ekf)      mira "AMCL espera al filtro (robot_odom_ekf) y el filtro está «$EST»: el robot NO se localiza → cd ~/kit_ekf_laser && bash guiones/quita.sh --hazlo  y dar la pose en A";;
  *)                     ok "filtro «$EST» y AMCL sobre las ruedas («$OF»): como antes del 22-dic por la tarde";;
esac
if [ "$EST" = activo ] || [ "$EST" = sombra ]; then
  RC=$(docker inspect -f '{{.RestartCount}}' "$id" 2>/dev/null)
  STF=$(docker inspect -f '{{.State.StartedAt}}' "$id" 2>/dev/null); ST=$(echo "$STF" | cut -c1-19); STE=0
  [ -n "$STF" ] && STE=$(date -d "$STF" +%s 2>/dev/null); STE=${STE:-0}
  # lo que ha saltado el reloj desde que arrancó el filtro: su edad por el reloj de pared menos su edad por el reloj monótono (proceso 1)
  PIDC=$(docker inspect -f '{{.State.Pid}}' "$id" 2>/dev/null); TCK=$(getconf CLK_TCK 2>/dev/null); TCK=${TCK:-100}; S22=""
  case "$PIDC" in ''|0|*[!0-9]*) ;; *) S22=$(sed -E 's/^.*\) //' "/proc/$PIDC/stat" 2>/dev/null | awk '{print $20}');; esac
  SAL="?"
  if [ "$STE" -gt 0 ] && [ -n "$S22" ]; then
    SAL=$(awk -v a="$AHORA" -v s="$STE" -v u="$(cut -d' ' -f1 /proc/uptime)" -v t="$S22" -v k="$TCK" 'BEGIN { x = (a - s) - (u - t / k); printf "%d", (x >= 0 ? x + 0.5 : x - 0.5) }')
  fi
  NP=$(docker top "$id" 2>/dev/null | grep -c -E 'ekf_node|rf2o_laser_odometry_node')
  # Sólo las líneas del arranque en curso: el registro guarda las de días anteriores y sus fechas no sirven para ordenar (el robot arranca en 2023).
  LG=$(docker logs --tail 4000 "$id" 2>&1 | awk '/arranca.sh: dominio/ {b=""} {b=b $0 "\n"} END {printf "%s", b}')
  ER=$(echo "$LG" | grep -a -c -E '\[ERROR\]|\[FATAL\]|process has died|FILTRO CAIDO|ha salido|arranca.sh: falta|no enlaza')
  W=$(echo "$LG" | grep -a 'rf2o 30 s' | tail -3 | sed -E 's/.*aceptados ([0-9]+), rechazados ([0-9]+) \(de ellos por hueco > max_dt: ([0-9]+)\).*/\1 \3/')
  VIEJO=0; SINF=0; POR="arrancó ANTES de poner el reloj en hora (su arranque figura el $ST)"
  if [ "$STE" -le 0 ]; then SINF=1
  elif [ "$SAL" != "?" ] && { [ "$SAL" -gt 15 ] || [ "$SAL" -lt -15 ]; }; then VIEJO=1; [ "$SAL" -gt 86400 ] || POR="el reloj ha saltado $SAL s desde que arrancó (arranque: $ST)"
  elif [ "$RELOJ" = 1 ] && { [ "$STE" -lt $((BOOT-20)) ] || [ "$STE" -gt $((AHORA+5)) ]; }; then VIEJO=1; fi
  if [ "$NP" != 2 ]; then
    mira "filtro: dentro de su contenedor hay $NP de sus 2 programas → está CAÍDO aunque el contenedor figure en marcha. Con el robot QUIETO:  FUERZA=1 bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo  y la pose en A (o la vuelta atrás: quita.sh --hazlo)"
  elif [ "$RELOJ" != 1 ]; then
    mira "filtro: no se puede juzgar hasta poner el reloj en hora; DESPUÉS de ponerlo hay que reiniciarlo:  bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo"
  elif [ "$SINF" = 1 ]; then
    mira "filtro: no puedo leer cuándo arrancó («$STF»): no sé si vio el cambio de hora. Lo seguro, con el robot QUIETO y antes de la pose en A:  bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo"
  elif [ "$VIEJO" = 1 ]; then
    mira "filtro: $POR: su pose puede estar rota sin dar ningún error. Con el robot QUIETO y antes de la pose en A:  bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh hazlo"
  elif [ "$ER" != 0 ]; then
    mira "filtro: $ER líneas de error en el registro de este arranque → pegar a Claude:  docker logs --tail 40 $id"
  else
    ok "filtro: arrancado $ST y el reloj no ha saltado desde entonces ($SAL s)$([ "$SAL" = "?" ] && echo ' (OJO: no he podido medir el salto del reloj; juzgado sólo por su fecha de arranque)') · sus 2 programas vivos · 0 errores en el registro de este arranque · reinicios automáticos $RC"
  fi
  if [ -z "$W" ]; then mira "filtro: aún sin ninguna ventana de 30 s del láser en este arranque (¿recién arrancado?) → repetir en un minuto"
  else
    MN=$(echo "$W" | awk 'NR==1 || $1<m {m=$1} END {print m}'); HU=$(echo "$W" | awk '{h+=$2} END {print h}')
    TXT="láser en el filtro, últimas ventanas de 30 s (aceptados/huecos): $(echo "$W" | awk '{printf "%s/%s ", $1, $2}')· la peor = $(awk -v m="$MN" 'BEGIN{printf "%.1f", m/30}') barridos/s"
    if [ "$MN" -ge 240 ]; then ok "$TXT (en reposo el 22-dic: 250–282 y 0 huecos)"; else mira "$TXT, por debajo de lo visto en reposo el 22-dic (250–282) → mirar la carga y repetir antes de lanzar"; fi
  fi
fi
echo "         controlador de la base: arrancado $(docker inspect -f '{{.State.StartedAt}}' mobile-base-base-hw-1 2>/dev/null | cut -c1-19) · reinicios $(docker inspect -f '{{.RestartCount}}' mobile-base-base-hw-1 2>/dev/null)   (ningún guion nuestro lo toca; que figure en 2023 es normal: arranca antes de poner el reloj)"
KS=$(sha256sum "$HOME/summit_ab_robusto.sh" 2>/dev/null | cut -c1-16)
if [ -n "$HOY" ] && [ "$KS" = "$HOY" ]; then ok "guion del kit en el robot: $KS, el de hoy"; else mira "guion del kit en el robot: ${KS:-no está} ≠ el de hoy (${HOY:-?}) → falta:  bash ~/summit_sesiones/20261218/sesion.sh prepara"; fi
NT=$(pgrep -f '[s]ummit_ab_robusto.sh corre' | wc -l | tr -d ' '); if [ "$NT" = 0 ]; then ok "ninguna travesía en marcha"; else mira "HAY una travesía en marcha ($NT procesos)"; fi
echo "== lo que más procesador gasta ahora (muestra de 1,5 s; 100 % = un núcleo de $(nproc)):"
top -b -n 2 -d 1.5 -w 160 2>/dev/null | awk '/^top -/ {n++} n==2' | sed -n '8,13p' | awk '{printf "     %5s %%  %s\n", $9, $12}'
echo "== por contenedor (una lectura):"
docker stats --no-stream --format '{{.CPUPerc}} {{.Name}}' 2>/dev/null | sort -rn | head -5 | sed 's/^/     /'
if [ $M = 0 ]; then echo "== RESUMEN: todo como se dejó el 22-dic. Falta, UNA vez, con el robot quieto y ANTES de la pose en A: la sonda del filtro (bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh sonda)."
else echo "== RESUMEN: $M cosa(s) que arreglar o mirar antes de lanzar: las líneas [MIRA] de arriba."; fi
