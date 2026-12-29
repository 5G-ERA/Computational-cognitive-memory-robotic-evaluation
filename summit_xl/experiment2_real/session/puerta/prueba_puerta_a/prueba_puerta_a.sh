#!/bin/bash
# prueba_puerta_a.sh · 23-dic-2026 · pruebas SIN RED y SIN ROBOT de en_a.sh, go_orden.sh y salida.sh.
# Todo va con dobles: chat de pega, pose de pega, carga de pega, escritor de pega. Si algo llamara a ssh de verdad,
# queda apuntado y la prueba 17 falla. NUNCA toca el chat real de Natan (violación 00abe9833ac7: no se repite).
#   bash prueba_puerta_a.sh        (-v para ver la salida de cada caso)
set -u
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-decisiones-2026-12-21
P="$D/prueba_puerta_a"; T="$P/tmp_puerta"; rm -rf "$T"; mkdir -p "$T/bin"
LOG="$T/llamadas.log"; : > "$LOG"; VER="${1:-}"; hoy="$(date +%F)"
# dobles ---------------------------------------------------------------------------------------------------------------
printf '#!/bin/bash\necho "SSH_REAL_LLAMADO $*" >> "%s"\necho "SSH_REAL_LLAMADO $*" >> "%s"\nexit 255\n' "$LOG" "$T/ssh_real.log" > "$T/bin/ssh"   # el segundo fichero no se vacía nunca
printf '#!/bin/bash\necho "PASO $*" >> "%s"\nexit "${DOBLE_PASO_RC:-0}"\n' "$LOG" > "$T/bin/paso_doble.sh"
printf '#!/bin/bash\necho "SALIDA puerta=${PUERTA_A:-} trav=$2 chars=${#1}" >> "%s"\necho GO_ENVIADO_DOBLE\n' "$LOG" > "$T/bin/salida_doble.sh"
cat > "$T/bin/responde_doble.sh" <<EOF
#!/bin/bash
# como chat_natan/responde.sh, pero al chat de pega
M=\$(sed '2,\$s/^/                /'); printf '%s  CLAUDE: %s\n\n' "\${EN_A_AHORA:-17:10}" "\$M" >> "\$EN_A_CHAT"
echo "RESPONDE" >> "$LOG"; exit "\${DOBLE_RESPONDE_RC:-0}"
EOF
chmod +x "$T/bin/"*
export PATH="$T/bin:$PATH"
printf "# orden de pega\nssh -t gpuedge 'DECISION_ESPERA=720 bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2 1.11 2.22 3.33'\n" > "$T/orden.txt"
printf "ssh -t gpuedge 'COLOCADO_A_MANO=1 TOL_AX=0.1 DECISION_ESPERA=720 bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2 1.11 2.22 3.33'\n" > "$T/orden_colocado.txt"
printf "ssh -t gpuedge 'bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2 1 2 3'\nssh -t gpuedge 'bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2 4 5 6'\n" > "$T/orden_doble.txt"
GO_VIEJO='GO (motors settled, robot calm). Robot in A and NOT moving, hands off the gamepad, you at the emergency stop. Terminal 1:
                    DECISION_ESPERA=720 bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2 9.99 8.88 7.77
                ENTER when it asks. Tell me the run number (T59?) and "not moving".'

