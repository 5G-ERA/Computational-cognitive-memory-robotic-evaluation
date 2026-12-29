#!/bin/bash
# BANCO DE PALO DEL CANDIDATO C (24-dic-2026) · el despachador alinea_parada() del guion del kit. En una máquina Linux SIN ROS.
# Sin ROS, sin red, sin robot, sin gemelo, sin modelos: el «robot» es una carpeta y ros2, pkill y el programa de ajuste
# son de mentira (stubs_linux, ajuste_palo.py). Prueba la LÓGICA del guion: cuándo lanza el programa, con qué argumentos,
# qué hace con cada resultado y cómo lo corta. NO prueba el programa de verdad (ajuste_parada.py) ni la navegación.
#   kit_B = el guion B en vigor (caf3ed1c…) · kit = el candidato C.      SOLO="1 3" corre sólo esas secciones.
set -u
B=$(cd "$(dirname "$0")" && pwd); . "$B/comun.sh"; guardas
VIEJO=$K/kit_B; KITC=$K/kit; NUEVO=$KITC; PALO=$B/ajuste_palo.py
S=$B/corridaC_$(date +%Y%m%d_%H%M%S); mkdir -p "$S"; SOLO=" ${SOLO:-1 2 3 4 5} "
echo "banco de palo del candidato C · $(date '+%F %T %Z') · $S"
echo "$(uname -s) · bash ${BASH_VERSION} · python $(python3 -c 'import sys; print(sys.version.split()[0])') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
echo "guion B $(sha256sum "$VIEJO/summit_ab_robusto.sh" | cut -c1-16) · candidato C $(sha256sum "$KITC/summit_ab_robusto.sh" | cut -c1-16) · programa de palo $(sha256sum "$PALO" | cut -c1-16)"
eval "$(sed -n '/^caso18() {/,/^}/p' "$B/banco_20261223_B.sh")"       # la misma caso18 del banco de palo del guion B
declare -F caso18 > /dev/null || { echo "PARA: no encuentro caso18 en banco_20261223_B.sh"; exit 2; }

giros() { grep " GIRO " "$1/movimientos.log" | awk '{print $3}' | tr '\n' ' '; }
ngiros() { grep -c " GIRO " "$1/movimientos.log"; }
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
nlin() { grep -n -m1 -- "$2" "$1/run.log" | cut -d: -f1; }
fn() { sed -n "/^$2() {/,/^}/p" "$1"; }
menos() { python3 -c "import sys; d = float(sys.argv[1]) - float(sys.argv[2]); print('%.2f' % d); sys.exit(0 if 0 <= d < float(sys.argv[3]) else 1)" "$1" "$2" "$3"; }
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

# --- los casos (cada uno deja RB y RC) y sus comprobaciones (cada una escribe 1 o 0) -----------------------------
ON="CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY=$PALO"
c_ok8()      { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=ok; }
c_axial()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=ok AJUSTE_AXIAL=1; }
c_laser()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- AJUSTE_NODO=1 AJUSTE_PY=$PALO PALO_YAW_ERR=8 PALO_AJUSTE=ok; }
c_no4()      { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=4 PALO_AJUSTE=no; }
c_no8()      { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED,SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=no; }
c_seg4()     { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=4 PALO_AJUSTE=seguridad; }
c_modo8()    { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE="$2"; }
c_sordo8()   { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- $ON PALO_YAW_ERR=8 PALO_AJUSTE=cuelga_sordo AJUSTE_TOPE=2; }
c_falta8()   { caso18 "$1" nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY=/no_existe/ajuste_parada.py PALO_YAW_ERR=8; }
v_ok()    { [ "$RC" = 0 ] && finl "$RB/salida.txt" | grep -q "LLEGÓ a B" && [ "$(ngiros "$RB")" = 0 ] && [ "$(llam "$RB")" = 1 ] && grep -q -- "--- 2) alineo con el eje -89.0° · con ajuste_parada.py" "$RB/run.log" \
              && grep -q "ajuste de palo: OK (código 0) · salida 0" "$RB/run.log" && ! grep -q "alineo como siempre" "$RB/run.log" && [ ! -e "$RB/ab/ajuste_hijo.pid" ] && echo 1 || echo 0; }
