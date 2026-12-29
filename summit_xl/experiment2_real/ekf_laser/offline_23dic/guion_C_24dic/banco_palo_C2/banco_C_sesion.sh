#!/bin/bash
# BANCO DE PALO · el lado de la máquina del laboratorio del guion C (24-dic-2026): sesion.sh y despliega.sh con el
# programa de alineación (ajuste_parada.py) añadido a lo que sube al robot y a la comprobación de huellas, y con las
# variables AJUSTE_NODO y AJUSTE_AXIAL pasadas al guion del robot sólo si vienen puestas.
# En una máquina Linux SIN ROS. Sin red, sin robot, sin modelos: ssh, scp, rsync, ros2 y el programa son de mentira.
# Prueba la LÓGICA por sus dos lados (kit = el candidato; kit_B = el kit en vigor). NO prueba el robot.
set -u
B=$(cd "$(dirname "$0")" && pwd); . "$B/comun.sh"; guardas
VIEJO=$K/kit_B; NUEVO=$K/kit; PALO=$B/ajuste_palo.py
S=$B/corridaCs_$(date +%Y%m%d_%H%M%S); mkdir -p "$S"; DIA=$(date +%Y%m%d)
echo "banco de palo de sesion.sh y despliega.sh del guion C · $(date '+%F %T %Z') · $S"
echo "candidato: $(cd "$NUEVO" && sha256sum summit_ab_robusto.sh sesion.sh despliega.sh ajuste_parada.py | awk '{printf "%s %s · ", $2, substr($1,1,16)}')"
echo "en vigor:  $(cd "$VIEJO" && sha256sum summit_ab_robusto.sh sesion.sh despliega.sh | awk '{printf "%s %s · ", $2, substr($1,1,16)}')"
eval "$(sed -n '/^monta() {/,/^}/p' "$B/banco_20261223_B.sh")"
eval "$(grep -E '^(desmonta|prepara_nav|ficha|lanzadas)\(\) ' "$B/banco_20261223_B.sh")"
for f in monta desmonta prepara_nav lanzadas; do declare -F $f > /dev/null || { echo "PARA: no encuentro $f en banco_20261223_B.sh"; exit 2; }; done
llam() { local n; n=$(grep -c " LLAMADA " "$1/ajuste_llamadas.log" 2>/dev/null); echo "${n:-0}"; }
h() { sha256sum "$1" 2>/dev/null | cut -c1-64; }
tiene() { echo "$1" | grep -q -- "$2" && echo 1 || echo 0; }
notiene() { echo "$1" | grep -q -- "$2" && echo 0 || echo 1; }
y() { local v; for v in "$@"; do [ "$v" = 1 ] || { echo 0; return; }; done; echo 1; }
# El latido de pega del banco no entiende «edad» (se queda en su bucle), y la comprobación sin mover del guion del robot,
# con la que acaba despliega.sh, se la pide cuando el latido corre. Sólo para s3: en ESE robot de palo se cambia el
# fichero por uno que con «edad» contesta y sale (el latido que ya corre no se entera). El guion del kit no se toca.
latido_con_edad() { cat > "$1/scan_latido.py" <<'EOF'
#!/usr/bin/env python3
import json, os, sys, time
if len(sys.argv) > 1 and sys.argv[1] == "edad":
    d = json.load(open(os.environ["LATIDO"])); print("scan de hace %.1f s (de palo)" % (time.time() - d["scan"])); sys.exit(0)
sys.exit("latido de palo con edad: sólo contesta a «edad»")
EOF
}