nuevo() {  # nuevo NOMBRE → chat y estado limpios para un caso; la marca de hoy ya puesta en 0 (la primera mirada se prueba aparte)
  CHAT="$T/chat_$1.txt"; EST="$T/estado_$1"; : > "$CHAT"; rm -rf "$EST"; mkdir -p "$EST"; echo "$hoy 0 00:00:00" > "$EST/marcas.txt"; : > "$LOG"
}
di() { printf '%s  %s: %s%s\n\n' "$1" "$2" "$([ "$2" = CLAUDE ] || echo ' ')" "$3" >> "$CHAT"; }
corre() {  # corre GUION [args…] con todos los dobles; deja la salida en $SAL y el rc en $RC
  SAL="$(env EN_A_PRUEBA=1 EN_A_CHAT="$CHAT" EN_A_AHORA="${AHORA:-17:10}" EN_A_ESTADO="$EST" EN_A_CMD="$D/en_a.sh" \
        PASO_CMD="$T/bin/paso_doble.sh" CARGA_CMD="${CARGAS:-printf '7.1\n7.2\n'}" SALIDA_CMD="${SALIDA_DOBLE:-$T/bin/salida_doble.sh}" \
        ESTADO_CMD="${ESTADO:-echo 7.20 0 3}" RESPONDE_CMD="$T/bin/responde_doble.sh" ESPERA_PAUSA=0 SALIDA_PAUSA=0 ESPERA_LECTURAS="${LECTURAS:-72}" \
        "$@" 2>&1)"; RC=$?
}
bien=0; total=0
mira() {  # mira "NOMBRE" RC_ESPERADO [+patrón que debe salir | -patrón que no debe salir | L+patrón en el registro de llamadas | L-patrón]…
  local nombre="$1" esperado="$2" fallo=""; shift 2; total=$((total + 1))
  [ "$RC" = "$esperado" ] || fallo="rc $RC, esperaba $esperado"
  for c in "$@"; do
    case "$c" in
      L+*) grep -a -q -e "${c#L+}" "$LOG" || fallo="$fallo; no se llamó a «${c#L+}»";;
      L-*) grep -a -q -e "${c#L-}" "$LOG" && fallo="$fallo; SE LLAMÓ a «${c#L-}»";;
      +*)  printf '%s\n' "$SAL" | grep -a -q -e "${c#+}" || fallo="$fallo; falta «${c#+}»";;
      -*)  printf '%s\n' "$SAL" | grep -a -q -e "${c#-}" && fallo="$fallo; SOBRA «${c#-}»";;
    esac
  done
  if [ -z "$fallo" ]; then bien=$((bien + 1)); [ "$VER" = -v ] && echo "bien $total $nombre"
  else echo "MAL  $total $nombre: $fallo"; printf '%s\n' "$SAL" | tail -n 4 | sed 's/^/        /'; fi
  [ "$VER" = -v ] && [ -n "$fallo" ] && cat "$LOG"
  return 0
}

# 1 · consta → pose, espera y salida, en ese orden; la orden no se imprime
nuevo p1; di 17:05 NATAN "robot in a"
corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "consta: pose → espera → salida, y la orden no se imprime" 0 "+1 de 4" "+2 de 4" "+3 de 4" "+4 de 4" "+GO_ENVIADO_DOBLE" "L+PASO 7" "L+SALIDA puerta=pasada trav=T69" "-1\.11" "-nav2 1" "L-SSH_REAL"
orden_llamadas="$(tr '\n' ' ' < "$LOG")"; total=$((total + 1))
case "$orden_llamadas" in "PASO 7 SALIDA "*) bien=$((bien + 1));; *) echo "MAL  $total el orden de las llamadas no es pose → salida: $orden_llamadas";; esac

# 2 · Natan no lo ha escrito → no hay pose ni salida
nuevo p2; di 17:05 NATAN "hello"
corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "no lo ha escrito: ni pose ni salida" 3 "+natan_no_lo_ha_escrito" "+NO DOY SALIDA" "L-PASO" "L-SALIDA" "L-RESPONDE"

# 3 · el caso T60: «robot in a», GO, parada cerrada, y otra orden sin volver a A
nuevo p3; di 16:02 NATAN "robot in a"; di 16:05 CLAUDE "$GO_VIEJO"; di 16:12 NATAN "t59 robot still"
di 16:14 CLAUDE "Closed without crossing. Do NOT drive back to A. Leave the robot where it is."
AHORA=16:14 corre bash "$D/go_orden.sh" "$T/orden.txt" T60
mira "caso T60: hay un GO mío después del último «robot in a»" 3 "+hay_un_GO_mio_despues" "+go_trav=T59" "L-PASO" "L-SALIDA" "-9\.99"

