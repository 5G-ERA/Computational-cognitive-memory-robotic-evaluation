#!/bin/bash
# arranca.sh · 24-dic-2026 · EN EL MAC · arranque de sesión del Summit real EN UN PASO.
# Pedido de Adrián del 24-dic: «tardamos una locura en preparar el robot, hay que acelerar eso». El 23-dic estos pasos se
# dieron a mano, uno a uno, desde paso.sh (HOJA_SESION_23DIC.md) y llevaron 27 min hasta la pose en A. Aquí van encadenados
# por sus códigos de salida, con los MISMOS guiones de la máquina del laboratorio (no cambia ninguno) y los mismos órdenes:
#   robot vivo → reloj → filtro (¿saltó el reloj?) → localización (¿arrancó antes del reloj?) → [reinicios]
#   → puesta a punto (summit_listo.sh) → comprobación de arranque y sus arreglos (cámaras, salud, kit)
#   → [localizador en caliente, sólo si se pide] → sonda → pose en A → mirada del kit del filtro → variante de llegada
#   → primera mirada del chat (en_a.sh) → una línea: LISTO / FALTA, con el tiempo.
#
#   bash arranca.sh                                   MIRA: sólo lee. De cada cosa que cambiaría dice «haría: …» y no la hace.
#   SI_ADRIAN="su frase literal" bash arranca.sh hazlo
#       HACE lo de rutina que el 23-dic pidió un sí cada vez: reiniciar el filtro y la localización si arrancaron antes del
#       reloj, parar las cámaras, quitar las comprobaciones de salud que hayan vuelto y «sesion.sh prepara».
#   Con «hazlo», además, sólo si se pone la variable:
#     ROBOT_EN_A="frase literal"   da la pose en A (no mueve el robot; el robot tiene que estar FÍSICAMENTE en A)
#     CON_LISTO=1                  lanza él mismo summit_listo.sh si la puesta a punto falta (si no, la pide a Natan)
#     LOC_OMNI=1  LOC_ALFA5=0.05   localizador EN CALIENTE como el 23-dic por la tarde (se pierde al apagar): lo decide
#                                  Adrián y se apunta en la declaración del día
#
# Se puede relanzar las veces que haga falta: cada paso mira antes y sólo hace lo que falta. Con una travesía en marcha
# no toca nada. NO mueve el robot, NO llama a ningún modelo, NO toca la guarda, el controlador de la base, Nav2 ni ningún
# valor declarado. El reloj lo sigue poniendo una persona (pide la contraseña del robot).
# Salidas: 0 listo · 1 falta algo · 2 uso o guarda · 3 sólo miré y haría cosas · 6 travesía en marcha · 99 prueba sin doble
# PROBADO CON DOBLES Y SIN RED (prueba_arranca/corre_pruebas.sh). CONTRA EL ROBOT NO HA CORRIDO NUNCA.
set -u
AQUI=$(cd "$(dirname "$0")" && pwd)
O="${ARRANCA_SALIDAS:-$AQUI/salidas}"; mkdir -p "$O"
S23="$AQUI/../sesion_23dic"
DEC=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-decisiones-2026-12-21
R='$HOME/summit_sesiones/sesion_23dic'; K='$HOME/summit_sesiones/20261218'
ROB='ssh -n -o BatchMode=yes -o ConnectTimeout=8 summit-wifi'    # una orden en el robot, desde la máquina del laboratorio
ROBE='ssh -o BatchMode=yes -o ConnectTimeout=8 summit-wifi'      # lo mismo con la entrada abierta: el bloque llega por ella
B1_VARIANTE=b1_llegada_010_acuse1000.yaml; B1_SHA16=698a2defd6106934    # los de la plantilla ordenes_kit_20261218.json
MODO=${1:-mira}; T0=$(date +%s); NLL=0; RC=0; SAL=""
FALTA=""; NF=0; HARIA=""; NH=0; HECHO=""