echo; echo "##### s1 · las variables del programa viajan al guion del robot sólo si vienen puestas (SECO=1: no conecta)"
monta s1 nuevo
O=$(ENTG env SECO=1 bash "$KG/sesion.sh" una nav2 2>&1); echo "$O" > "$S/s1/seco0.txt"
ok "s1a · sin variables: la orden del robot no lleva AJUSTE_ (el programa queda apagado)" "$(y "$(tiene "$O" "lanzaría en el robot")" "$(notiene "$O" "AJUSTE_")")"
O=$(ENTG env SECO=1 AJUSTE_NODO=1 bash "$KG/sesion.sh" una nav2 2>&1); echo "$O" > "$S/s1/seco1.txt"
ok "s1b · AJUSTE_NODO=1: viaja, y AJUSTE_AXIAL no" "$(y "$(tiene "$O" "AJUSTE_NODO=1 ")" "$(notiene "$O" "AJUSTE_AXIAL")")"
O=$(ENTG env SECO=1 AJUSTE_NODO=1 AJUSTE_AXIAL=1 bash "$KG/sesion.sh" una nav2 2>&1)
ok "s1c · AJUSTE_NODO=1 y AJUSTE_AXIAL=1: viajan los dos" "$(y "$(tiene "$O" "AJUSTE_NODO=1 ")" "$(tiene "$O" "AJUSTE_AXIAL=1 ")")"
O=$(ENTG env SECO=1 AJUSTE_NODO=si AJUSTE_AXIAL=2 bash "$KG/sesion.sh" una nav2 2>&1)
ok "s1d · valores que no son 0 ni 1 no viajan" "$(y "$(tiene "$O" "lanzaría en el robot")" "$(notiene "$O" "AJUSTE_")")"
O=$(ENTG env SECO=1 AJUSTE_NODO=0 bash "$KG/sesion.sh" una nav2 2>&1)
ok "s1e · AJUSTE_NODO=0 viaja como 0" "$(tiene "$O" "AJUSTE_NODO=0 ")"
O=$(ENTG env SECO=1 AJUSTE_NODO=1 AJUSTE_AXIAL=1 bash "$VIEJO/sesion.sh" una nav2 2>&1); echo "$O" > "$S/s1/seco_viejo.txt"
ok "s1f · EL OTRO LADO: el sesion.sh en vigor no las pasa aunque vengan puestas" "$(y "$(tiene "$O" "lanzaría en el robot")" "$(notiene "$O" "AJUSTE_")")"
desmonta

echo; echo "##### s2 · el robot tiene que llevar también el programa de este kit"
monta s2 nuevo; prepara_nav SUCCEEDED,SUCCEEDED
O=$(ses una nav2 < /dev/null 2>&1); r=$?; echo "$O" > "$S/s2/igual.txt"
ok "s2a · con el programa igual en el robot: pasa la comprobación y llega al ENTER (rc 5 sin terminal)" "$(y "$([ $r = 5 ] && echo 1 || echo 0)" "$(notiene "$O" "no lleva el guion de hoy")")" "· rc $r"
echo "# cambiado" >> "$RB/ajuste_parada.py"
O=$(ses una nav2 < /dev/null 2>&1); r=$?; echo "$O" > "$S/s2/distinto.txt"
ok "s2b · con el programa DISTINTO en el robot: se niega (rc 3), lo nombra y no lanza" "$(y "$([ $r = 3 ] && echo 1 || echo 0)" "$(tiene "$O" "no lleva el guion de hoy.*ajuste_parada.py")" "$([ "$(lanzadas)" = 0 ] && echo 1 || echo 0)")" "· rc $r"
rm -f "$RB/ajuste_parada.py"
O=$(ses una nav2 < /dev/null 2>&1); r=$?
ok "s2c · SIN el programa en el robot: se niega (rc 3) y no lanza" "$(y "$([ $r = 3 ] && echo 1 || echo 0)" "$([ "$(lanzadas)" = 0 ] && echo 1 || echo 0)")" "· rc $r"
desmonta
monta s2v viejo; prepara_nav SUCCEEDED,SUCCEEDED; rm -f "$RB/ajuste_parada.py"
O=$(ses una nav2 < /dev/null 2>&1); r=$?; echo "$O" > "$S/s2v/sin.txt"
ok "s2d · EL OTRO LADO: el sesion.sh en vigor no mira el programa (sin él en el robot llega al ENTER, rc 5)" "$([ $r = 5 ] && echo 1 || echo 0)" "· rc $r"
desmonta

