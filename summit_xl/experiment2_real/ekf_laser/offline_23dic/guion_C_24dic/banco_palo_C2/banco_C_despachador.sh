#!/bin/bash
# BANCO DE PALO DEL CANDIDATO C, VERSIÓN 2 (24-dic-2026) · la parada a mano y el despachador alinea_parada() del guion
# del kit. En una máquina Linux SIN ROS. Sin ROS, sin red, sin robot, sin gemelo, sin modelos: el «robot» es una carpeta
# y ros2, pkill y el programa de ajuste son de mentira (stubs_linux, ajuste_palo.py). Prueba la LÓGICA del guion: qué
# manda DESPUÉS de un PARA, cuándo lanza el programa, con qué argumentos, qué hace con cada resultado y cómo lo corta.
# NO prueba el programa de verdad (ajuste_parada.py), ni la navegación, ni los tiempos del robot.
#   kit_B = el guion B en vigor (caf3ed1c…) · kit = el candidato C v2 · kit_C1 = el candidato C v1 (el que seguía tras un PARA)
#   SOLO="1 3" corre sólo esas secciones.
set -u
B=$(cd "$(dirname "$0")" && pwd); . "$B/comun.sh"; guardas
VIEJO=$K/kit_B; KITC=$K/kit; NUEVO=$KITC; KITC1=$K/kit_C1; PALO=$B/ajuste_palo.py
S=$B/corridaC2_$(date +%Y%m%d_%H%M%S); mkdir -p "$S"; SOLO=" ${SOLO:-1 2 3 4 5} "
echo "banco de palo del candidato C v2 · $(date '+%F %T %Z') · $S"
echo "$(uname -s) · bash ${BASH_VERSION} · python $(python3 -c 'import sys; print(sys.version.split()[0])') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
echo "guion B $(sha256sum "$VIEJO/summit_ab_robusto.sh" | cut -c1-16) · candidato C v2 $(sha256sum "$KITC/summit_ab_robusto.sh" | cut -c1-16) · candidato C v1 $(sha256sum "$KITC1/summit_ab_robusto.sh" 2>/dev/null | cut -c1-16) · programa de palo $(sha256sum "$PALO" | cut -c1-16)"
eval "$(sed -n '/^caso18() {/,/^}/p' "$B/banco_20261223_B.sh")"       # la misma caso18 del banco de palo del guion B
declare -F caso18 > /dev/null || { echo "PARA: no encuentro caso18 en banco_20261223_B.sh"; exit 2; }

giros() { grep " GIRO " "$1/movimientos.log" | awk '{print $3}' | tr '\n' ' '; }
ngiros() { grep -c " GIRO " "$1/movimientos.log"; }
nobj() { grep -c " OBJETIVO [0-9]" "$1/movimientos.log"; }
llam() { local n; n=$(grep -c " LLAMADA " "$1/ajuste_llamadas.log" 2>/dev/null); echo "${n:-0}"; }
linea_llam() { grep " LLAMADA " "$1/ajuste_llamadas.log" 2>/dev/null | sed -n "${2:-1}p"; }
campo() { linea_llam "$1" | sed -E "s/.* $2 ([0-9]+).*/\1/"; }
t_de() { grep " $2" "$1/ajuste_llamadas.log" 2>/dev/null | head -1 | cut -d' ' -f1; }
a_b() { grep " OBJETIVO [0-9]" "$1/movimientos.log" | grep -c "position: {x: 1.60, y: -6.20}"; }
# ceros del guion (topic pub --once) entre el FIN del programa y la primera petición a AMCL que venga después
ceros_tras() {
  local t; t=$(t_de "$1" "FIN "); [ -n "$t" ] || { echo 0; return; }
  awk -v t="$t" '$1 >= t { if ($0 ~ /service call .*request_nomotion_update/) exit; if ($0 ~ /topic pub --once/) n++ } END { print n + 0 }' "$1/ros2_llamadas.log"
}
# cancelaciones de objetivos de Nav2 pedidas ANTES de lanzar el programa
cancel_antes() {
  local t; t=$(t_de "$1" "LLAMADA "); [ -n "$t" ] || { echo -1; return; }
  awk -v t="$t" '$1 < t && /service call .*_action\/cancel_goal/ { n++ } END { print n + 0 }' "$1/ros2_llamadas.log"
}
# ÓRDENES DE MOVIMIENTO (objetivos de Nav2 y pulsos de giro) que el guion EMPEZÓ a mandar más de 0,5 s después del instante T
n_mov_tras() { awk -v t="$2" -v m="${3:-0.5}" '$1 > t + m && ($0 ~ / ros2 action send_goal / || $0 ~ / ros2 topic pub -r /) { n++ } END { print n + 0 }' "$1/ros2_llamadas.log"; }
n_prog_tras() { [ -f "$1/ajuste_llamadas.log" ] || { echo 0; return; }; awk -v t="$2" '$1 > t + 0.5 && / LLAMADA / { n++ } END { print n + 0 }' "$1/ajuste_llamadas.log"; }
nlin() { grep -n -m1 -- "$2" "$1/run.log" | cut -d: -f1; }
fn() { sed -n "/^$2() {/,/^}/p" "$1"; }
menos() { python3 -c "import sys; d = float(sys.argv[1]) - float(sys.argv[2]); print('%.2f' % d); sys.exit(0 if 0 <= d < float(sys.argv[3]) else 1)" "$1" "$2" "$3"; }
ini_de() { sed 's/^.*) //' "/proc/$1/stat" 2>/dev/null | cut -d' ' -f20; }
ENT() { ( cd "$RB" && env HOME="$RB" bash -c '. "$HOME/entorno_palo.sh"; exec env "$@"' _ "$@" ); }
muta() { # muta CARPETA_NUEVA 'texto' 'por' → copia del kit C con ESE texto (que tiene que estar UNA vez) cambiado
  rm -rf "$1"; cp -a "$KITC" "$1"
  python3 - "$1/summit_ab_robusto.sh" "$2" "$3" <<'PY' || { echo "PARA: la versión rota no se pudo hacer"; exit 2; }
import io, sys
p, a, b = sys.argv[1:4]; t = io.open(p, encoding='utf-8').read()
a = a.replace('\\n', '\n'); b = b.replace('\\n', '\n')
if t.count(a) != 1:
    print('el texto aparece %d veces: %r' % (t.count(a), a[:60])); sys.exit(1)
io.open(p, 'w', encoding='utf-8', newline='\n').write(t.replace(a, b))
PY
  bash -n "$1/summit_ab_robusto.sh" || { echo "PARA: la versión rota no pasa bash -n"; exit 2; }
}