v_args()  { local l; l=$(linea_llam "$RB"); [[ "$l" == *" argv --x 1.86 --y -3.52 --eje -89.0 --tol-rumbo 1.5 --sobre 5.7 --cmd /robot/move_base/cmd_vel --odom /robot/robotnik_base_control/odom --padre "*" --salida $RB/run/ajuste_"*.json ]] \
              && [[ "$l" != *"--axial"* ]] && [[ "$l" == *" padre_es_guion 1 "* ]] && echo 1 || echo 0; }
v_grupo() { local g s gp; g=$(campo "$RB" pgid); s=$(campo "$RB" sid); gp=$(campo "$RB" pgid_padre); [ -n "$g" ] && [ "$g" = "$s" ] && [ -n "$gp" ] && [ "$gp" != 0 ] && [ "$g" != "$gp" ] && echo 1 || echo 0; }
v_ceros() { [ "$(ceros_tras "$RB")" = 2 ] && echo 1 || echo 0; }
v_orden() { local a b c; a=$(nlin "$RB" "--- 2) alineo"); b=$(nlin "$RB" "ajuste de palo"); c=$(nlin "$RB" "--- 2b) corte"); [ -n "$a" ] && [ -n "$b" ] && [ -n "$c" ] && [ "$a" -lt "$b" ] && [ "$b" -lt "$c" ] && echo 1 || echo 0; }
v_laser() { local l; l=$(linea_llam "$RB"); [ "$(llam "$RB")" = 1 ] && [[ "$l" != *"--sobre"* ]] && [[ "$l" != *"--axial"* ]] && [ "$(ngiros "$RB")" = 0 ] && echo 1 || echo 0; }
v_sigo4() { [ "$RC" = 0 ] && [ "$(llam "$RB")" = 1 ] && [ "$(ngiros "$RB")" = 0 ] && grep -q -E "error -?4\.0° ≤ 5\.7°: tolerancia de rumbo de Nav2" "$RB/run.log" && ! grep -q "alineo como siempre" "$RB/run.log" && [ "$(ceros_tras "$RB")" -ge 1 ] && echo 1 || echo 0; }
v_no8()   { [ "$RC" != 0 ] && [ "$(llam "$RB")" = 3 ] && [ "$(ngiros "$RB")" = 0 ] && [ "$(grep -c "sin alinear (error" "$RB/run.log")" = 3 ] && finl "$RB/salida.txt" | grep -q "NO_CRUZA tras 3 intentos" && [ "$(a_b "$RB")" = 0 ] && echo 1 || echo 0; }
v_respaldo() { [ "$RC" = 0 ] && [ "$(llam "$RB")" = 1 ] && grep -q "alineo como siempre" "$RB/run.log" && [ "$(ngiros "$RB")" -ge 1 ] && grep -q "alineado en" "$RB/run.log" && [ "$(giros "$RB")" = "${GIROS_B8:-x}" ] && finl "$RB/salida.txt" | grep -q "LLEGÓ a B" && echo 1 || echo 0; }

if [[ "$SOLO" == *" 1 "* ]]; then
echo; echo "##### 1 · EL TEXTO: qué cambia del guion B al candidato C"
dif=$(diff "$VIEJO/summit_ab_robusto.sh" "$KITC/summit_ab_robusto.sh")
ok "1a · el candidato pasa bash -n y del guion B sólo desaparecen o cambian 3 líneas: la trampa de señales, el rótulo del paso 2 y la llamada a alinear()" \
   $(bash -n "$KITC/summit_ab_robusto.sh" && [ "$(echo "$dif" | grep -c '^<')" = 3 ] && echo "$dif" | grep '^<' | grep -q "trap 'say \"señal recibida" && echo "$dif" | grep '^<' | grep -q 'say "--- 2) alineo con el eje' && echo "$dif" | grep '^<' | grep -q 'if ! alinear "\$EJE" 1.5; then' && echo 1 || echo 0) \
   "· quitadas $(echo "$dif" | grep -c '^<') · añadidas $(echo "$dif" | grep -c '^>') (de ellas $(echo "$dif" | grep '^>' | grep -c '^> *#') de comentario)"
ok "1b · alinear(), corte_sombra(), navega(), vigilado() y para_base() son idénticas en B y en C" \
   $(for f in alinear corte_sombra navega vigilado; do [ -n "$(fn "$VIEJO/summit_ab_robusto.sh" $f)" ] && [ "$(fn "$VIEJO/summit_ab_robusto.sh" $f)" = "$(fn "$KITC/summit_ab_robusto.sh" $f)" ] || echo no; done | grep -q no && echo 0 || { [ "$(grep '^para_base() ' "$VIEJO/summit_ab_robusto.sh")" = "$(grep '^para_base() ' "$KITC/summit_ab_robusto.sh")" ] && echo 1 || echo 0; })
ok "1c · la trampa de señales de C es la de B con «corta_ajuste; » delante, y «para» sólo gana la línea corta_ajuste" \
   $([ "$(grep "señal recibida: cancelo y paro" "$VIEJO/summit_ab_robusto.sh")" = "$(grep "señal recibida: cancelo y paro" "$KITC/summit_ab_robusto.sh" | sed 's/corta_ajuste; //')" ] && [ "$(grep -c "trap 'corta_ajuste; say" "$KITC/summit_ab_robusto.sh")" = 1 ] \
      && [ "$(sed -n '/^para)/,/^    *;;\|;;$/p' "$VIEJO/summit_ab_robusto.sh")" = "$(sed -n '/^para)/,/^    *;;\|;;$/p' "$KITC/summit_ab_robusto.sh" | grep -v '^  corta_ajuste ')" ] && [ "$(sed -n '/^para)/,/;;$/p' "$KITC/summit_ab_robusto.sh" | grep -c '^  corta_ajuste ')" = 1 ] && echo 1 || echo 0)