# 4 · lo escribió hace 70 min
nuevo p4; di 16:00 NATAN "robot in a"
corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "lo escribió hace demasiado" 3 "+lo_escribio_hace_demasiado" "L-PASO" "L-SALIDA"

# 5 · no puedo leer el chat → falla cerrado
nuevo p5; rm -f "$CHAT"
corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "chat ilegible: falla cerrado" 5 "+FALLA CERRADO" "L-PASO" "L-SALIDA"

# 6 · falla la pose → no hay salida
nuevo p6; di 17:05 NATAN "robot in a"
DOBLE_PASO_RC=1 corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "falla la pose: no hay salida" 4 "+falló fijar la pose" "L+PASO 7" "L-SALIDA"

# 7 · la carga no baja → SIN_GO
nuevo p7; di 17:05 NATAN "robot in a"
CARGAS="printf '9.1\n8.4\n8.0\n12.3\n8.9\n'" LECTURAS=5 corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "la carga no baja de 8.0: SIN_GO" 1 "+SIN_GO" "+5 lecturas" "L+PASO 7" "L-SALIDA"

# 8 · dos seguidas por debajo de 8.0, y no antes (7.5 suelta no vale)
nuevo p8; di 17:05 NATAN "robot in a"
CARGAS="printf '9.1\n7.5\n8.2\n7.9\n7.8\n6.0\n'" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "espera: pasa a la quinta lectura (7.9 y 7.8), no con el 7.5 suelto" 0 "+carga=7.8 (2 de 2" "+carga=7.5 (1 de 2" "+carga=8.2 (0 de 2" "-carga=6.0" "L+SALIDA"

# 8b · una línea rara en la lectura de la carga ni cuenta ni se imprime
nuevo p8b; di 17:05 NATAN "robot in a"
CARGAS="printf 'zzraro linea-que-no-es-carga\n7.1\n7.2\n'" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "una línea rara en la carga: no cuenta, no se imprime, y pasa con las dos siguientes" 0 "+carga=? (0 de 2" "+carga=7.2 (2 de 2" "-linea-que-no-es-carga" "-zzraro" "L+SALIDA"

# 9 · se corta la lectura de la carga → SIN_GO
nuevo p9; di 17:05 NATAN "robot in a"
CARGAS="printf '7.9\n'" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "la lectura de la carga se corta con una sola lectura: SIN_GO" 1 "+SIN_GO" "L-SALIDA"

# 10 · salida.sh a pelo (sin pasar por go_orden.sh) → se niega y no escribe
nuevo p10; di 17:05 NATAN "robot in a"
corre bash "$D/salida.sh" "DECISION_ESPERA=720 bash x una_llm nav2 1.11 2.22 3.33" T69
mira "salida.sh sin pasar por la puerta: se niega" 2 "+sólo se llama desde go_orden.sh" "+SIN_GO" "L-RESPONDE"

# 11 · orden de «colocado a mano» y orden de dos líneas → se niegan
nuevo p11; di 17:05 NATAN "robot in a"
corre bash "$D/go_orden.sh" "$T/orden_colocado.txt" T69
mira "orden de colocado a mano: no la cubre" 2 "+colocado a mano" "L-PASO" "L-SALIDA"
corre bash "$D/go_orden.sh" "$T/orden_doble.txt" T69
mira "orden de dos líneas: se niega" 2 "+exactamente una línea" "L-PASO"
corre bash "$D/go_orden.sh" "$T/orden.txt" 69
mira "travesía rara: se niega" 2 "+travesía rara" "L-PASO"