# --- los casos sin parada (cada uno deja RB y RC) y sus comprobaciones (cada una escribe 1 o 0) -------------------
ON="CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY=$PALO"
c_ok8()      { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=ok; }
c_axial()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=ok AJUSTE_AXIAL=1; }
c_laser()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- AJUSTE_NODO=1 AJUSTE_PY=$PALO PALO_YAW_ERR=8 PALO_AJUSTE=ok; }
c_laser_ax() { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- AJUSTE_NODO=1 AJUSTE_PY=$PALO PALO_YAW_ERR=8 PALO_AJUSTE=ok AJUSTE_AXIAL=1; }
c_no4()      { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=4 PALO_AJUSTE=no; }
c_no8()      { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED,SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=no; }
c_seg4()     { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=4 PALO_AJUSTE=seguridad; }
c_modo8()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE="$2"; }
c_sordo8()   { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=cuelga_sordo AJUSTE_TOPE=2; }
c_tope8()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=cuelga AJUSTE_TOPE=2; }
c_falta8()   { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY=/no_existe/ajuste_parada.py PALO_YAW_ERR=8; }
# el primer objetivo no acaba nunca y su cliente lo corta el tope (120 s, aquí × 0,03); el robot de palo ya estaba junto a la parada
c_navcolg()  { caso18 "$1" nuevo CUELGA,SUCCEEDED si - 0 "pose:1.86 -3.50 -81.0" -- $ON PALO_AJUSTE=ok PALO_TOPE_ESCALA=0.03; }
v_ok()    { [ "$RC" = 0 ] && finl "$RB/salida.txt" | grep -q "LLEGÓ a B" && [ "$(ngiros "$RB")" = 0 ] && [ "$(llam "$RB")" = 1 ] && grep -q -- "--- 2) alineo con el eje -89.0° · con ajuste_parada.py" "$RB/run.log" \
              && grep -q "ajuste de palo: OK (código 0) · salida 0" "$RB/run.log" && ! grep -q "alineo como siempre" "$RB/run.log" && [ ! -e "$RB/ab/ajuste_hijo.pid" ] && echo 1 || echo 0; }
v_args()  { local l; l=$(linea_llam "$RB"); [[ "$l" == *" argv --x 1.86 --y -3.52 --eje -89.0 --tol-rumbo 1.5 --sobre 5.7 --cmd /robot/move_base/cmd_vel --odom /robot/robotnik_base_control/odom --padre "*" --salida $RB/run/ajuste_"*.json ]] \
              && [[ "$l" != *"--axial"* ]] && [[ "$l" == *" padre_es_guion 1 "* ]] && echo 1 || echo 0; }
v_grupo() { local g s gp; g=$(campo "$RB" pgid); s=$(campo "$RB" sid); gp=$(campo "$RB" pgid_padre); [ -n "$g" ] && [ "$g" = "$s" ] && [ -n "$gp" ] && [ "$gp" != 0 ] && [ "$g" != "$gp" ] && echo 1 || echo 0; }
v_ceros() { [ "$(ceros_tras "$RB")" = 2 ] && echo 1 || echo 0; }
v_orden() { local a b c; a=$(nlin "$RB" "--- 2) alineo"); b=$(nlin "$RB" "ajuste de palo"); c=$(nlin "$RB" "--- 2b) corte"); [ -n "$a" ] && [ -n "$b" ] && [ -n "$c" ] && [ "$a" -lt "$b" ] && [ "$b" -lt "$c" ] && echo 1 || echo 0; }
v_laser() { local l; l=$(linea_llam "$RB"); [ "$(llam "$RB")" = 1 ] && [[ "$l" != *"--sobre"* ]] && [[ "$l" != *"--axial"* ]] && [ "$(ngiros "$RB")" = 0 ] && echo 1 || echo 0; }
v_laser_ax() { [ "$(v_laser)" = 1 ] && grep -q "el avance a lo largo del eje sólo se usa con el cruce por Nav2" "$RB/run.log" && ! grep -q "y ajuste a lo largo del eje" "$RB/run.log" && echo 1 || echo 0; }
v_sigo4() { [ "$RC" = 0 ] && [ "$(llam "$RB")" = 1 ] && [ "$(ngiros "$RB")" = 0 ] && grep -q -E "error -?4\.0° ≤ 5\.7°: tolerancia de rumbo de Nav2" "$RB/run.log" && ! grep -q "alineo como siempre" "$RB/run.log" && [ "$(ceros_tras "$RB")" -ge 1 ] && echo 1 || echo 0; }
v_no8()   { [ "$RC" != 0 ] && [ "$(llam "$RB")" = 3 ] && [ "$(ngiros "$RB")" = 0 ] && [ "$(grep -c "sin alinear (error" "$RB/run.log")" = 3 ] && finl "$RB/salida.txt" | grep -q "NO_CRUZA tras 3 intentos" && [ "$(a_b "$RB")" = 0 ] && echo 1 || echo 0; }
v_respaldo() { [ "$RC" = 0 ] && [ "$(llam "$RB")" = 1 ] && grep -q "alineo como siempre" "$RB/run.log" && [ "$(ngiros "$RB")" -ge 1 ] && grep -q "alineado en" "$RB/run.log" && [ "$(giros "$RB")" = "${GIROS_B8:-x}" ] && finl "$RB/salida.txt" | grep -q "LLEGÓ a B" && echo 1 || echo 0; }
# el programa salió cortado: la travesía ACABA ahí (PARADO_A_MANO, salida 3), sin pulsos, sin otro objetivo y sin alinear() de respaldo
v_cortado() { [ "$RC" = 3 ] && finl "$RB/salida.txt" | grep -q "FIN: PARADO_A_MANO" && [ "$(ngiros "$RB")" = 0 ] && [ "$(llam "$RB")" = 1 ] && [ "$(nobj "$RB")" = 1 ] \
                && grep -q "salió CORTADO por una señal" "$RB/run.log" && ! grep -q -e "vuelvo a vano_antes" -e "alineo como siempre" "$RB/run.log" && [ ! -e "$RB/ab/ajuste_hijo.pid" ] && echo 1 || echo 0; }
v_navcolg() { [ "$RC" = 0 ] && grep -q "no dio SUCCEEDED, pero está a" "$RB/run.log" && grep -q "el último objetivo de Nav2 no acabó por sí mismo: cancelo los objetivos antes de ajustar" "$RB/run.log" \
                && [ "$(cancel_antes "$RB")" = 3 ] && [ "$(llam "$RB")" = 1 ] && finl "$RB/salida.txt" | grep -q "LLEGÓ a B" && echo 1 || echo 0; }

if [[ "$SOLO" == *" 1 "* ]]; then
echo; echo "##### 1 · EL TEXTO: qué cambia del guion B al candidato C v2"
dif=$(diff "$VIEJO/summit_ab_robusto.sh" "$KITC/summit_ab_robusto.sh"); QUIT=$(echo "$dif" | grep '^<')
ok "1a · el candidato pasa bash -n y del guion B sólo desaparecen o cambian 5 líneas: dos de «para» (la INT al grupo y la segunda señal), la trampa de señales, el rótulo del paso 2 y la llamada a alinear()" \
   $(bash -n "$KITC/summit_ab_robusto.sh" && [ "$(echo "$QUIT" | grep -c '^<')" = 5 ] && echo "$QUIT" | grep -q -F '[ -f "$PIDF" ] && kill -INT -- -"$(cat $PIDF)"' && echo "$QUIT" | grep -q -F 'sleep 2; [ -f "$PIDF" ] && kill -- -"$(cat $PIDF)"' \
      && echo "$QUIT" | grep -q "trap 'say \"señal recibida" && echo "$QUIT" | grep -q 'say "--- 2) alineo con el eje' && echo "$QUIT" | grep -q 'if ! alinear "\$EJE" 1.5; then' && echo 1 || echo 0) \
   "· quitadas $(echo "$dif" | grep -c '^<') · añadidas $(echo "$dif" | grep -c '^>') (de ellas $(echo "$dif" | grep '^>' | grep -c '^> *#') de comentario)"
ok "1b · navega(), corte_sombra(), cancela_todo(), limpia_costmaps(), donde_lee(), rumbo_llegada() y para_base() son idénticas en B y en C; vigilado() y alinear() sólo ganan UNA línea cada una (si_para_pedido)" \
   $(for f in navega corte_sombra cancela_todo limpia_costmaps donde_lee rumbo_llegada; do [ -n "$(fn "$VIEJO/summit_ab_robusto.sh" $f)" ] && [ "$(fn "$VIEJO/summit_ab_robusto.sh" $f)" = "$(fn "$KITC/summit_ab_robusto.sh" $f)" ] || echo no; done | grep -q no && echo 0 || {
       [ "$(grep '^para_base() ' "$VIEJO/summit_ab_robusto.sh")" = "$(grep '^para_base() ' "$KITC/summit_ab_robusto.sh")" ] \
       && [ "$(fn "$VIEJO/summit_ab_robusto.sh" vigilado)" = "$(fn "$KITC/summit_ab_robusto.sh" vigilado | grep -v '^ *si_para_pedido ')" ] && [ "$(fn "$KITC/summit_ab_robusto.sh" vigilado | grep -c '^ *si_para_pedido ')" = 1 ] \
       && [ "$(fn "$VIEJO/summit_ab_robusto.sh" alinear)" = "$(fn "$KITC/summit_ab_robusto.sh" alinear | grep -v '^ *si_para_pedido ')" ] && [ "$(fn "$KITC/summit_ab_robusto.sh" alinear | grep -c '^ *si_para_pedido ')" = 1 ] && echo 1 || echo 0; })
ok "1c · la trampa de señales de C es la de B con «corta_ajuste; » delante; «lanza» y «sigue» son idénticas; «para» de C deja la marca lo primero y manda TERM (no INT) al grupo de la travesía" \
   $([ "$(grep "señal recibida: cancelo y paro" "$VIEJO/summit_ab_robusto.sh")" = "$(grep "señal recibida: cancelo y paro" "$KITC/summit_ab_robusto.sh" | sed 's/corta_ajuste; //')" ] && [ "$(grep -c "trap 'corta_ajuste; say" "$KITC/summit_ab_robusto.sh")" = 1 ] \
      && [ "$(sed -n '/^lanza)/,/^para)/p' "$VIEJO/summit_ab_robusto.sh")" = "$(sed -n '/^lanza)/,/^para)/p' "$KITC/summit_ab_robusto.sh")" ] \
      && [ "$(sed -n '/^para)/,/^corre)/p' "$KITC/summit_ab_robusto.sh" | sed -n '2p' | grep -c '^  : > "\$PARA_F"')" = 1 ] && [ "$(sed -n '/^para)/,/^corre)/p' "$KITC/summit_ab_robusto.sh" | grep -c 'kill -TERM -- -"\$KP"')" = 1 ] \
      && [ "$(sed -n '/^para)/,/^corre)/p' "$KITC/summit_ab_robusto.sh" | grep -v '^ *#' | grep -c 'kill -INT -- -"\$(cat \$PIDF)"')" = 0 ] && echo 1 || echo 0)