ok "1d · las variables nacen apagadas (AJUSTE_NODO 0, AJUSTE_AXIAL 0) y alinear() sólo se llama desde alinea_parada()" \
   $(grep -q 'AJUSTE_NODO=${AJUSTE_NODO:-0}; AJUSTE_AXIAL=${AJUSTE_AXIAL:-0};' "$KITC/summit_ab_robusto.sh" && [ "$(grep -c '^ *if ! alinear ' "$KITC/summit_ab_robusto.sh")" = 0 ] && [ "$(grep -c 'if ! alinea_parada "\$EJE" 1.5; then' "$KITC/summit_ab_robusto.sh")" = 1 ] && echo 1 || echo 0)
fi

if [[ "$SOLO" == *" 2 "* ]]; then
echo; echo "##### 2 · APAGADO (por defecto) el candidato hace lo mismo que el guion B"
norma() { sed -E -e "s#$1#RB#g" -e 's/^[0-9]{2}:[0-9]{2}:[0-9]{2} //' -e 's/[0-9]+([.][0-9]+)? ?s\b/N s/g' -e 's/\+[0-9]+s/+Ns/g' "$1/run.log"; }
par_bc() { # par_bc NOMBRE "VARS sólo para C" ARGS de caso18 desde GUION_NAV
  local n=$1 mas=$2; shift 2
  caso18 "B_$n" viejo "$@"; local RV=$RC DV=$RB
  caso18 "C_$n" nuevo "$@" $mas; local RN=$RC DN=$RB a b c d
  a=$(si diff <(manda "$DV") <(manda "$DN")); b=$(si diff <(mueve "$DV") <(mueve "$DN"))
  c=$([ -n "$(finl "$DV/salida.txt")" ] && [ "$(finl "$DV/salida.txt")" = "$(finl "$DN/salida.txt")" ] && echo 1 || echo 0)
  d=$(diff <(norma "$DV") <(norma "$DN") | grep -c '^[<>]')
  ok "2 · $n${mas:+ (C con $mas)}: al robot se le manda LO MISMO con B y con C (órdenes $a · lo que recibe el robot de palo $b · línea FIN $c · código $RV/$RN) y C no lanza el programa" \
     $([ "$a$b$c" = 111 ] && [ "$RV" = "$RN" ] && [ "$(llam "$DN")" = 0 ] && [ ! -e "$DN/ajuste_llamadas.log" ] && [ "$(manda "$DN" | grep -c "action send_goal")" -ge 1 ] && echo 1 || echo 0) \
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
printf 'import sys\nprint("hace 0.2 s (latido de palo)")\n' > "$S/latido_edad.py"     # el latido de pega no entiende «edad»: se quedaría esperando
seco_de() { local n=$1 kd=$2; shift 2; RB=$S/$n; robot_crea "$RB" "$kd" real; latido_inicia "$RB"
  ( cd "$RB" && timeout -k 5 90 env HOME="$RB" bash -c '. "$HOME/entorno_palo.sh"; exec env "$@"' _ LATIDO_PY="$S/latido_edad.py" "$@" bash "$RB/summit_ab_robusto.sh" seco B 2>&1 ) \
    | sed -E -e "s#$RB#RB#g" -e 's/de hace -?[0-9.]+ s/de hace N s/g' -e 's/edad -?[0-9.]+ s/edad N s/g' | grep -v -e '^=== comprobación' -e '^reloj' -e '^carga' > "$S/$n.seco.txt"; latido_para "$RB"; }
seco_de seco_B "$VIEJO" CRUCE_MODO=nav2; seco_de seco_C "$KITC" CRUCE_MODO=nav2
seco_de seco_C1 "$KITC" CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY="$PALO" AJUSTE_AXIAL=1; seco_de seco_C2 "$KITC" CRUCE_MODO=nav2 AJUSTE_NODO=1 AJUSTE_PY=/no_existe/ajuste_parada.py
ok "2 · «seco» apagado dice lo mismo con B y con C ($(wc -l < "$S/seco_C.seco.txt") líneas comparadas)" $([ -s "$S/seco_B.seco.txt" ] && diff -q "$S/seco_B.seco.txt" "$S/seco_C.seco.txt" > /dev/null && echo 1 || echo 0)
ok "2 · «seco» con AJUSTE_NODO=1 añade UNA línea con el programa, su huella, el modo axial y el tope; y si falta el programa lo dice" \
   $([ "$(diff "$S/seco_C.seco.txt" "$S/seco_C1.seco.txt" | grep -c '^[<>]')" = 1 ] && diff "$S/seco_C.seco.txt" "$S/seco_C1.seco.txt" | grep -q -E "^> ajuste        ajuste_palo.py [0-9a-f]{12} · axial 1 · tope 80 s$" && diff "$S/seco_C.seco.txt" "$S/seco_C2.seco.txt" | grep -q "^> ajuste        FALTA /no_existe/ajuste_parada.py" && echo 1 || echo 0) \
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
ok "3f · con AJUSTE_AXIAL=1 pasa --axial (y el rótulo del paso 2 lo dice); el robot de palo queda en el punto pedido" $([ "$RC" = 0 ] && [[ "$(linea_llam "$RB")" == *" --axial "* ]] && grep -q "con ajuste_parada.py y ajuste a lo largo del eje" "$RB/run.log" && [ "$(llam "$RB")" = 1 ] && echo 1 || echo 0)
c_laser c_laser
ok "3g · con cruce por LÁSER no pasa --sobre (la regla de 5,7° es sólo del cruce por Nav2)" $(v_laser) "· $(finl "$RB/salida.txt" | cut -c1-60)"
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
c_falta8 c_falta
ok "3p · no está el fichero del programa: lo dice y alinea con alinear(); ninguna llamada" $([ "$RC" = 0 ] && [ "$(llam "$RB")" = 0 ] && grep -q "ajuste: falta /no_existe/ajuste_parada.py · alineo como siempre" "$RB/run.log" && [ "$(giros "$RB")" = "$GIROS_B8" ] && echo 1 || echo 0)
fi

# --- parar con el programa en marcha -------------------------------------------------------------------------------
monta_c() { RB=$S/$1; robot_crea "$RB" "$NUEVO" real; printf 'SUCCEEDED\nSUCCEEDED\nSUCCEEDED\nSUCCEEDED\n' > "$RB/nav_guion.txt"; latido_inicia "$RB"; }
espera_mov() { local i; for i in $(seq 1 240); do grep -q " MOVIENDO" "$RB/ajuste_llamadas.log" 2>/dev/null && return 0; sleep 0.25; done; return 1; }
espera_muere() { local i; for i in $(seq 1 60); do kill -0 "$1" 2>/dev/null || return 0; sleep 0.25; done; return 1; }
VARS_P="CRUCE_MODO=nav2 PALO_YAW_ERR=8 AJUSTE_NODO=1 AJUSTE_PY=$PALO PALO_AJUSTE=cuelga SIN_ACUSE_PARA=1"
# «lanza» acaba en «sigue» (un tail -f que no vuelve hasta FIN): va en segundo plano y en su propia sesión, que apunta su pid y se corta al acabar el caso
lanza_c() { ( cd "$RB" && exec setsid env HOME="$RB" bash -c 'echo $$ > "$HOME/lanza_sesion.pid"; . "$HOME/entorno_palo.sh"; exec env "$@"' _ $VARS_P CORTE_MARCA="$RB/ab/CORTE_ALINEADO.json" \
                bash "$RB/summit_ab_robusto.sh" lanza B > "$RB/lanza.txt" 2>&1 < /dev/null ) & PLJ=$!; }
corta_lanza() { local g; g=$(cat "$RB/lanza_sesion.pid" 2>/dev/null); case "$g" in ''|*[!0-9]*) ;; *) kill -- -"$g" 2>/dev/null;; esac; wait "$PLJ" 2>/dev/null; }
p_para() {   # con `lanza` (hay robusto.pid) y un PARA a mano
  monta_c "$1"; lanza_c
  espera_mov; PK=$(cat "$RB/ab/robusto.pid" 2>/dev/null); sleep 0.5
  T1=$(date +%s.%N); ENT bash "$RB/summit_ab_robusto.sh" para > "$RB/para.txt" 2>&1; espera_muere "${PK:-1}"; latido_para "$RB"; corta_lanza; }
