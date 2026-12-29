#!/usr/bin/env python3
"""hace_kit_C.py · 24-dic-2026 · genera el guion CANDIDATO C a partir del guion B en vigor (summit_ab_robusto.sh, caf3ed1c…).

No toca el kit: lee el guion B y escribe OTRO fichero. Cada cambio se aplica sobre un texto que tiene que aparecer UNA
vez; si el guion de partida no es el esperado (huella) o un ancla no casa, no escribe nada.

Lo que añade (y sólo eso):
  · cuatro variables, apagadas por defecto (AJUSTE_NODO, AJUSTE_AXIAL, AJUSTE_PY, AJUSTE_TOPE);
  · dos funciones: alinea_parada(), que con AJUSTE_NODO=1 lanza ajuste_parada.py y con cualquier otra cosa llama a la
    alinear() de siempre, y corta_ajuste(), que corta ese programa si está en marcha;
  · el cambio de la ÚNICA llamada `alinear "$EJE" 1.5` por `alinea_parada "$EJE" 1.5` (y el rótulo de esa línea del
    registro, que sin las variables queda igual);
  · `corta_ajuste` en `para` y al principio de la trampa de señales (sin programa en marcha no hace nada);
  · una línea más en `seco`, sólo con AJUSTE_NODO=1; y su bloque de cabecera.
alinear(), el corte, la decisión, el cruce, los objetivos de Nav2 y todos los umbrales quedan como están.

  python3 hace_kit_C.py GUION_B.sh SALIDA.sh
"""
import hashlib, io, sys

ESPERADA = 'caf3ed1ceede4a3d'

CABECERA = '''#   bash ~/summit_ab_robusto.sh donde        # SIN MOVER: dónde está el robot respecto al punto de pre-cruce pedido
#
# 24-dic-2026 · CANDIDATO C · SIN APROBAR NI DESPLEGAR · NUNCA HA CORRIDO EN EL ROBOT (sólo pruebas sin robot).
# Pedido de Adrián del 24-dic: «el robot debe llegar bien a los objetivos de pose». SIN LAS VARIABLES ESTE GUION HACE LO
# MISMO QUE EL GUION B: la única llamada que cambia, alinea_parada(), llama entonces a la alinear() de siempre.
#  l) AJUSTE_NODO=1: la alineación del paso 2 la hace UN programa (AJUSTE_PY, ~/ajuste_parada.py) en vez del bucle de
#     pulsos de alinear(): pide a AMCL UNA actualización sin movimiento, toma esa pose como ancla y gira en lazo cerrado
#     sobre la odometría a 20 Hz, con la MISMA ley y los MISMOS topes que alinear() (1,2 · error entre 0,05 y 0,20 rad/s,
#     0,20 por encima de 5,7° con el cruce por Nav2, tolerancia 1,5°, 25 s). Deja la base parada y un resumen sin
#     posiciones en la carpeta de la travesía (ajuste_<hora>.json).
#  m) AJUSTE_AXIAL=1 (sólo con AJUSTE_NODO=1): además, si AMCL dice que el robot quedó CORTO a lo largo del eje, avanza
#     recto lo que falta (hasta 0,35 m) a 0,06 m/s mirando el láser de delante, vuelve a preguntar a AMCL y repite hasta
#     3 veces. NUNCA retrocede y no corrige el desvío lateral (la base no se mueve de lado). ES MOVIMIENTO NUEVO.
#     OJO: con AJUSTE_AXIAL=1 la compensación de 0,18 m del conductor (--compensa-corto, sólo en recolocaciones) tiene que
#     ir APAGADA, o el robot acabaría esos 0,18 m más allá de lo que pidió el modelo. Eso es un cambio de la declaración.
#     OJO: el programa pide a AMCL 1 actualización sin movimiento (2 o más con el ajuste axial) antes del corte; alinear()
#     no pedía ninguna. Puede cambiar la nube de AMCL que lee la guarda en el corte, hacia cualquier lado.
#  El programa corre en su propio grupo de procesos y el guion lo espera con `wait`: `para` y una señal al guion lo
#  cortan al momento (corta_ajuste), y él solo manda el cero y sale si el guion muere.
#  Si el programa no está, no puede empezar (sin datos, sin AMCL, nadie escucha las órdenes), no deja resultado o se
#  pasa de AJUSTE_TOPE (80 s), el guion manda su cero y alinea con la alinear() de siempre. Si acaba sin alinear o con una
#  parada de seguridad, el guion decide como hoy con el rumbo de AMCL (5,7° con cruce por Nav2; 3,5° con el de láser).
#  No cambian: los objetivos de Nav2, los umbrales de llegada (0,30 y 0,20 m), el punto de paso, el corte, la espera de
#  la decisión ni el cruce (un objetivo de Nav2 básico, I141).
'''