di()     { echo "[$(date +%H:%M:%S)] $*"; }
falta()  { NF=$((NF+1)); FALTA="$FALTA
   · $*"; di "FALTA: $*"; }
haria()  { NH=$((NH+1)); HARIA="$HARIA
   · $*"; di "haría: $*"; }
hecho()  { HECHO="$HECHO
   · $*"; di "hecho: $*"; }
tapa()   { LC_ALL=C sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/[IP]/g; s/([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}/[MAC]/g'; }
sincolor() { LC_ALL=C tr -d '\033' | LC_ALL=C sed -E 's/\[[0-9;]*m//g'; }
ultima() { printf '%s\n' "$SAL" | grep -v '^$' | tail -n 1 | cut -c1-230; }
duerme() { [ "${ARRANCA_SIN_ESPERA:-0}" = 1 ] || sleep "$1"; }

# remoto NOMBRE CLASE ORDEN [FICHERO_DE_ENTRADA] · CLASE = lee | cambia. Corre ORDEN en la máquina del laboratorio.
# Deja la salida, con las direcciones tapadas, en SAL (y en salidas/) y el código en RC. Es la ÚNICA puerta a la red:
# en prueba (ARRANCA_DOBLES=carpeta) contesta con el doble de ese nombre y, si no lo hay, NO llama a nada (RC 99).
remoto() {
  local n=$1 clase=$2 c=$3 ent=${4:-} f k d
  NLL=$((NLL+1)); f="$O/$(printf '%02d' "$NLL")_${n}_$(date +%H%M%S).txt"
  if [ "$clase" = cambia ] && { [ "$MODO" != hazlo ] || [ -z "${SI_ADRIAN:-}" ]; }; then
    SAL="(no lanzado: «${n}» cambia algo y esto sólo se hace con «hazlo» y el sí de Adrián)"; RC=98; return; fi
  if [ -n "${ARRANCA_DOBLES:-}" ]; then
    echo "$clase $n" >> "$ARRANCA_DOBLES/LLAMADAS.txt"
    k=$(( $(cat "$ARRANCA_DOBLES/.cuenta_$n" 2>/dev/null || echo 0) + 1 )); echo "$k" > "$ARRANCA_DOBLES/.cuenta_$n"
    if   [ -f "$ARRANCA_DOBLES/$n.$k.txt" ]; then d="$ARRANCA_DOBLES/$n.$k"
    elif [ -f "$ARRANCA_DOBLES/$n.txt" ];    then d="$ARRANCA_DOBLES/$n"
    else SAL="EN PRUEBA y sin doble para «${n}» (vez $k): no llamo a nada real"; RC=99; echo "$SAL" > "$f"; return; fi
    SAL=$(cat "$d.txt"); RC=$(cat "$d.rc" 2>/dev/null || echo 0); printf '%s\n' "$SAL" > "$f"; return
  fi
  if [ -n "$ent" ]; then
    SAL=$(ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=4 gpuedge "$c" < "$ent" 2>&1); RC=$?
  else
    SAL=$(ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=4 gpuedge "$c" < /dev/null 2>&1); RC=$?
  fi
  SAL=$(printf '%s\n' "$SAL" | tapa); printf '%s\n== %s · %s · rc=%s · %s\n' "$SAL" "$n" "$clase" "$RC" "$(date '+%F %T')" > "$f"
}

fin() {
  local t=$(( $(date +%s) - T0 ))
  echo
  [ -n "$HECHO" ] && echo "HECHO en esta pasada:$HECHO"
  [ -n "$HARIA" ] && echo "HARÍA (relanzar con «hazlo» y el sí de Adrián):$HARIA"
  [ -n "$FALTA" ] && echo "FALTA:$FALTA"
  case "$1" in
    0) echo "== LISTO para el banco sin modelo · $((t/60)) min $((t%60)) s · lo que sigue es de personas: el sí de Adrián a ese banco, la declaración del día en su sitio y tres minutos sin órdenes de ROS antes del ENTER.";;
    3) echo "== SÓLO HE MIRADO · $((t/60)) min $((t%60)) s · haría $NH cosa(s); nada cambiado.";;
    6) echo "== HAY UNA TRAVESÍA EN MARCHA · no he tocado nada.";;
    99) echo "== EN PRUEBA y sin doble: $SAL";;
    *) echo "== FALTA $NF cosa(s) · $((t/60)) min $((t%60)) s · al arreglarlas, relanzar: cada paso sólo hace lo que falta.";;
  esac
  echo "   salidas de cada paso: $O"
  exit "$1"
}