ok "1d · las variables nacen apagadas (AJUSTE_NODO 0, AJUSTE_AXIAL 0), alinear() sólo se llama desde alinea_parada() y la travesía sólo mira la marca dentro de «corre» (EN_CORRE nace en 0)" \
   $(grep -q 'AJUSTE_NODO=${AJUSTE_NODO:-0}; AJUSTE_AXIAL=${AJUSTE_AXIAL:-0};' "$KITC/summit_ab_robusto.sh" && [ "$(grep -c '^ *if ! alinear ' "$KITC/summit_ab_robusto.sh")" = 0 ] && [ "$(grep -c 'if ! alinea_parada "\$EJE" 1.5; then' "$KITC/summit_ab_robusto.sh")" = 1 ] \
      && grep -q '^PARA_F=\$AB/para_pedido; EN_CORRE=0 ' "$KITC/summit_ab_robusto.sh" && [ "$(grep -c '^  EN_CORRE=1; rm -f "\$PARA_F"' "$KITC/summit_ab_robusto.sh")" = 1 ] && echo 1 || echo 0)
fi

if [[ "$SOLO" == *" 2 "* ]]; then
echo; echo "##### 2 · APAGADO (por defecto) y sin PARA el candidato hace lo mismo que el guion B"
norma() { sed -E -e "s#$1#RB#g" -e 's/^[0-9]{2}:[0-9]{2}:[0-9]{2} //' -e 's/[0-9]+([.][0-9]+)? ?s\b/N s/g' -e 's/\+[0-9]+s/+Ns/g' "$1/run.log"; }
par_bc() { # par_bc NOMBRE "VARS sólo para C" ARGS de caso18 desde GUION_NAV
  local n=$1 mas=$2; shift 2
  caso18 "B_$n" viejo "$@"; local RV=$RC DV=$RB
  caso18 "C_$n" nuevo "$@" $mas; local RN=$RC DN=$RB a b c d
  a=$(si diff <(manda "$DV") <(manda "$DN")); b=$(si diff <(mueve "$DV") <(mueve "$DN"))
  c=$([ -n "$(finl "$DV/salida.txt")" ] && [ "$(finl "$DV/salida.txt")" = "$(finl "$DN/salida.txt")" ] && echo 1 || echo 0)
  d=$(diff <(norma "$DV") <(norma "$DN") | grep -c '^[<>]')
  ok "2 · $n${mas:+ (C con $mas)}: al robot se le manda LO MISMO con B y con C (órdenes $a · lo que recibe el robot de palo $b · línea FIN $c · código $RV/$RN), C no lanza el programa y no deja la marca de PARA" \
     $([ "$a$b$c" = 111 ] && [ "$RV" = "$RN" ] && [ "$(llam "$DN")" = 0 ] && [ ! -e "$DN/ajuste_llamadas.log" ] && [ ! -e "$DN/ab/para_pedido" ] && [ "$(manda "$DN" | grep -c "action send_goal")" -ge 1 ] && echo 1 || echo 0) \
     "· $(manda "$DN" | grep -c "action send_goal") objetivos · $(ngiros "$DN") giros · líneas distintas del registro sin horas: $d"
  [ "$d" = 0 ] || diff <(norma "$DV") <(norma "$DN") | grep '^[<>]' | head -6 | cut -c1-200 | sed 's/^/      /'
  PAR_DV=$DV
}
par_bc recto    ""               SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2
par_bc t8       ""               SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8; GIROS_B8=$(giros "$PAR_DV")
par_bc t20      ""               SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=20
par_bc laser8   ""               SUCCEEDED,SUCCEEDED si - 0 - -- PALO_YAW_ERR=8
par_bc axial_solo "AJUSTE_AXIAL=1" SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8
par_bc paso     ""               ABORTED_A15,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80 PALO_YAW_ERR=8
par_bc decide   ""               SUCCEEDED,SUCCEEDED si cruza 1 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8 DECISION_ESPERA=20
printf 'import sys\nprint("hace 0.2 s (latido de palo)")\n' > "$S/latido_edad.py"     # el latido de pega no entiende «edad»: se quedaría esperando
seco_de() { local n=$1 kd=$2; shift 2; RB=$S/$n; robot_crea "$RB" "$kd" real; latido_inicia "$RB"
  ( cd "$RB" && timeout -k 5 90 env HOME="$RB" bash -c '. "$HOME/entorno_palo.sh"; exec env "$@"' _ LATIDO_PY="$S/latido_edad.py" "$@" bash "$RB/summit_ab_robusto.sh" seco B 2>&1 ) \
    | sed -E -e "s#$RB#RB#g" -e 's/de hace -?[0-9.]+ s/de hace N s/g' -e 's/edad -?[0-9.]+ s/edad N s/g' | grep -v -e '^=== comprobación' -e '^reloj' -e '^carga' > "$S/$n.seco.txt"; latido_para "$RB"; }
