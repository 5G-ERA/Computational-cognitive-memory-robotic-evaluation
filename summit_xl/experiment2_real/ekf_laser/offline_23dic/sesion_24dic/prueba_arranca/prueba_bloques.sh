#!/bin/bash
# prueba_bloques.sh DIR_BLOQUES · 24-dic-2026 · prueba AISLADA de loc_bloque.sh y camaras_bloque.sh con un Docker y un
# pgrep DE PEGA delante en el PATH. Corre en Linux (los bloques usan «date -d» de GNU, como el robot). No conecta con
# nada ni llama al Docker de verdad: todo pasa en una carpeta temporal. Cada rama, por sus dos lados.
set -u
BL=${1:?falta la carpeta de los bloques}; F=$(mktemp -d /tmp/pega_bloques.XXXXXX); trap 'rm -rf "$F"' EXIT
mkdir -p "$F/bin"
cat > "$F/bin/docker" <<'PEGA'
#!/bin/bash
# docker de pega: su estado son ficheros de $PEGA. Apunta cada llamada en $PEGA/llamadas.
echo "$*" >> "$PEGA/llamadas"
case "$1" in
  ps) exit "$(cat "$PEGA/ps_rc" 2>/dev/null || echo 0)";;
  inspect)
    c="${@: -1}"
    [ -f "$PEGA/no_existe_$c" ] && exit 1
    case "$3" in
      *StartedAt*) cat "$PEGA/estado_$c" 2>/dev/null || exit 1;;
      *) cat "$PEGA/corre_$c" 2>/dev/null || echo true;;
    esac;;
  restart) c="${@: -1}"; r=$(cat "$PEGA/restart_rc" 2>/dev/null || echo 0); [ "$r" = 0 ] && [ -f "$PEGA/estado_tras_$c" ] && cp "$PEGA/estado_tras_$c" "$PEGA/estado_$c"; exit "$r";;
  stop) shift; for c in "$@"; do [ -f "$PEGA/no_para_$c" ] || echo false > "$PEGA/corre_$c"; done; exit 0;;
  *) exit 0;;
esac
PEGA
cat > "$F/bin/pgrep" <<'PEGA'
#!/bin/bash
n=$(cat "$PEGA/travesia" 2>/dev/null || echo 0); i=0; while [ "$i" -lt "$n" ]; do echo $((4000+i)); i=$((i+1)); done; [ "$n" -gt 0 ]
PEGA
chmod +x "$F/bin/docker" "$F/bin/pgrep"
OK=0; MAL=0; CASO=""; SAL=""; RC=0; L=nav-loc-localization-1
limpia() { CASO=$1; rm -rf "$F/e"; mkdir -p "$F/e"; }
iso() { date -u -d "@$1" '+%Y-%m-%dT%H:%M:%S.733749633Z'; }
corre() {  # corre BLOQUE [VAR=valor ...]
  local b=$1; shift
  SAL=$(env -i PATH="$F/bin:/usr/bin:/bin" PEGA="$F/e" LOC_ESPERA=0 "$@" bash -s < "$BL/$b" 2>&1); RC=$?
}
si() { OK=$((OK+1)); }; no() { MAL=$((MAL+1)); echo "  ✗ [$CASO] $* · salida: $(echo "$SAL" | tail -n 1 | cut -c1-150)"; }
rc() { [ "$RC" = "$1" ] && si || no "salida $RC, esperaba $1"; }
tiene() { echo "$SAL" | grep -qF -- "$1" && si || no "falta «$1»"; }
llamo() { grep -q "^$1" "$F/e/llamadas" 2>/dev/null && si || no "no llamó a docker $1"; }
no_llamo() { grep -q "^$1" "$F/e/llamadas" 2>/dev/null && no "llamó a docker $1 y no debía" || si; }
AHORA=$(date -u +%s)

