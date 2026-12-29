#!/bin/bash
# Lazo cerrado de la interfaz común (generado por genera_corre_rt.py desde corre_rc.sh v2 sha 64746cb20a6d323e)
# Recogida principal con B1 (25-nov-2026), copia de r4_guiones/corre_r4.sh. UN ensayo por llamada: arranca simulador y
# Nav2 (AMCL incluido) desde cero, comprueba el sha de B1, corre el ensayo y lo para todo (§7.4 «Reset the simulation»).
#   bash corre_rc.sh NOMBRE CAND LISTA.jsonl DEST     DEST = abierto | sellado | prueba_ruta
#     abierto      → corridas/ y log/ del banco
#     sellado      → D4_reserva_sellada/{corridas,log}/ del banco (D4; nadie lo lee salvo valida_d4.py, sólo recuentos)
#     prueba_ruta  → ruta_prueba/{corridas,log}/ (sólo humo: comprueba el desvío sin tocar la carpeta sellada)
# En gpuedge en el anfitrión; en la A6000 DENTRO del contenedor (HOME=/tmp/h, banco montado en $HOME/summit_sesiones).
# Versión FINAL (PLAN_RECOGIDA_FINAL.md §7): (1) ROS_LOG_DIR dentro de la carpeta del destino, para TODOS los destinos
# (REVISION_PLAN obligatorio 2: en gpuedge los nodos escribían además en ~/.ros/log); (2) los ensayos sellado y
# prueba_ruta ocupan un tiempo de pared fijo (múltiplo de PAD_CERRADO, 120 s): así ningún sello de hora abierto (el del
# ensayo abierto anterior o siguiente del mismo banco, la duración del lote) deja deducir cuánto duró un ensayo de D4.
# RECOGIDA V2 (26-nov-2026, Renxi I165): el láser como el del Summit real = SIN sesgo común de distancia. Antes de
# arrancar nada se comprueba que el simulador del banco es el del banco de B1 (sha c894a18c…, sin parche_rc.py); si no,
# «NO ES EL LASER V2» y no se corre (bucle_rc.py PARA toda la recogida). El sha va al registro del ensayo y a ensayo_rc.py.
T0=$(date +%s.%N)
set -u
K=__K__; D=__D__; COPIA=__COPIA__
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/rv_guiones
RT=${RT:-$A/rt_runtime}
# RONDA 6 (REVISION_RONDA5 §4, G3 y G5): (1) el entorno sale del ACTA: la primera vez, entorno_acta.py lee el acta (con
# el sha tecleado en ACTA_SHA) y esto se vuelve a lanzar con env -i y SÓLO sus variables y las de la sesión; si quien lanza
# trae una variable del experimento con otro valor, o el acta no casa, no se corre nada. (2) Cerrojo en la ENTRADA del
# banco: $B/bucle.lock, el que toma bucle_rt.py; el bucle lo pasa abierto (CERROJO_FD) a la cola y ésta a corre_rt.sh; a
# mano, con un bucle o una cola en el banco → «BANCO OCUPADO» y nada escrito. (3) PY_RT del acta, sin caída a python3.
if [ "${RT_LIMPIO:-}" != 1 ]; then
  [ -n "${ACTA:-}" ] && [ -n "${ACTA_SHA:-}" ] || { echo "ACTA NO CASA: faltan ACTA y ACTA_SHA (el acta de evaluación y su sha): no se corre"; exit 3; }
  EA=$(python3 -I -B $RT/entorno_acta.py exporta "$ACTA" "$ACTA_SHA") || { echo "ACTA NO CASA: $EA: no se corre"; exit 3; }
  eval "exec env -i $EA RT_LIMPIO=1 /bin/bash \"\$0\" \"\$@\""
fi
EM=$(python3 -I -B $RT/entorno_acta.py comprueba "$ACTA" "$ACTA_SHA") || { echo "ACTA NO CASA: $EM: no se corre"; exit 3; }
CL=$B/bucle.lock
if [ -n "${CERROJO_FD:-}" ] && [ "$(readlink -f /proc/$$/fd/$CERROJO_FD 2>/dev/null)" = "$(readlink -f $CL)" ]; then
  flock -n "$CERROJO_FD" || { echo "BANCO OCUPADO: no se puede tomar $CL: no se corre"; exit 3; }
else
  exec 9>>"$CL"; flock -n 9 || { echo "BANCO OCUPADO: $CL lo tiene otro (un bucle o una cola sobre $COPIA): no se corre ni se escribe nada"; exit 3; }