p_senal() {  # con `lanza` y una señal SÓLO al guion (TERM o KILL), sin pasar por `para`
  monta_c "$1"; lanza_c
  espera_mov; PK=$(cat "$RB/ab/robusto.pid" 2>/dev/null); sleep 0.5
  T1=$(date +%s.%N); kill -"$2" "$PK"; espera_muere "$PK"; sleep 1; latido_para "$RB"; corta_lanza; }
p_sin_pid() { # el guion corre con `corre` (sin robusto.pid): `para` no puede avisar al guion, sólo cortar el programa
  monta_c "$1"; ( ENT $VARS_P RUN="$RB/run" LOG="$RB/run.log" CORTE_MARCA="$RB/ab/CORTE_ALINEADO.json" bash "$RB/summit_ab_robusto.sh" corre B > "$RB/salida.txt" 2>&1 ) & PU=$!
  espera_mov; PK=$(campo "$RB" padre); sleep 0.5
  T1=$(date +%s.%N); ENT bash "$RB/summit_ab_robusto.sh" para > "$RB/para.txt" 2>&1; sleep 1.5
  TS16=$(t_de "$RB" "SEÑAL"); kill -TERM "$PK" 2>/dev/null; espera_muere "$PK"; wait $PU 2>/dev/null; latido_para "$RB"; }