case "$MODO" in mira|hazlo) ;; *) sed -n '2,24p' "$0"; exit 2;; esac
if [ "$MODO" = hazlo ] && [ -z "${SI_ADRIAN:-}" ]; then
  echo "«hazlo» reinicia contenedores, para las cámaras, quita comprobaciones de salud y sube el kit: sólo con el sí de Adrián en el momento →  SI_ADRIAN=\"su frase literal\" bash arranca.sh hazlo"; exit 2; fi
case "${LOC_ALFA5:-}" in ''|0.05) ;; *) echo "LOC_ALFA5 sólo admite 0.05 (lo aprobado por Adrián el 23-dic)"; exit 2;; esac
if [ "$MODO" != hazlo ] && [ -n "${ROBOT_EN_A:-}${CON_LISTO:-}${LOC_OMNI:-}${LOC_ALFA5:-}" ]; then
  echo "ROBOT_EN_A, CON_LISTO, LOC_OMNI y LOC_ALFA5 sólo valen con «hazlo»"; exit 2; fi
if [ "$MODO" = hazlo ]; then
  echo "$(date '+%F %T') hazlo · sí de Adrián: «${SI_ADRIAN}»${ROBOT_EN_A:+ · robot en A: «${ROBOT_EN_A}»}${CON_LISTO:+ · CON_LISTO}${LOC_OMNI:+ · LOC_OMNI}${LOC_ALFA5:+ · LOC_ALFA5=$LOC_ALFA5}" >> "$O/REGISTRO.txt"
  di "MODO hazlo · sí de Adrián: «${SI_ADRIAN}»"
else di "MODO mira: no cambio nada"; fi

# --- 1 · ¿responde el robot? -----------------------------------------------------------------------------------------
di "1 · ¿responde el robot?"
i=0
while :; do
  i=$((i+1)); remoto vivo lee "$ROB 'echo ROBOT_VIVO'"
  [ "$RC" = 99 ] && fin 99
  printf '%s\n' "$SAL" | grep -q '^ROBOT_VIVO' && break
  [ "$i" -ge "${N_ROBOT:-60}" ] && { falta "el robot no responde por SSH tras $i intentos (¿encendido? la WiFi tarda unos minutos)"; fin 1; }
  [ "$i" = 1 ] && di "   aún no responde: espero (hasta ${N_ROBOT:-60} intentos, uno cada 10 s)"
  duerme 10
done

# --- 2 · reloj y filtro (láser + Kalman) -------------------------------------------------------------------------------
di "2 · reloj y filtro"
i=0; FIL=""
while :; do
  i=$((i+1)); remoto filtro_mira lee "timeout 150 bash $R/filtro_tras_reloj.sh"
  case "$RC" in
    99) fin 99;;
    3) [ "$i" = 1 ] && di "   el reloj del robot NO está en hora. NATAN, en la máquina del laboratorio:   bash ~/Desktop/summit_clock.sh   (pide la contraseña del robot). Espero."
       [ "$i" -ge "${N_RELOJ:-60}" ] && { falta "poner en hora el reloj del robot (bash ~/Desktop/summit_clock.sh; lo teclea una persona)"; fin 1; }
       duerme 15;;
    0) FIL=bien; break;;
    5) FIL=reiniciar; break;;
    6) falta "hay una travesía en marcha: no se toca nada"; fin 6;;
    *) falta "el filtro no se puede juzgar (salida $RC): $(ultima)"; fin 1;;
  esac