# 12 · cadena entera con el salida.sh de verdad: GO escrito en el chat de pega; la siguiente orden se NIEGA; con «robot in a» nuevo, pasa
nuevo p12; di 17:05 NATAN "robot in a"
SALIDA_DOBLE="$D/salida.sh" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "cadena entera: GO escrito (en el chat de pega)" 0 "+GO_ENVIADO" "+motores_ok=3/3" "L+PASO 7" "L+RESPONDE" "-1\.11" "L-SSH_REAL"
total=$((total + 1)); if grep -a -q '^17:10  CLAUDE: GO (motors settled, robot calm). Robot in A and NOT moving' "$CHAT" && grep -a -q 'una_llm nav2 1.11 2.22 3.33' "$CHAT" && grep -a -q '(T69?)' "$CHAT"; then bien=$((bien + 1)); else echo "MAL  $total el GO no quedó en el chat de pega con su orden y su travesía"; fi
: > "$LOG"; AHORA=17:20 SALIDA_DOBLE="$D/salida.sh" corre bash "$D/go_orden.sh" "$T/orden.txt" T70
mira "cadena entera: la orden siguiente sin «robot in a» nuevo se NIEGA" 3 "+hay_un_GO_mio_despues" "+go_trav=T69" "L-PASO" "L-RESPONDE"
di 17:24 NATAN "t69 robot still"; di 17:30 NATAN "ok, robot in A, waiting"
: > "$LOG"; AHORA=17:31 SALIDA_DOBLE="$D/salida.sh" corre bash "$D/go_orden.sh" "$T/orden.txt" T70
mira "cadena entera: con «robot in a» nuevo, pasa" 0 "+GO_ENVIADO" "L+PASO 7" "L+RESPONDE"

# 13 · Natan avisa mientras espero motores → la segunda mirada corta el GO
nuevo p13; di 17:05 NATAN "robot in a"
printf '#!/bin/bash\nprintf "17:09  NATAN:  wait, it moved\\n\\n" >> "$EN_A_CHAT"\necho "7.20 0 3"\n' > "$T/bin/estado_avisa.sh"; chmod +x "$T/bin/estado_avisa.sh"
ESTADO="$T/bin/estado_avisa.sh" SALIDA_DOBLE="$D/salida.sh" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "Natan avisa durante la espera: no se escribe el GO" 3 "+natan_escribe_otra_cosa_despues" "+ya no consta" "L+PASO 7" "L-RESPONDE"

# 14 · motores sin asentar → SIN_GO y nada escrito
nuevo p14; di 17:05 NATAN "robot in a"
ESTADO="echo 7.20 0 2" SALIDA_DOBLE="$D/salida.sh" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "motores sin asentar (2 de 3) en las 40 miradas: SIN_GO" 1 "+SIN_GO" "+motores_ok=2/3" "L-RESPONDE"

# 15 · no se puede escribir en el chat → no dice GO_ENVIADO
nuevo p15; di 17:05 NATAN "robot in a"
DOBLE_RESPONDE_RC=255 SALIDA_DOBLE="$D/salida.sh" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "falla la escritura en el chat: no dice GO_ENVIADO" 1 "+no pude escribir el GO" "-GO_ENVIADO"

# 16 · la palabra de Adrián
nuevo p16; di 17:05 NATAN "hello"
ADRIAN_EN_A="robot in A" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "con la palabra literal de Adrián: pasa y queda apuntada" 0 "+por la palabra de Adrián" "L+PASO 7" "L+SALIDA"
total=$((total + 1)); if grep -a -q 'PASA_POR_ADRIAN «robot in A»' "$EST/registro.txt"; then bien=$((bien + 1)); else echo "MAL  $total la palabra de Adrián no quedó apuntada"; fi
: > "$LOG"; ADRIAN_EN_A="sigue" corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "una cita de Adrián que no dice «in A»: no pasa" 3 "+no dice «in A»" "L-PASO" "L-SALIDA"