v_para()  { local ts; ts=$(t_de "$RB" "SEÑAL"); [ -n "$ts" ] && menos "$ts" "$T1" 2.0 > /dev/null && cat "$RB"/ab/robusto_*/log.txt 2>/dev/null | grep -q "FIN: PARADO_A_MANO" && [ ! -e "$RB/ab/ajuste_hijo.pid" ] && ! kill -0 "$PK" 2>/dev/null && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && echo 1 || echo 0; }
v_sinpid() { [ -n "${TS16:-}" ] && menos "$TS16" "$T1" 2.0 > /dev/null && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && echo 1 || echo 0; }

if [[ "$SOLO" == *" 4 "* ]]; then
echo; echo "##### 4 · PARAR con el programa en marcha"
p_para p_para
ok "4a · un PARA a mano con el programa moviendo: al programa le llega la señal en menos de 2 s, la travesía acaba PARADO_A_MANO y no queda nada vivo" $(v_para) "· la señal llegó a los $(menos "$(t_de "$RB" "SEÑAL")" "$T1" 2.0) s"
p_senal p_term TERM
ok "4b · una señal sólo al guion (TERM), sin «para»: su trampa corta el programa en menos de 2 s (corta_ajuste) y acaba PARADO_A_MANO" $(v_para) "· a los $(menos "$(t_de "$RB" "SEÑAL")" "$T1" 2.0) s"
p_senal p_kill KILL
ok "4c · el guion muere de golpe (KILL, sin trampa): el programa ve que su padre ha muerto (el --padre que se le pasa ES el guion) y para solo en menos de 2 s" \
   $(ts=$(t_de "$RB" "PADRE_MUERTO"); [ -n "$ts" ] && menos "$ts" "$T1" 2.0 > /dev/null && [ "$(pgrep -fc "[a]juste_palo.py")" = 0 ] && echo 1 || echo 0) "· a los $(menos "$(t_de "$RB" "PADRE_MUERTO")" "$T1" 2.0) s"