echo; echo "##### s3 · despliega.sh sube el programa y comprueba su huella"
monta s3 nuevo; prepara_nav SUCCEEDED,SUCCEEDED; rm -f "$RB/ajuste_parada.py"; latido_con_edad "$RB"
O=$(ENTG timeout 60 bash "$KG/despliega.sh" 2>&1); r=$?; echo "$O" > "$S/s3/despliega.txt"
ok "s3a · tras despliega.sh el robot lleva el programa con la huella del kit, y lo dice «igual»" "$(y "$([ -n "$(h "$RB/ajuste_parada.py")" ] && [ "$(h "$RB/ajuste_parada.py")" = "$(h "$KG/ajuste_parada.py")" ] && echo 1 || echo 0)" "$(tiene "$O" "ajuste_parada.py .* igual")" "$(notiene "$O" "DISTINTO")" "$(tiene "$O" "comprobación sin mover")" "$([ $r != 124 ] && echo 1 || echo 0)")" "· rc $r · $(echo "$O" | grep -c " igual$") ficheros iguales"
O=$(ses una nav2 < /dev/null 2>&1); r=$?
ok "s3b · y después la sesión pasa la comprobación (rc 5 en el ENTER)" "$([ $r = 5 ] && echo 1 || echo 0)" "· rc $r"
echo "otra cosa" > "$RB/ajuste_parada.py"; O=$(ENTG timeout 60 bash "$KG/despliega.sh" 2>&1)
ok "s3c · si en el robot había OTRO programa, despliega.sh lo pisa con el del kit" "$([ "$(h "$RB/ajuste_parada.py")" = "$(h "$KG/ajuste_parada.py")" ] && echo 1 || echo 0)"
desmonta
monta s3v viejo; prepara_nav SUCCEEDED,SUCCEEDED; rm -f "$RB/ajuste_parada.py"; latido_con_edad "$RB"
O=$(ENTG timeout 60 bash "$KG/despliega.sh" 2>&1); r=$?; echo "$O" > "$S/s3v/despliega.txt"
ok "s3d · EL OTRO LADO: el despliega.sh en vigor no sube el programa" "$(y "$([ ! -e "$RB/ajuste_parada.py" ] && echo 1 || echo 0)" "$(tiene "$O" "=== subidos ===")")" "· rc $r"
desmonta

echo; echo "##### s4 · de punta a punta: la sesión enciende el programa en el robot de palo y lo deja apuntado"
monta s4 nuevo; prepara_nav SUCCEEDED,SUCCEEDED
printf 'export AJUSTE_PY=%s PALO_AJUSTE=ok\n' "$PALO" > "$RB/entorno_extra.sh"
O=$(echo | ENTG env AJUSTE_NODO=1 AJUSTE_AXIAL=1 bash "$KG/sesion.sh" una nav2 2>&1); r=$?; echo "$O" > "$S/s4/una1.txt"; espera_fin_robot 240
E1=$(jq1 "$L/logs/lanzamiento_T01.json" entorno_del_guion)
ok "s4a · con AJUSTE_NODO=1 y AJUSTE_AXIAL=1 delante de «una»: el guion del robot lanza el programa UNA vez, con --axial, y el lanzamiento lo apunta" \
   "$(y "$([ "$(llam "$RB")" = 1 ] && echo 1 || echo 0)" "$(tiene "$(grep " LLAMADA " "$RB/ajuste_llamadas.log" 2>/dev/null)" "--axial")" "$(tiene "$E1" "AJUSTE_NODO=1")" "$(tiene "$E1" "AJUSTE_AXIAL=1")")" "· programas lanzados $(llam "$RB") · rc $r · $(echo "$O" | grep "=== FIN" | tail -1 | cut -c10-70)"
prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ses una nav2 2>&1); r=$?; echo "$O" > "$S/s4/una2.txt"; espera_fin_robot 240
E2=$(jq1 "$L/logs/lanzamiento_T02.json" entorno_del_guion)
ok "s4b · la travesía siguiente, sin variables: el programa NO se lanza y el lanzamiento no lleva AJUSTE_" "$(y "$([ "$(llam "$RB")" = 1 ] && echo 1 || echo 0)" "$([ -n "$E2" ] && echo 1 || echo 0)" "$(notiene "$E2" "AJUSTE_")")" "· programas lanzados en total $(llam "$RB") · rc $r"
prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ENTG env AJUSTE_NODO=1 bash "$KG/sesion.sh" una nav2 2>&1); r=$?; echo "$O" > "$S/s4/una3.txt"; espera_fin_robot 240
ok "s4c · con sólo AJUSTE_NODO=1: se lanza otra vez y SIN --axial" "$(y "$([ "$(llam "$RB")" = 2 ] && echo 1 || echo 0)" "$(notiene "$(grep " LLAMADA " "$RB/ajuste_llamadas.log" 2>/dev/null | tail -1)" "--axial")")" "· programas lanzados en total $(llam "$RB") · rc $r"
desmonta

echo; echo "procesos del banco que quedan vivos: $(pgrep -fc "[s]ummit_ab_robusto.sh corre|[s]can_latido.py|[c]orre_sombra_robot.py|[a]yudante_ros.py|[a]juste_palo.py|[s]tubs_linux/ros2")"
echo "RESULTADO: $PASA pasan, $FALLA fallan · $(date '+%F %T %Z') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
[ "$FALLA" = 0 ]
