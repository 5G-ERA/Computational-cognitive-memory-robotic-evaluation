#!/bin/bash
# corre_pruebas.sh · 23-dic-2026 · pruebas SIN ROBOT de filtro_bloque.sh (v2) y arranque_bloque.sh (v3) con el docker de pega.
# Cada caso corre dos veces: con el guion leído de fichero y por la entrada estándar (bash -s), que es como llega al robot por ssh.
#   bash corre_pruebas.sh            todo (unos 6 min: los casos de reinicio esperan lo que espera el guion)
D=$(dirname "$(readlink -f "$0")"); S=$(dirname "$D")
export PATH="$D:$PATH" HOME="$D/casa" KIT_EKF="$D/kit_ekf" PEGA_MARCA="$D/.reiniciado"
PASA=0; FALLA=0
limpia() { [ -s "$PEGA_MARCA" ] && kill "$(cat "$PEGA_MARCA")" 2>/dev/null; rm -f "$PEGA_MARCA"; }
# prueba GUION NOMBRE RC_ESPERADO PATRON [VAR=valor ...]      (G_DESFASE=N: el reloj del laboratorio va N s por delante)
prueba() {
  local guion=$1 nombre=$2 esp=$3 pat=$4 via out rc p0 g; shift 4
  for via in fichero entrada; do
    limpia; sleep 600 > /dev/null 2>&1 < /dev/null & p0=$!
    g=$(( $(date +%s) + ${G_DESFASE:-0} ))
    if [ $via = fichero ]; then out=$(env "$@" PEGA_PID=$p0 G=$g HOY=${HOY:-x} bash "$S/$guion" 2>&1); rc=$?
    else out=$(env "$@" PEGA_PID=$p0 G=$g HOY=${HOY:-x} bash -s < "$S/$guion" 2>&1); rc=$?; fi
    kill $p0 2>/dev/null; limpia
    if [ "$rc" = "$esp" ] && echo "$out" | grep -q -E "$pat"; then PASA=$((PASA+1)); echo "PASA  $nombre [$via] rc=$rc"
    else FALLA=$((FALLA+1)); echo "FALLA $nombre [$via] rc=$rc (esperado $esp; patrón «$pat»)"; echo "$out" | cut -c1-220 | sed 's/^/        /'; fi
  done
}
F=filtro_bloque.sh
prueba $F "mira · todo bien"                       0 "BIEN: el reloj no ha saltado"              ACC=mira  ESCENA=bien
prueba $F "mira · arrancó en 2023"                 5 "arrancó ANTES de poner el reloj"           ACC=mira  ESCENA=reloj
prueba $F "mira · el reloj saltó 90 s después"     5 "el reloj ha saltado (8[5-9]|9[0-5]) s"     ACC=mira  ESCENA=salto90
prueba $F "mira · el reloj fue 300 s atrás"        5 "el reloj ha saltado -(29[5-9]|30[0-5]) s"  ACC=mira  ESCENA=atras
prueba $F "mira · Docker no da su arranque"        5 "no puedo leer cuándo arrancó"              ACC=mira  ESCENA=sinfecha
prueba $F "mira · filtro caído y de 2023"          5 "arrancó ANTES.*tiene 0 de sus 2"           ACC=mira  ESCENA=caido
prueba $F "mira · dos contenedores"                4 "hay 2 contenedores"                        ACC=mira  ESCENA=dos
prueba $F "mira · ninguno y AMCL lo espera"        4 "AMCL espera al filtro"                     ACC=mira  ESCENA=ninguno
prueba $F "mira · ninguno y AMCL en ruedas"        0 "nada que hacer"                            ACC=mira  ESCENA=ninguno_ruedas
prueba $F "mira · contenedor parado"               4 "PARADO"                                    ACC=mira  ESCENA=mal
G_DESFASE=500 prueba $F "mira · reloj sin poner"   3 "PARO: el reloj del robot va"               ACC=mira  ESCENA=reloj
prueba $F "mira · no puede medir el salto"         0 "BIEN: el reloj no ha saltado.*no he podido medir el salto" ACC=mira ESCENA=sinpid
prueba $F "mira · Docker no responde"              4 "Docker no responde"                        ACC=mira  ESCENA=sindocker
prueba $F "mira · ni filtro ni AMCL"               4 "tampoco encuentro el de AMCL"              ACC=mira  ESCENA=sin_amcl
prueba $F "hazlo · Docker no responde"             4 "Docker no responde"                        ACC=hazlo ESCENA=sindocker
prueba $F "sonda · Docker no responde"             4 "Docker no responde"                        ACC=sonda ESCENA=sindocker SONDA_ESCENA=bien
prueba $F "hazlo · todo bien: no toca"             0 "No hace falta reiniciarlo"                 ACC=hazlo ESCENA=bien
prueba $F "hazlo · arrancó en 2023"                0 "HECHO"                                     ACC=hazlo ESCENA=reloj
prueba $F "hazlo · saltó 90 s"                     0 "HECHO"                                     ACC=hazlo ESCENA=salto90
prueba $F "hazlo · sin fecha"                      0 "HECHO"                                     ACC=hazlo ESCENA=sinfecha
prueba $F "hazlo · caído"                          0 "HECHO"                                     ACC=hazlo ESCENA=caido
prueba $F "hazlo · forzado estando bien"           0 "pedido a mano.*|HECHO"                     ACC=hazlo ESCENA=bien FUERZA=1
prueba $F "hazlo · el reinicio no lo levanta"      4 "NO HA QUEDADO BIEN"                        ACC=hazlo ESCENA=reloj RESTART_FALLA=1
prueba $F "sonda · sana"                           0 "SONDA BIEN"                                ACC=sonda ESCENA=bien SONDA_ESCENA=bien
prueba $F "sonda · kilómetros"                     7 "SONDA MAL"                                 ACC=sonda ESCENA=bien SONDA_ESCENA=km
prueba $F "sonda · se mueve quieto"                7 "SONDA MAL"                                 ACC=sonda ESCENA=bien SONDA_ESCENA=deriva
prueba $F "sonda · sin dato"                       7 "NO da dato"                                ACC=sonda ESCENA=bien SONDA_ESCENA=sindato
prueba $F "sonda · sana pero el reloj saltó 90 s"  7 "PERO el reloj ha saltado"                  ACC=sonda ESCENA=salto90 SONDA_ESCENA=bien
# con una travesía «en marcha» (un proceso de pega con ese nombre): ni reinicia ni sondea
bash -c 'exec -a "bash /x/summit_ab_robusto.sh corre" sleep 120' & PT=$!; sleep 0.5
prueba $F "hazlo · con travesía en marcha"         6 "hay una travesía en marcha"                ACC=hazlo ESCENA=reloj
prueba $F "sonda · con travesía en marcha"         6 "hay una travesía en marcha"                ACC=sonda ESCENA=bien
kill $PT 2>/dev/null
A=arranque_bloque.sh; KS=$(sha256sum "$HOME/summit_ab_robusto.sh" | cut -c1-16)
HOY=$KS prueba $A "arranque · todo bien"              0 "RESUMEN: todo como se dejó"                       ESCENA=bien
HOY=$KS prueba $A "arranque · filtro de 2023"         0 "arrancó ANTES de poner el reloj"                  ESCENA=reloj
HOY=$KS prueba $A "arranque · saltó 90 s"             0 "el reloj ha saltado (8[5-9]|9[0-5]) s"            ESCENA=salto90
HOY=$KS prueba $A "arranque · reloj 300 s atrás"      0 "el reloj ha saltado -(29[5-9]|30[0-5]) s"         ESCENA=atras
HOY=$KS prueba $A "arranque · sin fecha"              0 "no puedo leer cuándo arrancó"                     ESCENA=sinfecha
HOY=$KS prueba $A "arranque · caído"                  0 "hay 0 de sus 2 programas"                         ESCENA=caido
HOY=$KS prueba $A "arranque · dos contenedores"       0 "hay 2 contenedores con la etiqueta"               ESCENA=dos
HOY=$KS prueba $A "arranque · ninguno, AMCL espera"   0 "AMCL espera al filtro"                            ESCENA=ninguno
HOY=$KS prueba $A "arranque · cámaras y salud"        0 "cámaras EN MARCHA"                                ESCENA=mal
HOY=$KS G_DESFASE=500 prueba $A "arranque · reloj sin poner" 0 "no se puede juzgar hasta poner el reloj"   ESCENA=reloj
HOY=otro prueba $A "arranque · guion del kit viejo"   0 "≠ el de hoy"                                      ESCENA=bien
HOY=$KS prueba $A "arranque · no mide el salto"      0 "\(\? s\) \(OJO: no he podido medir el salto"   ESCENA=sinpid
HOY=$KS prueba $A "arranque · Docker no responde"    0 "Docker no responde"                               ESCENA=sindocker
HOY=$KS prueba $A "arranque · ni filtro ni AMCL"     0 "no encuentro el contenedor de AMCL"               ESCENA=sin_amcl
echo "== $PASA pasan · $FALLA fallan · $(date '+%T')"
[ $FALLA = 0 ]