seco_de seco_B "$VIEJO" CRUCE_MODO=nav2; seco_de seco_C "$KITC" CRUCE_MODO=nav2
seco_de seco_C1 "$KITC" CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY="$PALO" AJUSTE_AXIAL=1; seco_de seco_C2 "$KITC" CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY=/no_existe/ajuste_parada.py
seco_de seco_C3 "$KITC" AJUSTE_NODO=1 AJUSTE_PY="$PALO" AJUSTE_AXIAL=1; seco_de seco_C0 "$KITC"
ok "2 · «seco» apagado dice lo mismo con B y con C ($(wc -l < "$S/seco_C.seco.txt") líneas comparadas)" $([ -s "$S/seco_B.seco.txt" ] && diff -q "$S/seco_B.seco.txt" "$S/seco_C.seco.txt" > /dev/null && echo 1 || echo 0)
ok "2 · «seco» con AJUSTE_NODO=1 añade UNA línea con el programa, su huella, el modo axial y el tope; si falta el programa lo dice; y con el cruce por láser dice que el avance NO se usa" \
   $([ "$(diff "$S/seco_C.seco.txt" "$S/seco_C1.seco.txt" | grep -c '^[<>]')" = 1 ] && diff "$S/seco_C.seco.txt" "$S/seco_C1.seco.txt" | grep -q -E "^> ajuste        ajuste_palo.py [0-9a-f]{12} · axial 1 · tope 80 s$" && diff "$S/seco_C.seco.txt" "$S/seco_C2.seco.txt" | grep -q "^> ajuste        FALTA /no_existe/ajuste_parada.py" \
      && [ "$(diff "$S/seco_C0.seco.txt" "$S/seco_C3.seco.txt" | grep -c '^[<>]')" = 1 ] && diff "$S/seco_C0.seco.txt" "$S/seco_C3.seco.txt" | grep -q -E "^> ajuste        ajuste_palo.py [0-9a-f]{12} · axial 1 \(NO se usa: sólo con el cruce por Nav2\) · tope 80 s$" && echo 1 || echo 0) \
   "· $(diff "$S/seco_C.seco.txt" "$S/seco_C1.seco.txt" | grep '^>' | cut -c1-90)"
fi
[ -n "${GIROS_B8:-}" ] || { caso18 B_t8ref viejo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8; GIROS_B8=$(giros "$RB"); }

if [[ "$SOLO" == *" 3 "* ]]; then
echo; echo "##### 3 · ENCENDIDO (AJUSTE_NODO=1): qué hace el guion con cada resultado del programa"
c_ok8 c_ok8
ok "3a · el programa alinea (código 0): el guion NO manda pulsos de alinear(), sigue al corte y llega a B; una sola llamada; no queda ajuste_hijo.pid" $(v_ok) "· $(finl "$RB/salida.txt" | cut -c1-60)"
ok "3b · lo llama con el punto de la parada, el eje, la tolerancia 1,5°, --sobre 5.7 (cruce por Nav2), los temas del guion, su propio pid como padre y la salida en la carpeta de la travesía; sin --axial" $(v_args) "· $(linea_llam "$RB" | sed -E 's/.* argv //' | cut -c1-150)"
ok "3c · el programa corre en su propia sesión y grupo de procesos (su grupo = su sesión, y no es el grupo del guion)" $(v_grupo) "· pid $(campo "$RB" pid) · grupo $(campo "$RB" pgid) · sesión $(campo "$RB" sid) · grupo del guion $(campo "$RB" pgid_padre)"
ok "3d · al volver el programa el guion manda SU cero antes de nada (2 ceros hasta la primera petición a AMCL: el del despachador y el del corte)" $(v_ceros) "· ceros $(ceros_tras "$RB")"
ok "3e · el orden en el registro: paso 2 → resultado del programa → corte" $(v_orden)
c_axial c_axial
ok "3f · con AJUSTE_AXIAL=1 y cruce por Nav2 pasa --axial (y el rótulo del paso 2 lo dice); el robot de palo queda en el punto pedido" $([ "$RC" = 0 ] && [[ "$(linea_llam "$RB")" == *" --axial "* ]] && grep -q "con ajuste_parada.py y ajuste a lo largo del eje" "$RB/run.log" && [ "$(llam "$RB")" = 1 ] && echo 1 || echo 0)
c_laser c_laser
ok "3g · con cruce por LÁSER no pasa --sobre (la regla de 5,7° es sólo del cruce por Nav2)" $(v_laser) "· $(finl "$RB/salida.txt" | cut -c1-60)"
c_laser_ax c_laser_ax
ok "3g2 · con cruce por LÁSER y AJUSTE_AXIAL=1 NO pasa --axial y lo dice (el cruce por láser no tiene en cuenta dónde paró: el avance repetiría el fallo del 29-oct)" $(v_laser_ax) "· $(linea_llam "$RB" | sed -E 's/.* argv //' | cut -c1-110)"
c_no4 c_no4
ok "3h · el programa no alinea (código 1) y quedan 4°: el guion decide como hoy con el rumbo de AMCL (≤ 5,7°: sigue), sin pulsos de alinear()" $(v_sigo4)
c_no8 c_no8
ok "3i · el programa no alinea y quedan 8°: «sin alinear», vuelve a vano_antes, lo reintenta (3 llamadas) y acaba NO_CRUZA sin mandar el objetivo a B" $(v_no8) "· $(finl "$RB/salida.txt" | cut -c1-70)"
c_seg4 c_seg4
ok "3j · parada de seguridad del programa (código 2) con 4°: igual que el código 1, decide con el rumbo de AMCL" $(v_sigo4)
c_modo8 c_noemp no_empieza
ok "3k · el programa no pudo empezar (código 3): el guion alinea con alinear(), con los MISMOS pulsos que el guion B" $(v_respaldo) "· giros $(giros "$RB")"
c_modo8 c_sinjson sin_json
ok "3l · sale con 0 pero SIN resultado escrito: no se le cree; alinear() de siempre" $(v_respaldo)
c_modo8 c_distinto distinto
ok "3m · el resultado escrito (0) no coincide con la salida del proceso (1): no se le cree; alinear() de siempre" $(v_respaldo)
c_modo8 c_revienta revienta
ok "3n · el programa revienta (python sale con 1, sin resultado): alinear() de siempre" $(v_respaldo)
T0=$(date +%s); c_sordo8 c_sordo; DT=$(( $(date +%s) - T0 ))
ok "3o · el programa se cuelga y no atiende señales: el tope (2 s) lo corta, a los 5 s lo mata, y el guion alinea con alinear(); no queda vivo" $([ "$(v_respaldo)" = 1 ] && grep -q "salida 137" "$RB/run.log" && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && [ "$DT" -lt 60 ] && echo 1 || echo 0) "· el caso entero $DT s"
c_tope8 c_tope
ok "3o2 · el programa se pasa del tope (2 s) y SÍ atiende la señal del tope (escribe código 4, pero la salida es 124): no es un PARA; el guion alinea con alinear()" $([ "$(v_respaldo)" = 1 ] && grep -q "salida 124" "$RB/run.log" && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && echo 1 || echo 0)
c_falta8 c_falta
ok "3p · no está el fichero del programa: lo dice y alinea con alinear(); ninguna llamada" $([ "$RC" = 0 ] && [ "$(llam "$RB")" = 0 ] && grep -q "ajuste: falta /no_existe/ajuste_parada.py · alineo como siempre" "$RB/run.log" && [ "$(giros "$RB")" = "$GIROS_B8" ] && echo 1 || echo 0)
c_modo8 c_cortado cortado
ok "3q · el programa sale CORTADO por una señal (salida 4 y código 4) sin que nadie pidiera el PARA: la travesía ACABA ahí (PARADO_A_MANO), sin pulsos, sin otro objetivo y sin alinear()" $(v_cortado) "· $(finl "$RB/salida.txt" | cut -c1-50) · código $RC"
c_modo8 c_cortado_sj cortado_sin_json
ok "3r · sale con 4 y SIN resultado escrito: igual, la travesía acaba ahí" $(v_cortado)
c_modo8 c_muere_int muere_int
ok "3s · el programa muere por INT antes de atender señales (salida 130, sin resultado): igual, la travesía acaba ahí" $([ "$(v_cortado)" = 1 ] && grep -q "salida 130" "$RB/run.log" && echo 1 || echo 0)
c_modo8 c_muere_term muere_term
ok "3s2 · el programa muere por TERM (salida 143, sin resultado): igual, la travesía acaba ahí" $([ "$(v_cortado)" = 1 ] && grep -q "salida 143" "$RB/run.log" && echo 1 || echo 0)
c_navcolg c_navcolg
ok "3t · el objetivo de Nav2 a la parada NO acabó por sí mismo (lo cortó el tope de su cliente) y el robot está dentro del umbral: el guion CANCELA los objetivos (3 peticiones) ANTES de lanzar el programa" $(v_navcolg) "· cancelaciones antes del programa: $(cancel_antes "$RB")"
fi