done
di "   filtro: $FIL · $(ultima)"

# --- 3 · contenedor de localización ------------------------------------------------------------------------------------
di "3 · localización (AMCL)"
remoto loc_mira lee "timeout 60 $ROBE 'ACC=mira bash -s'" "$AQUI/bloques/loc_bloque.sh"
case "$RC" in
  99) fin 99;;
  0) LOC=bien;;
  5) LOC=reiniciar;;
  6) falta "hay una travesía en marcha: no se toca nada"; fin 6;;
  *) falta "la localización no se puede juzgar (salida $RC): $(ultima)"; fin 1;;
esac
di "   $(ultima)"

# --- 4 · reinicios (sólo lo que arrancó antes del reloj) ---------------------------------------------------------------
TR=0; PEND=0
if [ "$FIL" = reiniciar ]; then
  if [ "$MODO" = hazlo ]; then
    remoto filtro_hazlo cambia "timeout 150 bash $R/filtro_tras_reloj.sh hazlo"
    [ "$RC" = 99 ] && fin 99
    if [ "$RC" = 0 ]; then hecho "filtro reiniciado (arrancó antes del reloj)"; TR=$(date +%s)
    else falta "el reinicio del filtro no quedó bien (salida $RC): $(ultima)"; fin 1; fi
  else haria "reiniciar el contenedor del filtro (arrancó antes del reloj)"; PEND=1; fi
fi
if [ "$LOC" = reiniciar ]; then
  if [ "$MODO" = hazlo ]; then
    remoto loc_hazlo cambia "timeout 90 $ROBE 'ACC=hazlo bash -s'" "$AQUI/bloques/loc_bloque.sh"
    [ "$RC" = 99 ] && fin 99
    if [ "$RC" = 0 ]; then hecho "contenedor de localización reiniciado (arrancó antes del reloj)"; TR=$(date +%s)
    else falta "el reinicio de la localización no quedó bien (salida $RC): $(ultima)"; fin 1; fi
  else haria "reiniciar el contenedor de localización (arrancó antes del reloj)"; PEND=1; fi
fi

# --- 5 · puesta a punto: summit_listo.sh -------------------------------------------------------------------------------
LISTO=0
veredicto_listo() { printf '%s\n' "$SAL" | sincolor | grep -E '^(NO LISTO|LISTO) ·' | tail -n 1 | cut -c1-120; }
if [ "$PEND" = 0 ]; then
  di "5 · puesta a punto (summit_listo.sh estado: sólo mira)"
  remoto listo_estado lee "timeout 300 bash \$HOME/Desktop/summit_listo.sh estado"
  [ "$RC" = 99 ] && fin 99
  V=$(veredicto_listo)
  case "$V" in
    "LISTO ·"*) LISTO=1; di "   $V";;
    *) di "   ${V:-sin veredicto legible (salida $RC)}"
       if [ "$MODO" = hazlo ] && [ "${CON_LISTO:-0}" = 1 ]; then
         remoto listo_arregla cambia "timeout 420 bash \$HOME/Desktop/summit_listo.sh"
         [ "$RC" = 99 ] && fin 99
         V=$(veredicto_listo)
         case "$V" in
           "LISTO ·"*) LISTO=1; hecho "puesta a punto lanzada (summit_listo.sh): $V";;
           *) falta "summit_listo.sh no deja LISTO: ${V:-sin veredicto} · $(printf '%s\n' "$SAL" | sincolor | grep '✗' | head -n 3 | tr '\n' ' ' | cut -c1-260)";;
         esac
       else falta "la puesta a punto: NATAN lanza  bash ~/Desktop/summit_listo.sh  y después se relanza esto (o CON_LISTO=1 si Adrián lo decide)"; fi;;
  esac
else di "5 · puesta a punto: no se mira hasta hacer los reinicios"; fi