# 17 · la primera mirada del día sólo deja la marca; lo escrito antes no vale
nuevo p17; rm -f "$EST/marcas.txt"; di 17:05 NATAN "robot in a"
corre bash "$D/en_a.sh"
mira "primera mirada de hoy: deja la marca y NO consta (lo escrito antes no vale)" 3 "+PRIMERA MIRADA DE HOY" "+solo_lo_escribio_antes_de_mi_primera_mirada_de_hoy"
di 17:08 NATAN "robot in a"
corre bash "$D/en_a.sh"
mira "segunda mirada, con «robot in a» escrito después de la marca: consta" 0 "+VEREDICTO EN_A" "-PRIMERA MIRADA"
corre bash "$D/en_a.sh" sigue
mira "modo sigue tras una mirada buena: consta" 0 "+VEREDICTO EN_A"

# 18 · modo sigue sin mirada buena previa de hoy → no consta
nuevo p18; di 17:05 NATAN "robot in a"
corre bash "$D/en_a.sh" sigue
mira "modo sigue sin mirada buena previa: no consta" 3 "+hoy no hay una mirada buena antes"

# 19 · ENSAYO=1: sólo lee
nuevo p19; di 17:05 NATAN "robot in a"
ENSAYO=1 corre bash "$D/go_orden.sh" "$T/orden.txt" T69
mira "ENSAYO=1: dice que consta y no toca nada" 0 "+ENSAYO (T69): consta" "L-PASO" "L-SALIDA" "L-RESPONDE"

# 20 · en prueba y sin dobles → se niega a usar lo de verdad
nuevo p20; di 17:05 NATAN "robot in a"
SAL="$(env EN_A_PRUEBA=1 bash "$D/en_a.sh" 2>&1)"; RC=$?
mira "en prueba sin chat de pega: en_a.sh no mira el chat real" 99 "+no miro el chat real"
SAL="$(env EN_A_PRUEBA=1 EN_A_CHAT="$CHAT" EN_A_ESTADO="$EST" bash "$D/go_orden.sh" "$T/orden.txt" T69 2>&1)"; RC=$?
mira "en prueba sin dobles: go_orden.sh no sigue" 99 "+falta el doble"
SAL="$(env EN_A_PRUEBA=1 PUERTA_A=pasada bash "$D/salida.sh" "x" T69 2>&1)"; RC=$?
mira "en prueba sin dobles: salida.sh no sigue" 99 "+falta el doble"

# 20b · contraprueba: el caso T60 con la puerta QUITADA (en_a.sh cambiado por un doble que siempre dice que sí) SÍ daría la salida
nuevo p20b; di 16:02 NATAN "robot in a"; di 16:05 CLAUDE "$GO_VIEJO"; di 16:12 NATAN "t59 robot still"
printf '#!/bin/bash\nexit 0\n' > "$T/bin/siempre_si.sh"; chmod +x "$T/bin/siempre_si.sh"
SAL="$(env EN_A_PRUEBA=1 EN_A_CHAT="$CHAT" EN_A_ESTADO="$EST" EN_A_CMD="$T/bin/siempre_si.sh" PASO_CMD="$T/bin/paso_doble.sh" CARGA_CMD="printf '7.1\n7.2\n'" \
      SALIDA_CMD="$T/bin/salida_doble.sh" ESPERA_PAUSA=0 bash "$D/go_orden.sh" "$T/orden.txt" T60 2>&1)"; RC=$?
mira "contraprueba: sin la puerta, el caso T60 habría salido (lo que lo para es en_a.sh)" 0 "L+PASO 7" "L+SALIDA puerta=pasada trav=T60"

# 21 · en toda la tanda nadie llamó a ssh de verdad
total=$((total + 1)); if [ -s "$T/ssh_real.log" ]; then echo "MAL  $total ALGO LLAMÓ A SSH"; else bien=$((bien + 1)); fi
rm -rf "$T"
echo "puerta «robot en A»: $bien de $total comprobaciones bien"
[ "$bien" = "$total" ]