# --- PARAR: un caso genérico ------------------------------------------------------------------------------------------
# para_caso NOMBRE KIT lanza|corre ESPERA ACCION GUION_NAV -- VAR=valor…
#   ESPERA (cuándo se actúa): mov = el programa de palo está «moviendo» · giro = primer pulso de alinear() · obj = primer
#     objetivo de Nav2 mandado · corte = marca del corte escrita · decision = esperando la decisión · fin = la travesía acabó
#   ACCION: para (bash guion para) · TERM | KILL (señal sólo al guion) · nada
#   Delante, si hace falta: SOMBRA=si (acuse a los 2 s) · PRE='orden' (tras crear el robot) · PARA_ENV='VAR=valor' (sólo para
#     «para») · ESPERA_FIN=n (cuartos de segundo que se espera a que la travesía acabe sola; 80)
#   Deja: RB · PK (pid del guion) · T1 (instante de la acción) · T2 (cuando volvió) · LOGK · RESK · EVENTO · SOLO_ACABO (1 = la
#     travesía acabó sin que el banco la matara) · SIGIGN y SIGCGT (señales ignoradas y atendidas por el guion, de /proc)
espera_muere() { local i; for i in $(seq 1 "${2:-60}"); do kill -0 "$1" 2>/dev/null || return 0; sleep 0.25; done; return 1; }
corta_lanza() { local g; g=$(cat "$RB/lanza_sesion.pid" 2>/dev/null); case "$g" in ''|*[!0-9]*) ;; *) kill -- -"$g" 2>/dev/null;; esac; wait "$PLJ" 2>/dev/null; }
para_caso() {
  local nombre=$1 kd=$2 como=$3 espera=$4 accion=$5 guion=$6 i; shift 7
  RB=$S/$nombre; robot_crea "$RB" "$kd" real; echo "$guion" | tr ',' '\n' > "$RB/nav_guion.txt"
  local M=$RB/ab/CORTE_ALINEADO.json
  [ -n "${PRE:-}" ] && eval "$PRE"
  latido_inicia "$RB"
  if [ "${SOMBRA:-no}" = si ]; then ( while [ ! -f "$M" ] && [ ! -f "$RB/FIN_LATIDO" ]; do sleep 0.3; done; sleep 2; [ -f "$M" ] && echo '{"acuse": "de palo"}' > "$M.acuse" ) & fi
  if [ "$como" = lanza ]; then
    ( cd "$RB" && exec setsid env HOME="$RB" bash -c 'echo $$ > "$HOME/lanza_sesion.pid"; . "$HOME/entorno_palo.sh"; exec env "$@"' _ CORTE_MARCA="$M" SIN_ACUSE_PARA=1 "$@" \
        python3 -c 'import os, signal, sys; signal.signal(signal.SIGINT, signal.SIG_DFL); os.execvp(sys.argv[1], sys.argv[1:])' \
        bash "$RB/summit_ab_robusto.sh" lanza B > "$RB/lanza.txt" 2>&1 < /dev/null ) & PLJ=$!     # «lanza» arranca con INT SIN ignorar, como por ssh
    LOGK=$RB/ab/robusto_ultimo/log.txt; RESK=$RB/ab/robusto_ultimo/resultado.txt
    for i in $(seq 1 40); do [ -s "$RB/ab/robusto.pid" ] && break; sleep 0.25; done; PK=$(cat "$RB/ab/robusto.pid" 2>/dev/null)
  else
    ( cd "$RB" && exec setsid env HOME="$RB" bash -c '. "$HOME/entorno_palo.sh"; exec env "$@"' _ RUN="$RB/run" LOG="$RB/run.log" CORTE_MARCA="$M" SIN_ACUSE_PARA=1 "$@" \
        bash "$RB/summit_ab_robusto.sh" corre B > "$RB/salida.txt" 2>&1 < /dev/null ) & PLJ=$!
    LOGK=$RB/run.log; RESK=$RB/run/resultado.txt; PK=$PLJ
  fi
  EVENTO=0
  for i in $(seq 1 280); do
    case "$espera" in
      mov) grep -q " MOVIENDO" "$RB/ajuste_llamadas.log" 2>/dev/null && EVENTO=1;;
      giro) grep -q " GIRO " "$RB/movimientos.log" 2>/dev/null && EVENTO=1;;
      obj) grep -q " OBJETIVO 1 " "$RB/movimientos.log" 2>/dev/null && EVENTO=1;;
      corte) [ -f "$M" ] && EVENTO=1;;
      decision) [ -f "$M.espera_decision" ] && EVENTO=1;;
      fin) grep -q "=== FIN" "$LOGK" 2>/dev/null && EVENTO=1;;
    esac
    [ $EVENTO = 1 ] && break; sleep 0.25
  done
  [ "$espera" = fin ] || sleep 0.3
  SIGIGN=$(awk '/^SigIgn/ {print $2}' "/proc/$PK/status" 2>/dev/null); SIGCGT=$(awk '/^SigCgt/ {print $2}' "/proc/$PK/status" 2>/dev/null)
  SIGIGN_L=$(awk '/^SigIgn/ {print $2}' "/proc/$(cat "$RB/lanza_sesion.pid" 2>/dev/null)/status" 2>/dev/null)
  T1=$(date +%s.%N)
  case "$accion" in
    para) ENT ${PARA_ENV:-} bash "$RB/summit_ab_robusto.sh" para > "$RB/para.txt" 2>&1;;
    TERM|KILL) kill -"$accion" "$PK";;
  esac
  T2=$(date +%s.%N); SOLO_ACABO=1
  TR=$(python3 -c "import os, sys; print('%.3f' % os.path.getmtime(sys.argv[1]) if os.path.exists(sys.argv[1]) else sys.argv[2])" "$RB/ab/para_pedido" "$T1")
  case "$PK" in ''|*[!0-9]*) ;; *) espera_muere "$PK" "${ESPERA_FIN:-80}" || { SOLO_ACABO=0; kill -TERM -- -"$PK" 2>/dev/null; sleep 1; kill -KILL -- -"$PK" 2>/dev/null; };; esac
  sleep 0.5; latido_para "$RB"
  if [ "$como" = lanza ]; then corta_lanza; else wait "$PLJ" 2>/dev/null; fi
  # el programa de palo, si quedó colgado tras un caso roto a propósito: su grupo, por su pid apuntado (nunca por nombre)
  for i in $(grep " LLAMADA " "$RB/ajuste_llamadas.log" 2>/dev/null | sed -E 's/.* pgid ([0-9]+) .*/\1/'); do kill -KILL -- -"$i" 2>/dev/null; done
  i=$(cat "$RB/ab/robusto_hijo.pid" 2>/dev/null); case "$i" in ''|*[!0-9]*) ;; *) kill -KILL -- -"$i" 2>/dev/null;; esac     # y el cliente de un objetivo colgado
  echo "      [$nombre] $como · $espera → $accion · evento $EVENTO · acabó sola $SOLO_ACABO · FIN a los $(tfin) s · «$accion» volvió a los $(menos "$T2" "$T1" 999) s · órdenes de movimiento tras la acción: $(n_mov_tras "$RB" "$TR") · $(grep "=== FIN" "$LOGK" 2>/dev/null | tail -1 | sed -E 's/^[0-9:]+ //' | cut -c1-60)"
}
tfin() { [ -f "$RESK" ] && python3 -c "import os, sys; print('%.2f' % (os.path.getmtime(sys.argv[1]) - float(sys.argv[2])))" "$RESK" "$T1" || echo nan; }
# la travesía acabó PARADO_A_MANO, POR SÍ MISMA, sin mandar ninguna orden de movimiento ni lanzar el programa tras el PARA, y sin dejar nada vivo
v_parado() { [ "$EVENTO" = 1 ] && grep -q "=== FIN: PARADO_A_MANO" "$LOGK" 2>/dev/null && [ "$SOLO_ACABO" = 1 ] && [ "$(n_mov_tras "$RB" "$TR")" = 0 ] && [ "$(n_prog_tras "$RB" "$TR")" = 0 ] \
               && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && [ ! -e "$RB/ab/ajuste_hijo.pid" ] && ! grep -q "vuelvo a vano_antes" "$LOGK" && echo 1 || echo 0; }