VARIABLES = '''AYUDANTE=${AYUDANTE:-1}; AYUDANTE_PY=${AYUDANTE_PY:-$HOME/ayudante_ros.py}; AYU_DIR=${AYU_DIR:-}; AYU_PID=""; IR_IGUAL=0
AJUSTE_NODO=${AJUSTE_NODO:-0}; AJUSTE_AXIAL=${AJUSTE_AXIAL:-0}; AJUSTE_PY=${AJUSTE_PY:-$HOME/ajuste_parada.py}; AJUSTE_TOPE=${AJUSTE_TOPE:-80}
'''

FUNCION = '''  python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)"
}

# --- (CANDIDATO C, 24-dic-2026, SIN APROBAR NI DESPLEGAR) Alineación por UN programa, apagada por defecto ----------
# corta_ajuste: corta el programa de ajuste si está en marcha (su grupo de procesos). Sin programa no hace nada.
corta_ajuste() {
  [ -f "$AB/ajuste_hijo.pid" ] || return 0
  kill -INT -- -"$(cat "$AB/ajuste_hijo.pid")" 2>/dev/null; rm -f "$AB/ajuste_hijo.pid"; return 0
}
# alinea_parada EJE TOL → 0 alineado · 1 no (y el guion decide como siempre con el rumbo de AMCL).
# Sin AJUSTE_NODO=1 es exactamente alinear(). Con él lanza ajuste_parada.py con el punto de la parada ($AX, $AY) y el
# eje, en su propio grupo de procesos (como vigilado()) y esperándolo con `wait`, para que una señal al guion corra su
# trampa al momento. Al volver manda SIEMPRE el cero del guion. Sólo se fía de un resultado escrito cuyo código coincide
# con la salida del proceso (un python que revienta también sale con 1 o 2): 0 = alineado; 1 o 2 = no alineado o parada
# de seguridad; cualquier otra cosa (3 = no pudo empezar y no movió nada, sin resultado, tope de tiempo) → alinear().
alinea_parada() {
  local eje=$1 tol=$2 sal extra="" L rc cod pid
  [ "${AJUSTE_NODO:-0}" = 1 ] || { alinear "$eje" "$tol"; return $?; }
  [ -f "$AJUSTE_PY" ] || { say "    ajuste: falta $AJUSTE_PY · alineo como siempre"; alinear "$eje" "$tol"; return $?; }
  sal="$RUN/ajuste_$(date +%H%M%S).json"; rm -f "$sal" "${sal%.json}.txt"
  [ "${AJUSTE_AXIAL:-0}" = 1 ] && extra="$extra --axial"
  [ "${CRUCE_MODO:-laser}" = nav2 ] && extra="$extra --sobre 5.7"
  setsid timeout -k 5 "${AJUSTE_TOPE:-80}" python3 "$AJUSTE_PY" --x "$AX" --y "$AY" --eje "$eje" --tol-rumbo "$tol" $extra \\
      --cmd "$CMD" --odom "$ODOM" --padre $$ --salida "$sal" > "${sal%.json}.txt" 2>>"$RUN/ajuste.err" < /dev/null &
  pid=$!; echo $pid > "$AB/ajuste_hijo.pid"
  wait $pid; rc=$?
  rm -f "$AB/ajuste_hijo.pid"
  para_base
  L=$(tail -n 1 "${sal%.json}.txt" 2>/dev/null)
  cod=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1])).get('codigo'))" "$sal" 2>/dev/null || echo "")
  say "    ${L:-ajuste: sin línea de resultado} · salida $rc"
  if [ -n "$cod" ] && [ "$cod" = "$rc" ]; then
    case "$cod" in
      0) return 0;;
      1|2) return 1;;
    esac
  fi
  say "    ajuste: no pudo empezar o no dejó resultado (salida $rc, código «${cod:-ninguno}»): alineo como siempre"
  alinear "$eje" "$tol"
}
'''

