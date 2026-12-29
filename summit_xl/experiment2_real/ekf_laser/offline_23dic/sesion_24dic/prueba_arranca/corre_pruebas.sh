#!/bin/bash
# corre_pruebas.sh · 24-dic-2026 · pruebas de arranca.sh CON DOBLES Y SIN RED. No conecta con nada: arranca.sh, en prueba,
# contesta cada llamada con el fichero de pega de su nombre y, si falta, no llama a nada (salida 99).
# Cada rama se prueba por sus dos lados. Los textos de pega salen de las salidas guardadas del 23-dic (sesion_23dic/salidas).
#   bash corre_pruebas.sh            corre todo y acaba con «N de N»
#   ARRANCA=/ruta/a/otro/arranca.sh bash corre_pruebas.sh     prueba otra versión del guion con la misma batería
set -u
AQUI=$(cd "$(dirname "$0")" && pwd); ARR="${ARRANCA:-$AQUI/../arranca.sh}"
T=$(mktemp -d "${TMPDIR:-/tmp}/prueba_arranca.XXXXXX"); trap 'rm -rf "$T"' EXIT
OK=0; MAL=0; CASO=""; D=""; SALIDA=""; RCC=0
E=$(printf '\033')

pon() { printf '%s\n' "$3" > "$D/$1.txt"; echo "$2" > "$D/$1.rc"; }      # pon NOMBRE[.vez] RC TEXTO
quita() { rm -f "$D/$1.txt" "$D/$1.rc"; }
# estado «todo en su sitio»: reloj en hora, nada que reiniciar, puesta a punto hecha, nada que arreglar
caso() {
  CASO=$1; D="$T/$(echo "$1" | tr -c 'A-Za-z0-9\n' '_')"; rm -rf "$D"; mkdir -p "$D/salidas"
  pon vivo 0 "ROBOT_VIVO"
  pon filtro_mira 0 "[14:47:29] BIEN: el reloj no ha saltado desde que arrancó y sus dos programas están vivos. No hace falta reiniciarlo. (Si su pose es sana lo dice la sonda.)"
  pon loc_mira 0 "LOC BIEN: en marcha desde el 2026-12-23T13:41:53, después de poner el reloj (robot encendido hace 24 min)"
  pon filtro_hazlo 0 "[14:32:55] HECHO. Que no haya errores a los pocos segundos NO dice que la pose sea sana: eso lo dice la sonda."
  pon loc_hazlo 0 "LOC HECHO: reiniciado; en marcha desde el 2026-12-23T13:41:53"
  pon listo_estado 0 "  ${E}[32m✓${E}[0m Nav2 9/9 activos
${E}[32mLISTO${E}[0m · 1 aviso(s)"
  pon listo_arregla 0 "  ${E}[33m→${E}[0m activando amcl
${E}[32mLISTO${E}[0m · 0 aviso(s)"
  pon arranque_mira 0 "== Summit · 2026-12-23 14:50:00 CET · encendido hace 26 min · carga 6.10 6.90 5.80 · 8 núcleos
  [ OK ] reloj: va con el de la máquina del laboratorio (difieren 1 s)
  [ OK ] carga: 6.10 (para lanzar, 9,0 como mucho)
  [ OK ] cámaras: paradas
  [ OK ] comprobaciones de salud: quitadas en 13 de 13 contenedores
  [ OK ] filtro (láser + Kalman): ACTIVO, y AMCL cuelga de él (robot_odom_ekf)
  [ OK ] guion del kit en el robot: caf3ed1ceede4a3d, el de hoy
  [ OK ] ninguna travesía en marcha
== RESUMEN: todo como se dejó el 22-dic. Falta, UNA vez, con el robot quieto y ANTES de la pose en A: la sonda del filtro (bash ~/summit_sesiones/sesion_23dic/filtro_tras_reloj.sh sonda)."
  pon camaras_para 0 "CAM sensors-front-camera-1 parada
CAM sensors-top-camera-1 parada
CAM carga ahora: 7.10 7.40 6.00"
  pon salud_quita 0 "aaaaaaaaaaaa bbbbbbbbbbbb ekf-laser-ekf-laser-1
6.50 7.00 6.10"
  pon prepara 0 ">>> siguiente travesía: T69. Lote de hoy: lote_gpuedge_20261224"
  pon sonda 0 "[14:47:40] SONDA BIEN: la pose del filtro es de metros y está quieta, y el reloj no ha saltado desde que arrancó."
  pon pose_a 0 "=== pose inicial (-0.019, 0.018, -1.5°) · el robot debe estar FÍSICAMENTE ahí ===
initialpose publicada: (-0.019, 0.018, -1.5 deg) en robot_map
AMCL ahora:  (-0.02, 0.01) yaw -1°  σ x nan m  y nan m  yaw nan°"
  pon kit_filtro 0 "[14:48:14] ODOM_FRAME de localization: ODOM_FRAME=robot_odom_ekf
== frecuencia de /robot/laser_odom (6 s)
average rate: 8.850
== frecuencia de /robot/odometry/filtered (6 s)
average rate: 30.055"
  pon b1_mira 0 "--- leído del robot: llegada 0.1 m / 0.1 rad (comprobador) · 0.1 m (FollowPath) · traza true · acuse 1000 ms
>>> CARGADO AHORA, por las claves de llegada y el acuse leídos del robot: la VARIANTE DE LLEGADA b1_llegada_010_acuse1000.yaml (sha 698a2defd6106934…)"
  pon en_a 3 "en_a.sh: primera mirada del día: marca dejada; lo escrito antes no vale"
  pon loc_omni 0 "[15:40:30] HECHO: nav2_amcl::DifferentialMotionModel -> nav2_amcl::OmniMotionModel."
  pon loc_alfa5 0 "[16:33:26] HECHO: alpha5 0.2 -> 0.05."
}
ARRANQUE_MAL() {  # comprobación de arranque de un robot recién encendido: lo que salió el 23-dic a las 14:38
  printf '%s\n' "== Summit · 2026-12-23 14:38:46 CET · encendido hace 15 min · carga 9.21 7.34 4.88 · 8 núcleos
  [ OK ] reloj: va con el de la máquina del laboratorio (difieren 14 s)
  [MIRA] carga: 9.21, por encima de 9,0 → esperar (recién encendido tarda unos minutos en bajar)
  [MIRA] cámaras EN MARCHA: sensors-front-camera-1 sensors-top-camera-1 → pararlas como el 22-dic:  docker stop sensors-front-camera-1 sensors-top-camera-1
  [MIRA] comprobaciones de salud: quitadas en 12 de 13 · HAN VUELTO en: ekf-laser-ekf-laser-1 → quitarlas otra vez como el 22-dic (robot_salud_22dic.sh quita)
  [ OK ] filtro (láser + Kalman): ACTIVO, y AMCL cuelga de él (robot_odom_ekf)
  [MIRA] láser en el filtro, últimas ventanas de 30 s (aceptados/huecos): 236/1 212/2 230/0 · la peor = 7.1 barridos/s, por debajo de lo visto en reposo el 22-dic (250–282) → mirar la carga y repetir antes de lanzar
  [MIRA] guion del kit en el robot: 7282dcfa96bba2a1 ≠ el de hoy (caf3ed1ceede4a3d) → falta:  bash ~/summit_sesiones/20261218/sesion.sh prepara
  [ OK ] ninguna travesía en marcha
== RESUMEN: 5 cosa(s) que arreglar o mirar antes de lanzar: las líneas [MIRA] de arriba."
}
corre() {   # corre [VAR=valor ...] -- [argumentos de arranca.sh]
  local env=()
  while [ $# -gt 0 ] && [ "$1" != "--" ]; do env+=("$1"); shift; done; [ $# -gt 0 ] && shift
  rm -f "$D"/.cuenta_* "$D/LLAMADAS.txt"
  SALIDA=$(env -i PATH="/usr/bin:/bin" HOME="$T/casa_de_pega" ARRANCA_DOBLES="$D" ARRANCA_SALIDAS="$D/salidas" ARRANCA_SIN_ESPERA=1 ${env[@]+"${env[@]}"} /bin/bash "$ARR" "$@" 2>&1); RCC=$?
}
si() { OK=$((OK+1)); }
no() { MAL=$((MAL+1)); echo "  ✗ [$CASO] $*"; }
rc()       { [ "$RCC" = "$1" ] && si || no "salida $RCC, esperaba $1"; }
tiene()    { printf '%s\n' "$SALIDA" | grep -qF -- "$1" && si || no "falta el texto «${1}»"; }
no_tiene() { printf '%s\n' "$SALIDA" | grep -qF -- "$1" && no "sobra el texto «${1}»" || si; }
cambios()  { local c; c=$(grep '^cambia ' "$D/LLAMADAS.txt" 2>/dev/null | cut -d' ' -f2 | tr '\n' ' ' | sed 's/ $//'); [ "$c" = "$1" ] && si || no "cambios «${c}», esperaba «${1}»"; }
llama()    { grep -q " $1\$" "$D/LLAMADAS.txt" 2>/dev/null && si || no "no llamó a «${1}»"; }
no_llama() { grep -q " $1\$" "$D/LLAMADAS.txt" 2>/dev/null && no "llamó a «${1}» y no debía" || si; }
veces()    { local n; n=$(grep -c " $1\$" "$D/LLAMADAS.txt" 2>/dev/null); [ "${n:-0}" = "$2" ] && si || no "«${1}» llamado ${n:-0} veces, esperaba $2"; }
SI='SI_ADRIAN=si, tienes mi si (prueba)'; ENA='ROBOT_EN_A=robot in a (prueba)'

# ---------------- guardas de uso ----------------
caso "uso: modo desconocido";            corre -- patata;                rc 2; [ ! -f "$D/LLAMADAS.txt" ] && si || no "llamó a algo"
caso "hazlo sin el sí";                  corre -- hazlo;                 rc 2; tiene "sólo con el sí de Adrián"; [ ! -f "$D/LLAMADAS.txt" ] && si || no "llamó a algo"
caso "hazlo con el sí vacío";            corre "SI_ADRIAN=" -- hazlo;    rc 2; [ ! -f "$D/LLAMADAS.txt" ] && si || no "llamó a algo"
caso "mira con ROBOT_EN_A";              corre "$ENA" --;                rc 2; tiene "sólo valen con «hazlo»"; [ ! -f "$D/LLAMADAS.txt" ] && si || no "llamó a algo"
caso "mira con LOC_OMNI";                corre LOC_OMNI=1 --;            rc 2
caso "alpha5 distinto de 0.05";          corre "$SI" LOC_ALFA5=0.1 -- hazlo; rc 2; tiene "sólo admite 0.05"; [ ! -f "$D/LLAMADAS.txt" ] && si || no "llamó a algo"

# ---------------- falla cerrado sin dobles ----------------
caso "sin doble del primer paso";        quita vivo;         corre --;           rc 99; tiene "no llamo a nada real"
caso "sin doble a mitad (sonda)";        quita sonda;        corre --;           rc 99; cambios ""
caso "sin doble de un cambio";           quita filtro_hazlo; pon filtro_mira 5 "[..] HAY QUE REINICIARLO: arrancó ANTES de poner el reloj en hora."; corre "$SI" -- hazlo; rc 99; no_llama loc_hazlo

# ---------------- robot y reloj ----------------
caso "el robot no responde";             pon vivo 255 "ssh: connect to host summit-wifi port 22: Connection timed out"; corre N_ROBOT=3 --; rc 1; tiene "el robot no responde"; veces vivo 3; no_llama filtro_mira
caso "el robot responde al tercer intento"; pon vivo.1 255 "timeout"; pon vivo.2 255 "timeout"; pon vivo.3 0 "ROBOT_VIVO"; corre --; rc 3; veces vivo 3; llama filtro_mira
caso "reloj sin poner y nadie lo pone";  pon filtro_mira 3 "[22:04:50] PARO: el reloj del robot va 97431977 s distinto del de la máquina del laboratorio. Primero el reloj; después, esto."; corre N_RELOJ=4 --; rc 1; tiene "summit_clock.sh"; veces filtro_mira 4; no_llama loc_mira; cambios ""
caso "reloj puesto a la tercera mirada"; pon filtro_mira.1 3 "PARO: el reloj"; pon filtro_mira.2 3 "PARO: el reloj"; pon filtro_mira.3 0 "[..] BIEN: el reloj no ha saltado"; corre --; rc 3; veces filtro_mira 3; llama loc_mira
caso "reloj: con el sí tampoco lo pone él"; pon filtro_mira 3 "PARO: el reloj del robot va 97431977 s distinto"; corre "$SI" N_RELOJ=2 -- hazlo; rc 1; cambios ""

# ---------------- travesía en marcha: no se toca nada ----------------
caso "travesía en marcha (lo dice el filtro)";       pon filtro_mira 6 "[..] PARO: hay una travesía en marcha (2 procesos)."; corre "$SI" "$ENA" -- hazlo; rc 6; cambios ""; no_llama loc_mira
caso "travesía en marcha (lo dice la localización)"; pon loc_mira 6 "LOC PARO: hay una travesía en marcha (2 procesos): no se toca nada"; pon filtro_mira 5 "HAY QUE REINICIARLO"; corre "$SI" "$ENA" -- hazlo; rc 6; cambios ""
caso "travesía en marcha (lo dice la sonda)";        pon sonda 6 "[..] PARO: hay una travesía en marcha; la sonda gasta procesador"; corre "$SI" "$ENA" -- hazlo; rc 6; cambios ""; no_llama pose_a

# ---------------- no se puede juzgar ----------------
caso "filtro que no se puede juzgar";    pon filtro_mira 4 "[..] PARO: hay 2 contenedores con la etiqueta del filtro y no elijo yo"; corre "$SI" -- hazlo; rc 1; tiene "el filtro no se puede juzgar"; cambios ""; no_llama loc_mira
caso "localización que no se puede juzgar"; pon loc_mira 4 "LOC PARO: no encuentro el contenedor nav-loc-localization-1"; corre "$SI" -- hazlo; rc 1; tiene "la localización no se puede juzgar"; cambios ""

# ---------------- MIRA: recién encendido, con el reloj ya en hora ----------------
caso "mira · recién encendido"
pon filtro_mira 5 "[14:32:58] HAY QUE REINICIARLO: arrancó ANTES de poner el reloj en hora. Con el robot QUIETO:  bash …/filtro_tras_reloj.sh hazlo"
pon loc_mira 5 "LOC HAY QUE REINICIARLO: arrancó ANTES de poner el reloj en hora (figura el 2023-11-21T20:57:31)"
pon arranque_mira 0 "$(ARRANQUE_MAL)"
corre --; rc 3; cambios ""
tiene "haría: reiniciar el contenedor del filtro"; tiene "haría: reiniciar el contenedor de localización"
tiene "haría: parar las cámaras (sensors-front-camera-1 sensors-top-camera-1)"; tiene "haría: quitar las comprobaciones de salud"; tiene "haría: subir el guion del kit"
no_llama listo_estado; no_llama sonda; no_llama pose_a; no_llama b1_mira; no_llama en_a; veces arranque_mira 1
tiene "SÓLO HE MIRADO"; no_tiene "LISTO para el banco"

caso "mira · todo en su sitio";          corre --; rc 3; cambios ""; llama listo_estado; llama sonda; llama b1_mira; no_llama pose_a; no_llama kit_filtro; no_llama en_a
tiene "haría: dar la pose en A"; tiene "haría: la primera mirada del chat"; no_tiene "FALTA"

# ---------------- HAZLO: recién encendido, todo seguido ----------------
caso "hazlo · recién encendido, con CON_LISTO y robot en A"
pon filtro_mira 5 "[14:32:58] HAY QUE REINICIARLO: arrancó ANTES de poner el reloj en hora."
pon loc_mira 5 "LOC HAY QUE REINICIARLO: arrancó ANTES de poner el reloj en hora (figura el 2023-11-21T20:57:31)"
pon listo_estado 1 "  ${E}[31m✗${E}[0m amcl inactivo
${E}[31mNO LISTO${E}[0m · 1 fallo(s) y 0 aviso(s): arriba, en rojo"
pon arranque_mira.1 0 "$(ARRANQUE_MAL)"
pon arranque_mira.2 0 "== Summit
  [MIRA] carga: 9.40, por encima de 9,0 → esperar (recién encendido tarda unos minutos en bajar)
== RESUMEN: 1 cosa(s) que arreglar o mirar antes de lanzar: las líneas [MIRA] de arriba."
corre "$SI" "$ENA" CON_LISTO=1 -- hazlo; rc 0
cambios "filtro_hazlo loc_hazlo listo_arregla camaras_para salud_quita prepara pose_a"
veces arranque_mira 3; llama sonda; llama kit_filtro; llama b1_mira; llama en_a
tiene "LISTO para el banco sin modelo"; tiene "pose en A dada"; no_tiene "FALTA"; tiene "odometría por láser 8.850 por segundo · filtrada 30.055"
grep -q "sí de Adrián: «si, tienes mi si (prueba)» · robot en A: «robot in a (prueba)» · CON_LISTO" "$D/salidas/REGISTRO.txt" && si || no "el sí no quedó en el registro"
# orden: la sonda ANTES de la pose, y los reinicios antes de la puesta a punto
o=$(cut -d' ' -f2 "$D/LLAMADAS.txt" | tr '\n' ' ')
case "$o" in *"filtro_hazlo loc_hazlo listo_estado listo_arregla "*"sonda pose_a kit_filtro b1_mira en_a "*) si;; *) no "orden de llamadas: $o";; esac

caso "hazlo · recién encendido, SIN CON_LISTO"
pon filtro_mira 5 "HAY QUE REINICIARLO"; pon loc_mira 5 "LOC HAY QUE REINICIARLO: arrancó ANTES"
pon listo_estado 1 "${E}[31mNO LISTO${E}[0m · 1 fallo(s) y 0 aviso(s): arriba, en rojo"
pon arranque_mira.1 0 "$(ARRANQUE_MAL)"
corre "$SI" "$ENA" -- hazlo; rc 1
cambios "filtro_hazlo loc_hazlo camaras_para salud_quita prepara"; no_llama listo_arregla; no_llama pose_a; no_llama en_a; llama sonda
tiene "NATAN lanza  bash ~/Desktop/summit_listo.sh"

caso "hazlo · todo en su sitio, sin ROBOT_EN_A";  corre "$SI" -- hazlo; rc 1; cambios ""; tiene "hace falta que conste que el robot está FÍSICAMENTE en A"; no_llama pose_a; no_llama en_a
caso "hazlo · todo en su sitio, con ROBOT_EN_A";  corre "$SI" "$ENA" -- hazlo; rc 0; cambios "pose_a"; llama en_a; tiene "LISTO para el banco"
caso "hazlo · sólo hay que reiniciar la localización"; pon loc_mira 5 "LOC HAY QUE REINICIARLO: está PARADO"; corre "$SI" "$ENA" -- hazlo; rc 0; cambios "loc_hazlo pose_a"
caso "hazlo · sólo hay que reiniciar el filtro";  pon filtro_mira 5 "HAY QUE REINICIARLO: el reloj ha saltado 40 s desde que arrancó"; corre "$SI" "$ENA" -- hazlo; rc 0; cambios "filtro_hazlo pose_a"

# ---------------- un reinicio que no queda bien ----------------
caso "el reinicio del filtro falla";     pon filtro_mira 5 "HAY QUE REINICIARLO"; pon loc_mira 5 "LOC HAY QUE REINICIARLO"; pon filtro_hazlo 4 "[..] NO HA QUEDADO BIEN → pegar a Claude"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios "filtro_hazlo"; no_llama loc_hazlo; no_llama pose_a
caso "el reinicio de la localización falla"; pon loc_mira 5 "LOC HAY QUE REINICIARLO"; pon loc_hazlo 4 "LOC NO HA QUEDADO BIEN: false"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios "loc_hazlo"; no_llama pose_a; no_llama listo_estado

# ---------------- puesta a punto ----------------
caso "summit_listo.sh lanzado y sigue NO LISTO"; pon listo_estado 1 "${E}[31mNO LISTO${E}[0m · 2 fallo(s) y 0 aviso(s)"; pon listo_arregla 1 "  ${E}[31m✗${E}[0m drives 3/4
${E}[31mNO LISTO${E}[0m · 1 fallo(s) y 0 aviso(s): arriba, en rojo"; corre "$SI" "$ENA" CON_LISTO=1 -- hazlo; rc 1; cambios "listo_arregla"; tiene "no deja LISTO"; tiene "drives 3/4"; no_llama pose_a
caso "puesta a punto sin veredicto legible"; pon listo_estado 124 "Terminated"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "NATAN lanza"; no_llama pose_a; no_llama b1_mira
caso "LISTO no se confunde con NO LISTO"; pon listo_estado 1 "${E}[31mNO LISTO${E}[0m · 1 fallo(s) y 3 aviso(s): arriba, en rojo"; corre --; rc 1; tiene "NATAN lanza"; no_tiene "haría: dar la pose"

# ---------------- comprobación de arranque ----------------
caso "aviso desconocido: se para";       pon arranque_mira 0 "  [MIRA] filtro ACTIVO pero AMCL usa «robot_odom»: dos fuentes para la misma transformada → NO mover; avisar a Claude
  [MIRA] cámaras EN MARCHA: sensors-front-camera-1 → pararlas
== RESUMEN: 2 cosa(s)"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "aviso que este guion no arregla"; veces arranque_mira 1
caso "el filtro sigue mal tras los reinicios"; pon arranque_mira 0 "  [MIRA] filtro: arrancó ANTES de poner el reloj: su pose puede estar rota sin dar ningún error. Con el robot QUIETO…
== RESUMEN: 1 cosa(s)"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "el filtro, tras los reinicios"
caso "error del filtro en su registro";  pon arranque_mira 0 "  [MIRA] filtro: 3 líneas de error en el registro de este arranque → pegar a Claude
== RESUMEN: 1 cosa(s)"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "aviso que este guion no arregla"; cambios ""
caso "las cámaras no se paran";          pon arranque_mira 0 "  [MIRA] cámaras EN MARCHA: sensors-front-camera-1 sensors-top-camera-1 → pararlas como el 22-dic
== RESUMEN: 1 cosa(s)"; pon camaras_para 4 "CAM sensors-top-camera-1 NO quedó parada (Running=true)"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios "camaras_para"; tiene "no quedaron paradas"; veces arranque_mira 1
caso "las cámaras vuelven a salir tras pararlas"; pon arranque_mira 0 "  [MIRA] cámaras EN MARCHA: sensors-front-camera-1 → pararlas como el 22-dic
== RESUMEN: 1 cosa(s)"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios "camaras_para"; veces camaras_para 1; tiene "siguen en marcha después de pararlas"; veces arranque_mira 2
caso "salud: vuelve a salir tras quitarla"; pon arranque_mira 0 "  [MIRA] comprobaciones de salud: quitadas en 12 de 13 · HAN VUELTO en: ekf-laser-ekf-laser-1 → quitarlas otra vez
== RESUMEN: 1 cosa(s)"; corre "$SI" "$ENA" -- hazlo; rc 1; veces salud_quita 1; tiene "siguen saliendo después de quitarlas"
caso "prepara falla";                    pon arranque_mira 0 "  [MIRA] guion del kit en el robot: 7282dcfa96bba2a1 ≠ el de hoy (caf3ed1ceede4a3d) → falta
== RESUMEN: 1 cosa(s)"; pon prepara 3 "despliega.sh: las huellas no coinciden"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios "prepara"; tiene "«sesion.sh prepara» falló"
caso "prepara: el kit sigue sin ser el de hoy"; pon arranque_mira 0 "  [MIRA] guion del kit en el robot: 7282dcfa96bba2a1 ≠ el de hoy (caf3ed1ceede4a3d) → falta
== RESUMEN: 1 cosa(s)"; corre "$SI" "$ENA" -- hazlo; rc 1; veces prepara 1; tiene "sigue sin ser el de hoy"
caso "sólo carga alta: espera y pasa";   pon arranque_mira.1 0 "  [MIRA] carga: 9.60, por encima de 9,0 → esperar
== RESUMEN: 1 cosa(s)"; pon arranque_mira.2 0 "  [MIRA] láser en el filtro, últimas ventanas de 30 s (aceptados/huecos): 200/2 · la peor = 6.7 barridos/s, por debajo de lo visto → mirar la carga
== RESUMEN: 1 cosa(s)"; corre --; rc 3; veces arranque_mira 3; cambios ""; no_tiene "FALTA"
caso "la carga no baja nunca";           pon arranque_mira 0 "  [MIRA] carga: 11.20, por encima de 9,0 → esperar
== RESUMEN: 1 cosa(s)"; corre "$SI" "$ENA" RONDAS=4 -- hazlo; rc 1; veces arranque_mira 4; tiene "tras 4 rondas siguen avisos"; cambios "pose_a"; no_llama en_a
caso "la comprobación de arranque no contesta"; pon arranque_mira 1 ">>> el robot no responde por SSH (¿encendido? la WiFi tarda un par de minutos)"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "la comprobación de arranque no contestó"
caso "comprobación de arranque sin resumen"; pon arranque_mira 0 "== Summit · cortado"; corre --; rc 1; tiene "no da un resumen legible"
caso "mira no repite la comprobación si hay arreglos"; pon arranque_mira 0 "$(ARRANQUE_MAL)"; corre --; rc 3; veces arranque_mira 1; cambios ""

# ---------------- sonda, pose, kit del filtro, variante, chat ----------------
caso "sonda mal";                        pon sonda 7 "[..] SONDA MAL: la pose del filtro no es sana (lejos de su origen, o se mueve con el robot quieto)"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios ""; no_llama pose_a; tiene "la sonda del filtro no sale bien"
caso "la pose no queda dada";            pon pose_a 0 "ssh: connect to host summit-wifi: timed out"; corre "$SI" "$ENA" -- hazlo; rc 1; cambios "pose_a"; tiene "la pose en A no quedó dada"; no_llama kit_filtro; no_llama en_a
caso "la pose sale con código de error"; pon pose_a 124 "initialpose publicada: (-0.019, 0.018, -1.5 deg) en robot_map"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "la pose en A no quedó dada"
caso "AMCL no cuelga del filtro";        pon kit_filtro 0 "[14:48:14] ODOM_FRAME de localization: ODOM_FRAME=robot_odom
average rate: 8.8
average rate: 30.0"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "AMCL no figura colgado del filtro"; no_llama en_a
caso "el kit del filtro no da ritmos";   pon kit_filtro 0 "[14:48:14] ODOM_FRAME de localization: ODOM_FRAME=robot_odom_ekf
average rate: 8.8"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "no da los dos ritmos"
caso "variante de llegada no cargada";   pon b1_mira 0 ">>> NO coincide con la variante de llegada: llegada 0.25 m"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "la variante de llegada no figura cargada"; no_llama en_a
caso "otra variante cargada";            pon b1_mira 0 ">>> CARGADO AHORA, por las claves de llegada y el acuse leídos del robot: la VARIANTE DE LLEGADA b1_llegada_025.yaml (sha aaaaaaaaaaaaaaaa…)"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "no figura cargada"
caso "no se puede leer el chat";         pon en_a 5 "en_a.sh: no pude leer el chat"; corre "$SI" "$ENA" -- hazlo; rc 1; tiene "no pude leer el chat de Natan"
caso "el chat ya dice robot en A";       pon en_a 0 "en_a.sh: CONSTA"; corre "$SI" "$ENA" -- hazlo; rc 0

# ---------------- localizador en caliente ----------------
caso "localizador: omni y alpha5 con el sí";  corre "$SI" "$ENA" LOC_OMNI=1 LOC_ALFA5=0.05 -- hazlo; rc 0; cambios "loc_omni loc_alfa5 pose_a"; tiene "APUNTARLO en la declaración del día"
caso "localizador: sólo omni";                corre "$SI" "$ENA" LOC_OMNI=1 -- hazlo; rc 0; cambios "loc_omni pose_a"; no_llama loc_alfa5
caso "localizador: sin pedirlo no se toca";   corre "$SI" "$ENA" -- hazlo; rc 0; no_llama loc_omni; no_llama loc_alfa5
caso "localizador: omni no queda puesto";     pon loc_omni 4 "[..] NO QUEDÓ COMO SE PIDIÓ: mirar a mano"; corre "$SI" "$ENA" LOC_OMNI=1 -- hazlo; rc 1; tiene "el modelo omni no quedó puesto"; no_llama en_a
caso "localizador: no se pone sin puesta a punto"; pon listo_estado 1 "${E}[31mNO LISTO${E}[0m · 1 fallo(s)"; corre "$SI" "$ENA" LOC_OMNI=1 -- hazlo; rc 1; no_llama loc_omni; tiene "no se pone hasta que la puesta a punto"

# ---------------- ninguna pasada en «mira» cambia nada (repaso de todos los casos anteriores en modo mira) ----------------
caso "mira nunca cambia · recién encendido con todo mal"
pon filtro_mira 5 "HAY QUE REINICIARLO"; pon loc_mira 5 "LOC HAY QUE REINICIARLO"; pon listo_estado 1 "NO LISTO · 1 fallo(s)"; pon arranque_mira 0 "$(ARRANQUE_MAL)"; pon sonda 7 "SONDA MAL"
corre --; rc 3; cambios ""; grep -q '^cambia ' "$D/LLAMADAS.txt" && no "hay una llamada de cambio en mira" || si

echo
echo "== arranca.sh con dobles: $OK de $((OK+MAL)) comprobaciones bien · $(date '+%F %T') · guion $(shasum -a 256 "$ARR" | cut -c1-16)"
[ "$MAL" = 0 ]