v_senal() { local ts; ts=$(t_de "$RB" "SEÑAL"); [ -n "$ts" ] && menos "$ts" "$T1" 2.0 > /dev/null && echo 1 || echo 0; }     # al programa le llegó la señal en menos de 2 s
d_par() { echo "· FIN a los $(tfin) s · la marca, a los $(menos "$TR" "$T1" 99) s · órdenes de movimiento tras el PARA: $(n_mov_tras "$RB" "$TR") · programas lanzados tras el PARA: $(n_prog_tras "$RB" "$TR")"; }
VP="CRUCE_MODO=nav2 PALO_YAW_ERR=8 AJUSTE_NODO=1 AJUSTE_PY=$PALO PALO_AJUSTE=cuelga"
k_mov()      { para_caso "$1" "${4:-$NUEVO}" "$2" mov "$3" SUCCEEDED,SUCCEEDED -- $VP ${5:-}; }                         # el programa moviendo
# en un tramo de Nav2. PALO_CANCELA=1: el cancel_goal de mentira acaba el objetivo colgado como CANCELED, como haría Nav2
k_obj()      { PARA_ENV="PALO_CANCELA=1 ${PARA_ENV:-}" para_caso "$1" "${3:-$NUEVO}" "$2" obj para CUELGA,CUELGA -- CRUCE_MODO=nav2 PALO_CANCELA=1 ${4:-}; }
como_acabo_obj() { grep -o -e "OBJETIVO_CORTADO_POR_SEÑAL" -e "OBJETIVO_CANCELADO" "$RB/movimientos.log" | sort | uniq -c | awk '{printf "%s×%s ", $2, $1}'; }
k_giro()     { para_caso "$1" "${3:-$NUEVO}" "$2" giro para SUCCEEDED,SUCCEEDED -- CRUCE_MODO=nav2 PALO_YAW_ERR=60 CORTE_ESPERA=3; }   # en los pulsos de alinear()
k_cruce()    { SOMBRA=si para_caso "$1" "$NUEVO" corre corte para SUCCEEDED,SUCCEEDED -- PALO_YAW_ERR=0; }           # antes del cruce por láser
k_decision() { SOMBRA=si PARA_ENV="PARA_ESPERA=6" para_caso "$1" "$NUEVO" lanza decision para SUCCEEDED,SUCCEEDED -- CRUCE_MODO=nav2 DECISION_ESPERA=60; }
k_marca()    { SOMBRA=si PRE=': > "$RB/ab/para_pedido"' para_caso "$1" "$NUEVO" corre fin nada SUCCEEDED,SUCCEEDED -- CRUCE_MODO=nav2; }
v_marca()    { [ "$EVENTO" = 1 ] && grep -q "LLEGÓ a B" "$LOGK" 2>/dev/null && [ ! -e "$RB/ab/para_pedido" ] && echo 1 || echo 0; }
v_cruce()    { [ "$(v_parado)" = 1 ] && [ "$(grep -c CRUZA_VANO "$RB/movimientos.log")" = 0 ] && grep -q -- "--- 2b) corte" "$LOGK" && echo 1 || echo 0; }
v_decision() { [ "$(v_parado)" = 1 ] && python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) < 5.0 else 1)" "$(tfin)" 2>/dev/null && echo 1 || echo 0; }
k_pidviejo() {   # un proceso AJENO cuyo pid está en ajuste_hijo.pid: con otra hora de arranque no se toca; con la suya, sí
  RB=$S/$1; robot_crea "$RB" "$NUEVO" real
  setsid timeout 300 sleep 300 & PX=$!; sleep 0.3
  echo "$PX 1" > "$RB/ab/ajuste_hijo.pid"; ENT bash "$RB/summit_ab_robusto.sh" para > "$RB/para1.txt" 2>&1; sleep 0.5
  PV_A=$(kill -0 "$PX" 2>/dev/null && echo 1 || echo 0)
  echo "$PX $(ini_de "$PX")" > "$RB/ab/ajuste_hijo.pid"; ENT bash "$RB/summit_ab_robusto.sh" para > "$RB/para2.txt" 2>&1; sleep 1
  PV_B=$(kill -0 "$PX" 2>/dev/null && echo 0 || echo 1)
  kill -TERM -- -"$PX" 2>/dev/null; wait "$PX" 2>/dev/null
}

if [[ "$SOLO" == *" 4 "* ]]; then
echo; echo "##### 4 · PARAR: qué manda el guion DESPUÉS de un PARA (no basta con mirar cómo acaba)"
k_mov p_mov_l lanza para
ok "4a · PARA a mano con el programa moviendo (travesía lanzada con «lanza»): al programa le llega la señal en menos de 2 s, la travesía acaba PARADO_A_MANO por sí misma y NO manda nada después (ni objetivo, ni pulso, ni otro programa)" $([ "$(v_parado)" = 1 ] && [ "$(v_senal)" = 1 ] && echo 1 || echo 0) "$(d_par) · señal al programa a los $(menos "$(t_de "$RB" "SEÑAL")" "$T1" 99) s"
ok "4a2 · «para» vuelve cuando la travesía ya escribió su FIN (no quedan robusto.pid ni ajuste_hijo.pid)" $([ ! -e "$RB/ab/robusto.pid" ] && [ ! -e "$RB/ab/ajuste_hijo.pid" ] && python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) <= float(sys.argv[2]) - float(sys.argv[3]) + 0.05 else 1)" "$(tfin)" "$T2" "$T1" && echo 1 || echo 0) "· «para» tardó $(menos "$T2" "$T1" 999) s"
ok "4b · una travesía lanzada con «lanza» (que arranca con INT sin ignorar, como por ssh) tiene la señal INT IGNORADA y la TERM atendida (por eso la INT de «para» del guion B no le hacía nada)" \
   $(python3 -c "import sys; i = int(sys.argv[1], 16); c = int(sys.argv[2], 16); l = int(sys.argv[3], 16); sys.exit(0 if (i >> 1) & 1 and (c >> 14) & 1 and not (c >> 1) & 1 and not (l >> 1) & 1 else 1)" "${SIGIGN:-0}" "${SIGCGT:-0}" "${SIGIGN_L:-ff}" 2>/dev/null && echo 1 || echo 0) "· travesía: SigIgn ${SIGIGN:-?} · SigCgt ${SIGCGT:-?} · el «lanza» que la lanzó: SigIgn ${SIGIGN_L:-?} (INT sin ignorar)"