# --- 6 · comprobación de arranque y sus arreglos -----------------------------------------------------------------------
di "6 · comprobación de arranque (cámaras, salud, filtro, láser, kit)"
r=0; ARR=0; DURO=0; YA_CAM=0; YA_SAL=0; YA_PRE=0      # cada arreglo, UNA vez por pasada: si el aviso vuelve tras arreglarlo, se para
while :; do
  r=$((r+1)); remoto arranque_mira lee "timeout 150 bash $R/arranque_mira.sh"
  [ "$RC" = 99 ] && fin 99
  [ "$RC" = 0 ] || { falta "la comprobación de arranque no contestó (salida $RC): $(ultima)"; DURO=1; break; }
  MIRAS=$(printf '%s\n' "$SAL" | grep '^  \[MIRA\] ' | sed 's/^  \[MIRA\] //')
  if [ -z "$MIRAS" ]; then
    if printf '%s\n' "$SAL" | grep -q '^== RESUMEN: todo como se dejó'; then ARR=1; di "   todo en su sitio (ronda $r)"
    else falta "la comprobación de arranque no da un resumen legible: $(ultima)"; DURO=1; fi
    break
  fi
  ESP=0; ARG=0; PARA=0
  while IFS= read -r l; do
    case "$l" in
      "carga:"*|"Docker no responde"*|"comprobaciones de salud: no encuentro"*|"filtro: aún sin ninguna ventana"*|"láser en el filtro"*|"no encuentro el contenedor de AMCL"*)
        ESP=1; di "   espera · $(echo "$l" | cut -c1-120)";;
      "cámaras EN MARCHA:"*)
        CAMS=$(echo "$l" | sed -E 's/^cámaras EN MARCHA: *//; s/ *→.*$//')
        if [ "$YA_CAM" = 1 ]; then falta "las cámaras siguen en marcha después de pararlas: mirar a mano"; PARA=1
        elif [ "$MODO" = hazlo ]; then YA_CAM=1
          remoto camaras_para cambia "timeout 90 $ROBE 'CAM=\"$CAMS\" bash -s'" "$AQUI/bloques/camaras_bloque.sh"
          [ "$RC" = 99 ] && fin 99
          if [ "$RC" = 0 ]; then hecho "cámaras paradas ($CAMS)"; ARG=1; else falta "las cámaras no quedaron paradas (salida $RC): $(ultima)"; PARA=1; fi
        else haria "parar las cámaras ($CAMS)"; ARG=1; fi;;
      "comprobaciones de salud:"*"HAN VUELTO"*)
        if [ "$YA_SAL" = 1 ]; then falta "las comprobaciones de salud siguen saliendo después de quitarlas: mirar a mano"; PARA=1
        elif [ "$MODO" = hazlo ]; then YA_SAL=1
          remoto salud_quita cambia "timeout 180 $ROBE 'bash -s' -- quita" "$S23/robot_salud_22dic.sh"
          [ "$RC" = 99 ] && fin 99
          if [ "$RC" = 0 ]; then hecho "comprobaciones de salud quitadas otra vez"; ARG=1; else falta "quitar las comprobaciones de salud falló (salida $RC): $(ultima)"; PARA=1; fi
        else haria "quitar las comprobaciones de salud que han vuelto"; ARG=1; fi;;
      "guion del kit en el robot:"*)
        if [ "$YA_PRE" = 1 ]; then falta "el guion del kit del robot sigue sin ser el de hoy después de «prepara»: mirar a mano"; PARA=1
        elif [ "$MODO" = hazlo ]; then YA_PRE=1
          remoto prepara cambia "timeout 900 bash $K/sesion.sh prepara"
          [ "$RC" = 99 ] && fin 99
          if [ "$RC" = 0 ]; then hecho "kit preparado (sesion.sh prepara)"; ARG=1; else falta "«sesion.sh prepara» falló (salida $RC): $(ultima)"; PARA=1; fi
        else haria "subir el guion del kit de hoy (sesion.sh prepara)"; ARG=1; fi;;
      "filtro: "*"su pose puede estar rota"*|"filtro: no se puede juzgar"*|"filtro: no puedo leer"*)
        if [ "$PEND" = 1 ]; then di "   (el filtro espera su reinicio: ya contado)"; else falta "el filtro, tras los reinicios: $(echo "$l" | cut -c1-160)"; PARA=1; fi;;
      *) falta "aviso que este guion no arregla: $(echo "$l" | cut -c1-200)"; PARA=1;;
    esac
  done <<EOF