fi
PY_RT=${PY_RT:-}; [ -n "$PY_RT" ] && [ -x "$PY_RT" ] || { echo "ACTA NO CASA: PY_RT=${PY_RT:-(sin poner)} no es un python ejecutable (sin caída a python3): no se corre"; exit 3; }
NOMBRE=$1; CAND=$2; LISTA=$3; DEST=${4:-abierto}; PARAMS=$G/params/$CAND.yaml
case "$DEST" in
  abierto) R=$B/rt;;
  sellado) R=$B/rt_D4_sellado;;
  prueba_ruta) R=$B/rt_prueba;;
  *) echo "DEST $DEST"; exit 2;;
esac
C=$R/corridas; export LOGDIR=$R/log; export ROS_LOG_DIR=$R/ros_log/$NOMBRE; PAD=${PAD_CERRADO:-120}
# RONDA 7 (REVISION_RONDA6 R1, R2): el trabajo tiene que estar en el CONJUNTO del acta con esta lista y este destino, y no
# estar ya guardado (ni tener su .jsonl) en otro banco del acta; el sello del acta lleva trial_id, lote:línea y lista
ST=$(python3 -I -B $RT/entorno_acta.py trabajo "$ACTA" "$ACTA_SHA" "${CONGELADO_SHA:-}" $B $NOMBRE $LISTA $DEST < /dev/null); RS=$?
if [ $RS = 4 ]; then echo "YA GUARDADO EN OTRO BANCO: $ST"; exit 3; fi
[ $RS = 0 ] || { echo "NO ESTÁ EN EL ACTA: $ST: no se corre"; exit 3; }
eval "$ST"   # SELLO
# un .jsonl que ya existe sólo se continúa si su sello es el del acta (congelado, acta, trial_id, lote:línea, lista)
if [ -s $C/$NOMBRE.jsonl ] && [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" != "$SELLO" ]; then
  echo "SELLO DISTINTO: $C/$NOMBRE.jsonl ya existe con otro sello (otro congelado, otra acta u otra lista): no se corre ni se mezcla"; exit 3
fi
mkdir -p $C $LOGDIR $ROS_LOG_DIR
# ARREGLOS FINALES (26-nov, REVISION_RUNTIME_V2 §5): trampa de salida. Con el banco arrancado y sin parar, lo para;
# en un destino cerrado rellena hasta el múltiplo de PAD. SIGINT y SIGTERM salen por aquí también.
ARRANCADO=0; PARADO=0; RELLENO=0
fin_rt() {
  local rc=$?; trap - EXIT INT TERM
  if [ "$ARRANCADO" = 1 ] && [ "$PARADO" = 0 ]; then
    { echo "=== salida con el banco arrancado (rc $rc): banco.sh para desde la trampa"; bash $B/banco.sh para; } >> $C/$NOMBRE.arranque.txt 2>&1
  fi
  if [ "$DEST" != abierto ] && [ "$RELLENO" = 0 ]; then
    python3 -c "import math,time,sys; t0=float(sys.argv[1]); p=float(sys.argv[2]); e=time.time()-t0; k=math.ceil(e/p); print('relleno: ciclo %.1f s -> %d x %.0f s' % (e, k, p)); time.sleep(k*p-e)" $T0 $PAD >> $C/$NOMBRE.arranque.txt 2>&1
  fi
  exit $rc
}
trap fin_rt EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03" SINC=${SINC:-1}
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
# RONDA 4: --foreground para que timeout no se ponga en su propio grupo (el killpg de la cola lo alcanza)
pg() { timeout --foreground 8 ros2 param get "$@" 2>&1 | tail -1; }
GCM=/robot/global_costmap/global_costmap; LCM=/robot/local_costmap/local_costmap; CTL=/robot/controller_server
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · candidato $CAND · lista $LISTA · destino $DEST · SINC $SINC"
SHA=$(sha256sum $PARAMS | cut -c1-64)
ESP=$(python3 -c "import json; print({m['id']: m['sha256'] for m in json.load(open('$G/params/MANIFIESTO.json'))}.get('$CAND', 'NINGUNO'))")
echo "sha256 de los parámetros: $SHA · esperado (MANIFIESTO): $ESP"
[ "$SHA" = "$ESP" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
[ "$SHA" = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8" ] || { echo "NO ES B1: no se corre"; exit 3; }
SIM2D_B1=c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2
S2=$(sha256sum $B/sim2d.py | cut -c1-64); echo "sha256 de sim2d.py: $S2 · esperado (banco de B1, sin sesgo): $SIM2D_B1"
[ "$S2" = "$SIM2D_B1" ] || { echo "NO ES EL LASER V2: no se corre"; exit 3; }
export SIM2D_SHA=$S2
echo "sha mundo $(sha256sum $FM | cut -c1-16) $(sha256sum ${FM%.yaml}.png | cut -c1-16) · mapa $(sha256sum $FN | cut -c1-16)"
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
# ARREGLOS FINALES (26-nov): política y congelado.json ANTES de arrancar el banco (si no casan, no se arranca nada)
# RONDA 5 (G-B): con SINC distinto de 1 el ensayo no sincroniza el ruido: no se corre (el bucle PARA)
[ "$SINC" = 1 ] || { echo "CONGELADO NO CASA: SINC=$SINC y el runtime sólo corre con SINC=1: no se corre"; exit 3; }
# RONDA 6 (G2): el congelado de $RT tiene que ser el del lote; la comprobación de la política, con el acta, la lista y el destino
CS=$(sha256sum $RT/congelado.json 2>/dev/null | cut -c1-64)
[ -n "${CONGELADO_SHA:-}" ] && [ "$CS" = "$CONGELADO_SHA" ] || { echo "CONGELADO NO CASA: el congelado de $RT es ${CS:-(no existe)} y el del lote ${CONGELADO_SHA:-(sin dar)}: no se corre"; exit 3; }
PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json $B $G "$ACTA" "$ACTA_SHA" $LISTA $DEST) || { echo "CONGELADO NO CASA: no se corre · ${PT:-sin salida (¿falta $RT/congelado.json?)}"; exit 3; }
eval "$PT"   # POLITICA ARTEFACTOS RTCFG RANGO
[ -s $C/$NOMBRE.jsonl ] || echo "$SELLO" > $C/$NOMBRE.sello   # RONDA 7: el sello del acta (congelado acta trial_id lote:línea lista)
ARRANCADO=1
bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE
echo "--- vivos: radio $(pg $GCM inflation_layer.inflation_radius) · factor $(pg $GCM inflation_layer.cost_scaling_factor) · padding g $(pg $GCM footprint_padding) l $(pg $LCM footprint_padding)"
echo "--- vivos: árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · FollowPath $(pg $CTL FollowPath.plugin) · progreso $(pg $CTL progress_checker.movement_time_allowance) s"
} > $C/$NOMBRE.arranque.txt 2>&1 || { [ "$DEST" = abierto ] && echo "=== no arrancó: ver $C/$NOMBRE.arranque.txt"; RC=3; }
if [ "${RC:-0}" = 3 ]; then
  bash $B/banco.sh para >> $C/$NOMBRE.arranque.txt 2>&1; PARADO=1
  [ "$DEST" = abierto ] || python3 -c "import math,time,sys; t0=float(sys.argv[1]); p=float(sys.argv[2]); e=time.time()-t0; time.sleep(math.ceil(e/p)*p-e)" $T0 $PAD; RELLENO=1
  exit 3
fi
T1=$(date +%s.%N)
( cd $B && RC_GUIONES=$B nice -n 10 $PY_RT $RT/planta_ros.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE --politica $POLITICA --artefactos $ARTEFACTOS --runtime-config $RTCFG --rango $RANGO --mapa-nav $FN --acta "$ACTA" --acta-sha $ACTA_SHA --congelado-sha $CONGELADO_SHA >> $C/$NOMBRE.txt 2>&1 )
T2=$(date +%s.%N)
{ bash $B/banco.sh para; PARADO=1; T3=$(date +%s.%N); echo "=== fin $(date '+%F %T %Z') · tiempos_s $(python3 -c "print('arranque %.1f ensayo %.1f parada %.1f' % ($T1-$T0, $T2-$T1, $T3-$T2))")"; } >> $C/$NOMBRE.arranque.txt 2>&1
if [ "$DEST" != abierto ]; then      # relleno hasta el siguiente múltiplo de PAD (el apunte va DENTRO de la carpeta cerrada)
  python3 -c "import math,time,sys; t0=float(sys.argv[1]); p=float(sys.argv[2]); e=time.time()-t0; k=math.ceil(e/p); print('relleno: ciclo %.1f s -> %d x %.0f s' % (e, k, p)); time.sleep(k*p-e)" $T0 $PAD >> $C/$NOMBRE.arranque.txt 2>&1; RELLENO=1
fi