k_mov p_mov_term lanza TERM
ok "4c · una señal TERM sólo al guion, sin «para»: su trampa corta el programa en menos de 2 s y acaba PARADO_A_MANO sin mandar nada después" $([ "$(v_parado)" = 1 ] && [ "$(v_senal)" = 1 ] && echo 1 || echo 0) "$(d_par)"
k_mov p_mov_kill lanza KILL
ok "4d · el guion muere de golpe (KILL, sin trampa): el programa ve que su padre ha muerto y para solo en menos de 2 s; no queda nada vivo" \
   $(ts=$(t_de "$RB" "PADRE_MUERTO"); [ -n "$ts" ] && menos "$ts" "$T1" 2.0 > /dev/null && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && [ "$(n_mov_tras "$RB" "$TR")" = 0 ] && echo 1 || echo 0) "· a los $(menos "$(t_de "$RB" "PADRE_MUERTO")" "$T1" 99) s"
k_mov p_mov_c corre para
ok "4e · sin robusto.pid (guion lanzado con «corre»: «para» no puede mandarle la señal): «para» corta el programa en menos de 2 s y la travesía ACABA SOLA como PARADO_A_MANO, sin mandar nada después" $([ "$(v_parado)" = 1 ] && [ "$(v_senal)" = 1 ] && echo 1 || echo 0) "$(d_par)"
k_obj p_obj_l lanza
ok "4f · PARA en un tramo de Nav2 (programa apagado, «lanza»): acaba PARADO_A_MANO y no manda otro objetivo" $(v_parado) "$(d_par) · el cliente del objetivo acabó por: $(como_acabo_obj)"
k_obj p_obj_c corre
ok "4g · lo mismo sin robusto.pid («corre»: sólo la marca): cuando el cancel de «para» acaba el objetivo, la travesía NO manda el segundo y acaba sola" $([ "$(v_parado)" = 1 ] && [ "$(nobj "$RB")" = 1 ] && echo 1 || echo 0) "$(d_par) · objetivos mandados en total: $(nobj "$RB") · el cliente del objetivo acabó por: $(como_acabo_obj)"
k_giro p_giro_l lanza
ok "4h · PARA en mitad de los pulsos de alinear() (programa apagado, «lanza»): ni un pulso más" $(v_parado) "$(d_par) · pulsos en total: $(ngiros "$RB")"
k_giro p_giro_c corre
ok "4i · lo mismo sin robusto.pid («corre»: sólo la marca): ni un pulso más y acaba sola" $(v_parado) "$(d_par) · pulsos en total: $(ngiros "$RB")"
k_giro b_giro_l lanza "$VIEJO"; NB=$(n_mov_tras "$RB" "$TR")
ok "4j · EL OTRO LADO, con el guion B en vigor: el mismo PARA en mitad de los pulsos SÍ deja salir pulsos después (así se sabe que esta comprobación ve el fallo)" $([ "$NB" -ge 1 ] && grep -q "=== FIN: PARADO_A_MANO" "$LOGK" && echo 1 || echo 0) "· pulsos mandados tras el PARA con el guion B: $NB · FIN a los $(tfin) s"
if [ -f "$KITC1/summit_ab_robusto.sh" ]; then
k_mov c1_mov_l lanza para "$KITC1" PALO_CORTE=2; N1=$(n_mov_tras "$RB" "$T1" 0)
ok "4k · EL OTRO LADO, con el candidato C v1 (y su programa, que al cortarlo salía con 2): tras un PARA con el programa moviendo SÍ mandaba otro objetivo (el defecto que encontró la revisión)" $([ "$N1" -ge 1 ] && grep -q "vuelvo a vano_antes" "$LOGK" && echo 1 || echo 0) "· órdenes de movimiento tras el PARA con la v1: $N1 · objetivos en total: $(nobj "$RB")"
fi
k_cruce p_cruce
ok "4l · PARA pedido justo tras el corte, con cruce por LÁSER y sólo la marca: el cruce NO se lanza" $(v_cruce) "$(d_par) · cruces lanzados: $(grep -c CRUZA_VANO "$RB/movimientos.log")"
k_decision p_decision
ok "4m · PARA mientras la travesía espera la decisión («lanza»): acaba PARADO_A_MANO en menos de 5 s (la TERM corre su trampa enseguida)" $(v_decision) "$(d_par)"
k_marca p_marca
ok "4n · una marca de PARA de ANTES no para la travesía siguiente: «corre» la borra al empezar y llega a B" $(v_marca) "· $(grep "=== FIN" "$LOGK" 2>/dev/null | tail -1 | sed -E 's/^[0-9:]+ //' | cut -c1-50)"
k_pidviejo p_pidviejo
ok "4o · ajuste_hijo.pid viejo: si ese pid es ahora OTRO proceso (otra hora de arranque) «para» no lo toca; si es el suyo, lo corta" $([ "$PV_A$PV_B" = 11 ] && echo 1 || echo 0) "· ajeno sigue vivo $PV_A · el suyo cortado $PV_B"
RB=$S/p_sin_nada; robot_crea "$RB" "$NUEVO" real; T0=$(date +%s); ENT bash "$RB/summit_ab_robusto.sh" para > "$RB/para.txt" 2>&1; RCP=$?; DT=$(( $(date +%s) - T0 ))
ok "4p · «para» sin ninguna travesía en marcha: sale con 0, deja la marca, manda sus ceros y no se queda esperando" $([ "$RCP" = 0 ] && [ -e "$RB/ab/para_pedido" ] && [ "$DT" -lt 5 ] && [ "$(grep -c "topic pub --once" "$RB/ros2_llamadas.log")" = 3 ] && grep -q "^parado: " "$RB/para.txt" && echo 1 || echo 0) "· $DT s"
# con cada programa ros2 tardando 1 s (más parecido al robot): el candidato no manda nada tras el PARA; lo que hace el guion B se imprime
ESPERA_FIN=200 PARA_ENV="PALO_ROS2_ARRANQUE=1" k_obj p_obj_lento lanza "$NUEVO" PALO_ROS2_ARRANQUE=1
ok "4q · PARA en un tramo de Nav2 con cada programa ros2 tardando 1 s: el candidato acaba PARADO_A_MANO y no manda otro objetivo" $(v_parado) "$(d_par)"
ESPERA_FIN=200 PARA_ENV="PALO_ROS2_ARRANQUE=1" k_obj b_obj_lento lanza "$VIEJO" PALO_ROS2_ARRANQUE=1
echo "INFO  4q · el mismo caso con el guion B en vigor: órdenes de movimiento empezadas tras el PARA: $(n_mov_tras "$RB" "$TR") · objetivos en total: $(nobj "$RB") · FIN a los $(tfin) s (depende de los tiempos; en el robot no está medido)"
fi