CAMBIOS = [
    # (ancla, texto nuevo); cada ancla tiene que aparecer UNA vez
    ('#   bash ~/summit_ab_robusto.sh donde        # SIN MOVER: dónde está el robot respecto al punto de pre-cruce pedido\n', CABECERA),
    ('AYUDANTE=${AYUDANTE:-1}; AYUDANTE_PY=${AYUDANTE_PY:-$HOME/ayudante_ros.py}; AYU_DIR=${AYU_DIR:-}; AYU_PID=""; IR_IGUAL=0\n', VARIABLES),
    ('  python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)"\n}\n', FUNCION),
    ('    say "--- 2) alineo con el eje ${EJE}°"\n    if ! alinear "$EJE" 1.5; then\n',
     '    AJ_ROT=""; if [ "${AJUSTE_NODO:-0}" = 1 ]; then AJ_ROT=" · con ajuste_parada.py"; [ "${AJUSTE_AXIAL:-0}" = 1 ] && AJ_ROT="$AJ_ROT y ajuste a lo largo del eje"; fi\n'
     '    say "--- 2) alineo con el eje ${EJE}°$AJ_ROT"\n'
     '    if ! alinea_parada "$EJE" 1.5; then\n'),
    ('  [ -f "$AB/robusto_hijo.pid" ] && kill -INT -- -"$(cat $AB/robusto_hijo.pid)" 2>/dev/null\n',
     '  [ -f "$AB/robusto_hijo.pid" ] && kill -INT -- -"$(cat $AB/robusto_hijo.pid)" 2>/dev/null\n'
     '  corta_ajuste                                    # (candidato C) el programa de ajuste, si está en marcha\n'),
    ('  trap \'say "señal recibida: cancelo y paro"; cancela_todo;', '  trap \'corta_ajuste; say "señal recibida: cancelo y paro"; cancela_todo;'),
]


def main():
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(2)
    b = io.open(sys.argv[1], 'rb').read()
    h = hashlib.sha256(b).hexdigest()[:16]
    if h != ESPERADA:
        print('NO: el guion de partida tiene la huella %s y esperaba %s' % (h, ESPERADA)); sys.exit(1)
    t = b.decode('utf-8')
    for a, n in CAMBIOS:
        if t.count(a) != 1:
            print('NO: un ancla aparece %d veces (esperaba 1): %r' % (t.count(a), a[:70])); sys.exit(1)
        t = t.replace(a, n)
    # la línea de `seco` con las huellas: una más, sólo con AJUSTE_NODO=1
    ancla = '  echo "scripts       $(for f in "$SUMMIT_AB" "$CRUZA" "$LATIDO_PY" "$FOTO_PY" "$AYUDANTE_PY"; do'
    if t.count(ancla) != 1:
        print('NO: la línea de scripts de `seco` aparece %d veces' % t.count(ancla)); sys.exit(1)
    i = t.index(ancla); j = t.index('\n', i) + 1
    # con `if`, no con `&&`: es la última orden de `seco` y su salida no puede pasar de 0 a 1 con la variable apagada
    t = t[:j] + ('  if [ "${AJUSTE_NODO:-0}" = 1 ]; then echo "ajuste        $([ -f "$AJUSTE_PY" ] && echo "$(basename "$AJUSTE_PY") $(sha256sum "$AJUSTE_PY" | cut -c1-12)" || echo "FALTA $AJUSTE_PY")'
                 ' · axial ${AJUSTE_AXIAL:-0} · tope ${AJUSTE_TOPE:-80} s"; fi\n') + t[j:]
    io.open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
    print('escrito %s · %d líneas · huella %s (parte de %s)' % (sys.argv[2], t.count('\n'), hashlib.sha256(t.encode('utf-8')).hexdigest()[:16], h))


if __name__ == '__main__':
    main()