$MIRAS
EOF
  [ "$PARA" = 1 ] && { DURO=1; break; }
  if [ "$MODO" != hazlo ] && [ "$ARG" = 1 ]; then break; fi            # mirando no va a cambiar: no se repite
  [ "$r" -ge "${RONDAS:-8}" ] && { falta "tras $r rondas siguen avisos en la comprobación de arranque: $(echo "$MIRAS" | head -n 2 | cut -c1-110 | tr '\n' ' ')"; break; }
  [ "$ESP" = 1 ] && duerme "${PAUSA:-30}" || duerme 5
done

# Un aviso que este guion no sabe arreglar, o un arreglo que no quedó, PARA la pasada: no se cambia nada más (ni la pose).
# Lo que sólo pide esperar (carga, ventanas del láser) no para: se sigue y queda dicho en FALTA.
[ "$DURO" = 1 ] && fin 1

# --- 6b · localizador en caliente (sólo si Adrián lo ha decidido para esta sesión) --------------------------------------
if [ "${LOC_OMNI:-0}" = 1 ] || [ -n "${LOC_ALFA5:-}" ]; then
  if [ "$LISTO" = 1 ]; then
    if [ "${LOC_OMNI:-0}" = 1 ]; then
      remoto loc_omni cambia "SI_ADRIAN=1 timeout 90 bash $R/amcl_modelo.sh omni"
      [ "$RC" = 99 ] && fin 99
      [ "$RC" = 0 ] && hecho "localizador: modelo omni EN CALIENTE · APUNTARLO en la declaración del día" || falta "el modelo omni no quedó puesto (salida $RC): $(ultima)"
    fi
    if [ -n "${LOC_ALFA5:-}" ]; then
      remoto loc_alfa5 cambia "SI_ADRIAN=1 timeout 120 bash $R/amcl_alfa5.sh pon $LOC_ALFA5"
      [ "$RC" = 99 ] && fin 99
      [ "$RC" = 0 ] && hecho "localizador: alpha5 $LOC_ALFA5 EN CALIENTE · APUNTARLO en la declaración del día" || falta "alpha5 no quedó puesto (salida $RC): $(ultima)"
    fi
  else falta "el localizador en caliente no se pone hasta que la puesta a punto esté LISTO"; fi
fi

# --- 7 · sonda del filtro (robot quieto, ANTES de la pose) -------------------------------------------------------------
SONDA=0
if [ "$PEND" = 0 ]; then
  di "7 · sonda del filtro"
  remoto sonda lee "timeout 150 bash $R/filtro_tras_reloj.sh sonda"
  case "$RC" in
    99) fin 99;;
    0) SONDA=1; di "   $(ultima)";;
    6) falta "hay una travesía en marcha: no se toca nada"; fin 6;;
    *) falta "la sonda del filtro no sale bien (salida $RC): $(ultima) · qué hacer lo dice esa línea; el reinicio forzado lo decide una persona";;
  esac
fi