if [[ "$SOLO" == *" 5 "* ]]; then
echo; echo "##### 5 · EL OTRO LADO: versiones del candidato rotas a propósito; cada comprobación tiene que FALLAR con la suya"
rota() { ok "5 · $1 → la comprobación «$2» FALLA con la versión rota, como debe" $([ "$3" = 0 ] && echo 1 || echo 0); }
muta "$S/m1" '  rm -f "$AB/ajuste_hijo.pid"\n  para_base\n' '  rm -f "$AB/ajuste_hijo.pid"\n'; NUEVO=$S/m1; c_ok8 m1_ok8; rota "M1 sin el cero del guion tras el programa" 3d "$(v_ceros)"
muta "$S/m2" '  if [ -n "$cod" ] && [ "$cod" = "$rc" ]; then\n    case "$cod" in' '  if true; then\n    case "$rc" in'; NUEVO=$S/m2; c_modo8 m2_sinjson sin_json; rota "M2 se fía de la salida del proceso sin mirar el resultado escrito" 3l "$(v_respaldo)"
c_modo8 m2_revienta revienta; rota "M2 (python que revienta sale con 1: lo tomaría por «no alineado»)" 3n "$(v_respaldo)"
muta "$S/m3" 'pid=$!; echo "$pid $(inicio_de $pid)" > "$AB/ajuste_hijo.pid"' 'pid=$!'; NUEVO=$S/m3; ESPERA_FIN=32 k_mov m3_mov_c corre para; rota "M3 no apunta el pid del programa («para» no puede cortarlo)" 4e "$([ "$(v_parado)" = 1 ] && [ "$(v_senal)" = 1 ] && echo 1 || echo 0)"
muta "$S/m4" "trap 'corta_ajuste; say" "trap 'say"; NUEVO=$S/m4; k_mov m4_term lanza TERM; rota "M4 la trampa de señales no corta el programa" 4c "$([ "$(v_parado)" = 1 ] && [ "$(v_senal)" = 1 ] && echo 1 || echo 0)"
muta "$S/m5" '  setsid timeout -k 5' '  timeout -k 5'; NUEVO=$S/m5; c_ok8 m5_ok8; rota "M5 sin setsid (el programa no tiene sesión propia)" 3c "$(v_grupo)"
muta "$S/m6" '  [ "${CRUCE_MODO:-laser}" = nav2 ] && extra="$extra --sobre 5.7"' '  extra="$extra --sobre 5.7"'; NUEVO=$S/m6; c_laser m6_laser; rota "M6 pasa --sobre también con cruce por láser" 3g "$(v_laser)"
muta "$S/m7" '      1|2) return 1;;' '      1|2|3) return 1;;'; NUEVO=$S/m7; c_modo8 m7_noemp no_empieza; rota "M7 trata «no pudo empezar» como «no alineado» (sin alinear() de respaldo)" 3k "$(v_respaldo)"
muta "$S/m8" '  corta_ajuste                                    # (candidato C) el programa de ajuste, si está en marcha\n' ''; NUEVO=$S/m8; ESPERA_FIN=32 k_mov m8_mov_c corre para; rota "M8 «para» no corta el programa" 4e "$([ "$(v_parado)" = 1 ] && [ "$(v_senal)" = 1 ] && echo 1 || echo 0)"
muta "$S/m9" '  [ "${AJUSTE_NODO:-0}" = 1 ] || { alinear "$eje" "$tol"; return $?; }\n' ''; NUEVO=$S/m9
caso18 m9_off nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8 AJUSTE_PY=$PALO PALO_AJUSTE=ok; rota "M9 lanza el programa aunque AJUSTE_NODO esté apagado" "2 (C no lanza el programa)" "$([ "$(llam "$RB")" = 0 ] && echo 1 || echo 0)"
muta "$S/m10" '  si_para_pedido                                  # (candidato C) con un PARA pedido no se manda otro objetivo\n' ''; NUEVO=$S/m10; ESPERA_FIN=48 k_obj m10_obj_c corre; rota "M10 vigilado() no mira la marca (manda el segundo objetivo tras el PARA)" 4g "$([ "$(v_parado)" = 1 ] && [ "$(nobj "$RB")" = 1 ] && echo 1 || echo 0)"
muta "$S/m11" '    si_para_pedido                                # (candidato C) con un PARA pedido no se manda otro pulso\n' ''; NUEVO=$S/m11; k_giro m11_giro_c corre; rota "M11 alinear() no mira la marca (sigue mandando pulsos tras el PARA)" 4i "$(v_parado)"
muta "$S/m12" '  case "$rc" in 4|130|143)' '  case "$rc" in 444)'; NUEVO=$S/m12; c_modo8 m12_cortado cortado; rota "M12 no trata la salida 4 como corte (alinearía con alinear() o volvería a navegar)" 3q "$(v_cortado)"
c_modo8 m12_muere muere_int; rota "M12 (programa muerto por INT, salida 130)" 3s "$(v_cortado)"
muta "$S/m13" '*) kill -TERM -- -"$KP" 2>/dev/null;; esac' '*) kill -INT -- -"$KP" 2>/dev/null;; esac'; NUEVO=$S/m13; k_decision m13_decision; rota "M13 «para» manda INT (ignorada) en vez de TERM: la travesía sigue esperando hasta la segunda señal" 4m "$(v_decision)"
muta "$S/m14" '  : > "$PARA_F"                                   # (candidato C) lo PRIMERO: con esta marca la travesía no manda nada más\n' ''; NUEVO=$S/m14; ESPERA_FIN=48 k_obj m14_obj_c corre; rota "M14 «para» no deja la marca" 4g "$([ "$(v_parado)" = 1 ] && [ "$(nobj "$RB")" = 1 ] && echo 1 || echo 0)"
muta "$S/m15" '  EN_CORRE=1; rm -f "$PARA_F"     #' '  EN_CORRE=1     #'; NUEVO=$S/m15; k_marca m15_marca; rota "M15 «corre» no borra una marca de antes (la travesía siguiente se pararía sola)" 4n "$(v_marca)"
muta "$S/m16" '    if [ "${CRUCE_MODO:-laser}" = nav2 ]; then extra="$extra --axial"' '    if true; then extra="$extra --axial"'; NUEVO=$S/m16; c_laser_ax m16_laser_ax; rota "M16 pasa --axial también con cruce por láser" 3g2 "$(v_laser_ax)"
muta "$S/m17" 'cancelo los objetivos antes de ajustar"; cancela_todo; }' 'cancelo los objetivos antes de ajustar"; }'; NUEVO=$S/m17; c_navcolg m17_navcolg; rota "M17 no cancela el objetivo que pudo quedar vivo antes de lanzar el programa" 3t "$(v_navcolg)"
muta "$S/m18" '  [ -z "$i" ] || [ "$(inicio_de "$p")" = "$i" ] || return 0\n' ''; NUEVO=$S/m18; k_pidviejo m18_pidviejo; rota "M18 corta_ajuste no mira la hora de arranque (mandaría la señal a un proceso ajeno)" 4o "$([ "$PV_A$PV_B" = 11 ] && echo 1 || echo 0)"
muta "$S/m19" '    si_para_pedido                                # (candidato C) con un PARA pedido no se lanza el cruce\n' ''; NUEVO=$S/m19; k_cruce m19_cruce; rota "M19 no mira la marca antes del cruce por láser (lo lanza tras el PARA)" 4l "$(v_cruce)"
NUEVO=$KITC
fi

echo; echo "procesos del banco que quedan vivos: $(pgrep -fc "[s]ummit_ab_robusto.sh corre|[s]can_latido.py|[c]orre_sombra_robot.py|[a]yudante_ros.py|[a]juste_palo.py|[s]tubs_linux/ros2")"
echo "RESULTADO: $PASA pasan, $FALLA fallan · $(date '+%F %T %Z') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
[ "$FALLA" = 0 ]