p_sin_pid p_sinpid
ok "4d · sin robusto.pid (guion lanzado con «corre»): «para» no puede avisar al guion, pero corta el programa en menos de 2 s" $(v_sinpid) "· a los $(menos "${TS16:-0}" "$T1" 2.0) s"
fi

if [[ "$SOLO" == *" 5 "* ]]; then
echo; echo "##### 5 · EL OTRO LADO: versiones del candidato rotas a propósito; cada comprobación tiene que FALLAR con la suya"
rota() { ok "5 · $1 → la comprobación «$2» FALLA con la versión rota, como debe" $([ "$3" = 0 ] && echo 1 || echo 0); }
muta "$S/m1" '  rm -f "$AB/ajuste_hijo.pid"\n  para_base\n' '  rm -f "$AB/ajuste_hijo.pid"\n'; NUEVO=$S/m1; c_ok8 m1_ok8; rota "M1 sin el cero del guion tras el programa" 3d "$(v_ceros)"
muta "$S/m2" '  if [ -n "$cod" ] && [ "$cod" = "$rc" ]; then\n    case "$cod" in' '  if true; then\n    case "$rc" in'; NUEVO=$S/m2; c_modo8 m2_sinjson sin_json; rota "M2 se fía de la salida del proceso sin mirar el resultado escrito" 3l "$(v_respaldo)"
c_modo8 m2_revienta revienta; rota "M2 (python que revienta sale con 1: lo tomaría por «no alineado»)" 3n "$(v_respaldo)"
muta "$S/m3" 'pid=$!; echo $pid > "$AB/ajuste_hijo.pid"' 'pid=$!'; NUEVO=$S/m3; p_sin_pid m3_sinpid; rota "M3 no apunta el pid del programa" 4d "$(v_sinpid)"
muta "$S/m4" "trap 'corta_ajuste; say" "trap 'say"; NUEVO=$S/m4; p_senal m4_term TERM; rota "M4 la trampa de señales no corta el programa" 4b "$(v_para)"
muta "$S/m5" '  setsid timeout -k 5' '  timeout -k 5'; NUEVO=$S/m5; c_ok8 m5_ok8; rota "M5 sin setsid (el programa no tiene sesión propia)" 3c "$(v_grupo)"
muta "$S/m6" '  [ "${CRUCE_MODO:-laser}" = nav2 ] && extra="$extra --sobre 5.7"' '  extra="$extra --sobre 5.7"'; NUEVO=$S/m6; c_laser m6_laser; rota "M6 pasa --sobre también con cruce por láser" 3g "$(v_laser)"
muta "$S/m7" '      1|2) return 1;;' '      1|2|3) return 1;;'; NUEVO=$S/m7; c_modo8 m7_noemp no_empieza; rota "M7 trata «no pudo empezar» como «no alineado» (sin alinear() de respaldo)" 3k "$(v_respaldo)"
muta "$S/m8" '  corta_ajuste                                    # (candidato C) el programa de ajuste, si está en marcha\n' ''; NUEVO=$S/m8; p_sin_pid m8_sinpid; rota "M8 «para» no corta el programa" 4d "$(v_sinpid)"
muta "$S/m9" '  [ "${AJUSTE_NODO:-0}" = 1 ] || { alinear "$eje" "$tol"; return $?; }\n' ''; NUEVO=$S/m9
caso18 m9_off nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8 AJUSTE_PY=$PALO PALO_AJUSTE=ok; rota "M9 lanza el programa aunque AJUSTE_NODO esté apagado" "2 (C no lanza el programa)" "$([ "$(llam "$RB")" = 0 ] && echo 1 || echo 0)"
NUEVO=$KITC
fi

echo; echo "procesos del banco que quedan vivos: $(pgrep -fc "[s]ummit_ab_robusto.sh corre|[s]can_latido.py|[c]orre_sombra_robot.py|[a]yudante_ros.py|[a]juste_palo.py")"
echo "RESULTADO: $PASA pasan, $FALLA fallan · $(date '+%F %T %Z') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
[ "$FALLA" = 0 ]