# --- 8 · pose en A (no mueve el robot) -----------------------------------------------------------------------------------
POSE=0
if [ "$PEND" = 0 ] && [ "$SONDA" = 1 ] && [ "$LISTO" = 1 ]; then
  if [ "$MODO" != hazlo ]; then haria "dar la pose en A (no mueve el robot; pide ROBOT_EN_A=\"frase literal\")"
  elif [ -z "${ROBOT_EN_A:-}" ]; then falta "la pose en A: hace falta que conste que el robot está FÍSICAMENTE en A → ROBOT_EN_A=\"frase literal de Natan o de Adrián\""
  else
    di "8 · pose en A"
    if [ "$TR" -gt 0 ] && [ "${ARRANCA_SIN_ESPERA:-0}" != 1 ]; then while [ $(( $(date +%s) - TR )) -lt 12 ]; do sleep 2; done; fi   # al menos 10 s tras el reinicio
    remoto pose_a cambia "timeout 60 $ROB 'bash ~/summit_ab.sh pose A'"
    [ "$RC" = 99 ] && fin 99
    if [ "$RC" = 0 ] && printf '%s\n' "$SAL" | grep -q 'initialpose publicada'; then POSE=1; hecho "pose en A dada · $(printf '%s\n' "$SAL" | grep '^AMCL ahora' | cut -c1-90)"
    else falta "la pose en A no quedó dada (salida $RC): $(ultima)"; fi
  fi
elif [ "$PEND" = 0 ]; then di "8 · pose en A: no se da hasta que la sonda y la puesta a punto estén bien"; fi

# --- 9 · mirada del kit del filtro (sólo lee; medio núcleo unos 35 s) ---------------------------------------------------
if [ "$POSE" = 1 ]; then
  di "9 · mirada del kit del filtro"
  remoto kit_filtro lee "timeout 120 $ROB 'bash ~/kit_ekf_laser/guiones/mira.sh sonda'"
  [ "$RC" = 99 ] && fin 99
  RIT=$(printf '%s\n' "$SAL" | grep '^average rate:' | awk '{printf "%s ", $3}')
  if printf '%s\n' "$SAL" | grep -q 'ODOM_FRAME=robot_odom_ekf'; then
    set -- $RIT
    if [ $# -ge 2 ]; then di "   AMCL cuelga del filtro · odometría por láser $1 por segundo · filtrada $2 por segundo (el 23-dic en reposo: 8,9 y 30)"
    else falta "la mirada del kit del filtro no da los dos ritmos (láser y filtrada): mirarla en $O"; fi
  else falta "AMCL no figura colgado del filtro (ODOM_FRAME=robot_odom_ekf no aparece): mirar la salida en $O"; fi
fi

# --- 10 · variante de llegada de B1: UNA lectura (no se vuelve a aplicar) -----------------------------------------------
if [ "$PEND" = 0 ] && [ "$LISTO" = 1 ]; then
  di "10 · variante de llegada"
  remoto b1_mira lee "timeout 120 bash $K/prueba_b1.sh mira"
  [ "$RC" = 99 ] && fin 99
  if printf '%s\n' "$SAL" | grep -qF "la VARIANTE DE LLEGADA $B1_VARIANTE (sha $B1_SHA16"; then di "   cargada: $B1_VARIANTE (${B1_SHA16}…)"
  else falta "la variante de llegada no figura cargada ($B1_VARIANTE): aplicarla es la orden «preparacion_b1» de la plantilla y pide el sí de Adrián"; fi
fi

# --- 11 · primera mirada del chat de Natan (deja la marca del día para la puerta «robot en A») ---------------------------
if [ "$MODO" = hazlo ] && [ "$NF" = 0 ] && [ "$POSE" = 1 ]; then
  di "11 · primera mirada del chat (en_a.sh)"
  if [ -n "${ARRANCA_DOBLES:-}" ]; then remoto en_a lee "(local) bash en_a.sh"; else SAL=$(bash "$DEC/en_a.sh" 2>&1); RC=$?; fi
  case "$RC" in
    99) fin 99;;
    0|3) di "   hecha (salida $RC): $(ultima)";;
    *) falta "no pude leer el chat de Natan para la primera mirada (salida $RC): $(ultima)";;
  esac
elif [ "$MODO" != hazlo ] && [ "$PEND" = 0 ]; then haria "la primera mirada del chat de Natan (bash en_a.sh)"; fi

if [ "$NF" -gt 0 ]; then fin 1; fi
if [ "$NH" -gt 0 ]; then fin 3; fi
fin 0