# ---- localización ----
limpia "loc mira · arrancó hace 100 s";          echo "true $(iso $((AHORA-100)))" > "$F/e/estado_$L"; corre loc_bloque.sh ACC=mira; rc 0; tiene "LOC BIEN"; no_llamo restart
limpia "loc mira · arrancó en 2023";             echo "true 2023-11-21T20:57:31.123456789Z" > "$F/e/estado_$L"; corre loc_bloque.sh ACC=mira; rc 5; tiene "ANTES de poner el reloj en hora (figura el 2023-11-21T20:57:31)"; no_llamo restart
limpia "loc mira · sin ACC es mira";             echo "true 2023-11-21T20:57:31.123456789Z" > "$F/e/estado_$L"; corre loc_bloque.sh; rc 5; no_llamo restart
limpia "loc mira · parado";                      echo "false $(iso $((AHORA-100)))" > "$F/e/estado_$L"; corre loc_bloque.sh ACC=mira; rc 5; tiene "está PARADO"; no_llamo restart
limpia "loc mira · arranque en el futuro";       echo "true $(iso $((AHORA+3600)))" > "$F/e/estado_$L"; corre loc_bloque.sh ACC=mira; rc 5; tiene "en el futuro"
limpia "loc mira · Docker no responde";          echo 1 > "$F/e/ps_rc"; corre loc_bloque.sh ACC=mira; rc 4; tiene "Docker no responde"
limpia "loc mira · no hay contenedor";           touch "$F/e/no_existe_$L"; corre loc_bloque.sh ACC=mira; rc 4; tiene "no encuentro el contenedor"
limpia "loc mira · arranque ilegible";           echo "true <no value>" > "$F/e/estado_$L"; corre loc_bloque.sh ACC=mira; rc 4; tiene "no puedo leer cuándo arrancó"
limpia "loc mira · travesía en marcha";          echo "true 2023-11-21T20:57:31.1Z" > "$F/e/estado_$L"; echo 2 > "$F/e/travesia"; corre loc_bloque.sh ACC=mira; rc 6; tiene "travesía en marcha"
limpia "loc hazlo · travesía en marcha";         echo "true 2023-11-21T20:57:31.1Z" > "$F/e/estado_$L"; echo 2 > "$F/e/travesia"; corre loc_bloque.sh ACC=hazlo; rc 6; no_llamo restart
limpia "loc hazlo · arrancó en 2023";            echo "true 2023-11-21T20:57:31.1Z" > "$F/e/estado_$L"; echo "true $(iso $AHORA)" > "$F/e/estado_tras_$L"; corre loc_bloque.sh ACC=hazlo; rc 0; tiene "LOC HECHO: reiniciado"; llamo "restart -t 10 $L"
[ "$(grep -c '^restart' "$F/e/llamadas")" = 1 ] && si || no "más de un reinicio"
limpia "loc hazlo · estaba bien: no reinicia";   echo "true $(iso $((AHORA-100)))" > "$F/e/estado_$L"; corre loc_bloque.sh ACC=hazlo; rc 0; tiene "LOC BIEN"; no_llamo restart
limpia "loc hazlo · el reinicio falla";          echo "true 2023-11-21T20:57:31.1Z" > "$F/e/estado_$L"; echo 1 > "$F/e/restart_rc"; corre loc_bloque.sh ACC=hazlo; rc 4; tiene "ha fallado"
limpia "loc hazlo · tras reiniciar sigue parado"; echo "false 2023-11-21T20:57:31.1Z" > "$F/e/estado_$L"; echo "false $(iso $AHORA)" > "$F/e/estado_tras_$L"; corre loc_bloque.sh ACC=hazlo; rc 4; tiene "NO HA QUEDADO BIEN"

# ---- cámaras ----
C1=sensors-front-camera-1; C2=sensors-top-camera-1
limpia "cámaras · las dos se paran";             corre camaras_bloque.sh "CAM=$C1 $C2"; rc 0; tiene "$C1 parada"; tiene "$C2 parada"; llamo "stop $C1 $C2"
limpia "cámaras · una no se para";               touch "$F/e/no_para_$C2"; corre camaras_bloque.sh "CAM=$C1 $C2"; rc 4; tiene "$C2 NO quedó parada"
limpia "cámaras · nombre que no es de cámara";   corre camaras_bloque.sh "CAM=$C1 nav-loc-navigation-1"; rc 4; tiene "no tiene nombre de cámara"; no_llamo stop
limpia "cámaras · nombre con cola";              corre camaras_bloque.sh "CAM=sensors-x-camera-1;rm"; rc 4; no_llamo stop
limpia "cámaras · sin nombres";                  corre camaras_bloque.sh; rc 4; tiene "no me han dicho"; no_llamo stop
limpia "cámaras · travesía en marcha";           echo 1 > "$F/e/travesia"; corre camaras_bloque.sh "CAM=$C1 $C2"; rc 6; no_llamo stop

echo "== bloques con Docker de pega: $OK de $((OK+MAL)) comprobaciones bien · $(date '+%F %T %Z') · $(uname -sr | cut -c1-40) · loc $(sha256sum "$BL/loc_bloque.sh" | cut -c1-12) cam $(sha256sum "$BL/camaras_bloque.sh" | cut -c1-12)"
[ "$MAL" = 0 ]
