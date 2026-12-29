#!/usr/bin/env python3
"""hace_kit_C.py · 24-dic-2026 · versión 2 · genera el guion CANDIDATO C a partir del guion B en vigor (summit_ab_robusto.sh, caf3ed1c…).

No toca el kit: lee el guion B y escribe OTRO fichero. Cada cambio se aplica sobre un texto que tiene que aparecer UNA
vez; si el guion de partida no es el esperado (huella) o un ancla no casa, no escribe nada.

Lleva DOS cosas separadas:

 A) LA PARADA A MANO, siempre activa (lo único que cambia con las variables apagadas):
  · `para` deja primero la marca ~/ab/para_pedido, manda TERM (no INT) al grupo de la travesía y espera a que escriba
    su FIN antes de la segunda señal;
  · la travesía mira esa marca (si_para_pedido) justo antes de cada cosa que mueve la base: al entrar en vigilado()
    (todo objetivo de Nav2), antes de cada pulso de alinear(), antes del cruce por láser y antes y después del
    programa de ajuste; `corre` la borra al empezar.

 B) EL PROGRAMA DE AJUSTE, apagado por defecto:
  · cuatro variables (AJUSTE_NODO, AJUSTE_AXIAL, AJUSTE_PY, AJUSTE_TOPE);
  · alinea_parada(), que con AJUSTE_NODO=1 lanza ajuste_parada.py y con cualquier otra cosa llama a la alinear() de
    siempre, y corta_ajuste(), que corta ese programa si está en marcha (en `para` y en la trampa de señales);
  · el cambio de la ÚNICA llamada `alinear "$EJE" 1.5` por `alinea_parada "$EJE" 1.5` (y el rótulo de esa línea del
    registro, que sin las variables queda igual);
  · una línea más en `seco`, sólo con AJUSTE_NODO=1; y su bloque de cabecera.
El corte, la decisión, el cruce, los objetivos de Nav2 y todos los umbrales quedan como están.

  python3 hace_kit_C.py GUION_B.sh SALIDA.sh
"""
import hashlib, io, sys

ESPERADA = 'caf3ed1ceede4a3d'

CABECERA = '''#   bash ~/summit_ab_robusto.sh donde        # SIN MOVER: dónde está el robot respecto al punto de pre-cruce pedido
#
# 24-dic-2026 · CANDIDATO C (versión 2) · SIN APROBAR NI DESPLEGAR · NUNCA HA CORRIDO EN EL ROBOT (sólo pruebas sin robot).
# Pedido de Adrián del 24-dic: «el robot debe llegar bien a los objetivos de pose». Lleva DOS cosas separadas.
#
#  A) LA PARADA A MANO (siempre activa: es lo ÚNICO que cambia respecto al guion B con las variables apagadas).
#     Por qué: una travesía lanzada con `lanza` corre en segundo plano y hereda la señal INT IGNORADA. La INT que
#     mandaba `para` no le hacía nada, y el guion sólo se enteraba con la TERM del final, después de cancelar, de tres
#     ceros y de 2 s. Entre tanto podía mandar otro pulso de alinear() u otro objetivo de Nav2 (visto en el banco de
#     palo, sin robot; en las fichas de las travesías del 21 al 23-dic ninguna acabó con una parada a mano).
#     Qué cambia: `para` deja primero la marca ~/ab/para_pedido y manda TERM (no INT) al grupo de la travesía, que
#     corre su trampa enseguida; después cancela y manda los ceros como antes, y espera a que la travesía escriba su
#     FIN (hasta PARA_ESPERA s, 30) antes de la segunda señal. La travesía mira la marca justo antes de cada cosa que
#     mueve la base (un objetivo de Nav2, un pulso de alinear(), el programa de ajuste, el cruce por láser): con la
#     marca puesta cancela, manda el cero y acaba PARADO_A_MANO sin mandar nada más. `corre` borra la marca al empezar.
#     La seta y el mando siguen siendo la parada de verdad: esto es sólo la parada por programa.
#
#  B) EL PROGRAMA DE AJUSTE (apagado por defecto: sin las variables el paso 2 es la alinear() de siempre).
#  l) AJUSTE_NODO=1: la alineación del paso 2 la hace UN programa (AJUSTE_PY, ~/ajuste_parada.py) en vez del bucle de
#     pulsos de alinear(). Pide a AMCL UNA actualización sin movimiento, toma esa pose como ancla y gira con una orden
#     CONTINUA a 20 Hz en lazo cerrado sobre la odometría. NO es la misma ley que alinear(), que manda pulsos de 0,3 s y
#     mira entre pulso y pulso. Usa sus mismas velocidades (1,2 · error, entre 0,05 y 0,20 rad/s; 0,20 por encima de
#     5,7° con el cruce por Nav2), su misma tolerancia (1,5°) y sus mismos 25 s por giro. Como la orden es continua
#     lleva dos frenos propios: si mandando el máximo (0,20 rad/s) el rumbo cambia menos de 0,3° por segundo durante
#     2 s seguidos, deja de girar (NO_GIRA); y nunca manda más giro acumulado que cinco veces (error + 5°)
#     (PRESUPUESTO). Sólo da el giro por bueno con la base PARADA. Deja un resumen sin posiciones en la carpeta de la
#     travesía (ajuste_<hora>.json).
#  m) AJUSTE_AXIAL=1 (sólo con AJUSTE_NODO=1 y SÓLO con el cruce por Nav2; con el cruce por láser no se usa): además,
#     si AMCL dice que el robot quedó CORTO a lo largo del eje, avanza recto a 0,06 m/s mirando el láser de delante,
#     vuelve a preguntar a AMCL y repite hasta 3 veces. Topes: en total nunca manda avanzar más de lo que faltaba al
#     principio + 0,10 m, ni más de 0,35 m; no avanza si la nube de AMCL es más ancha de 0,20 m o no se conoce; y si
#     tras avanzar el rumbo se fue más de 10°, no lo corrige y lo dice. NUNCA retrocede y no corrige el desvío lateral
#     (la base no se mueve de lado). ES MOVIMIENTO NUEVO. AMCL puede leer de menos lo que falta: en el banco 2D
#     (simulación, versión 1) el robot acabó unos 0,06 m corto de verdad con AMCL diciendo que había llegado.
#     OJO: con AJUSTE_AXIAL=1 la compensación de 0,18 m del conductor (--compensa-corto, sólo en recolocaciones) tiene que
#     ir APAGADA, o el robot acabaría esos 0,18 m más allá de lo que pidió el modelo. Eso es un cambio de la declaración.
#     OJO: el programa pide a AMCL 1 actualización sin movimiento (2 o más con el ajuste axial) antes del corte; alinear()
#     no pedía ninguna. Puede cambiar la nube de AMCL que lee la guarda en el corte, hacia cualquier lado.
#  Qué hace el guion con la salida del programa (sólo se fía de un resultado escrito que coincide con esa salida):
#     0 = alineado y parado → sigue al corte · 1 = acabó sin alinear, 2 = parada de seguridad con algo ya mandado →
#     decide como hoy con el rumbo de AMCL (5,7° con cruce por Nav2; 3,5° con el de láser) · 4 = lo cortó una señal (o
#     el proceso murió por INT o TERM) → la travesía ACABA como PARADO_A_MANO, no sigue · cualquier otra cosa (3 = no
#     pudo empezar y no mandó nada, sin resultado, se pasó de AJUSTE_TOPE, 80 s) → manda su cero y alinea con alinear().
#  El programa corre en su propio grupo de procesos y el guion lo espera con `wait`. Una señal TERM al guion corta el
#  programa al momento (corta_ajuste); si el guion muere de golpe, el programa lo nota, manda el cero y sale.
#  Si el último objetivo de Nav2 no acabó por sí mismo (lo cortó el tope de su cliente), el guion cancela los objetivos
#  antes de lanzar el programa, para que no manden los dos a la vez.
#  No cambian: los objetivos de Nav2, los umbrales de llegada (0,30 y 0,20 m), el punto de paso, el corte, la espera de
#  la decisión ni el cruce (un objetivo de Nav2 básico, I141).
'''

VARIABLES = '''AYUDANTE=${AYUDANTE:-1}; AYUDANTE_PY=${AYUDANTE_PY:-$HOME/ayudante_ros.py}; AYU_DIR=${AYU_DIR:-}; AYU_PID=""; IR_IGUAL=0
AJUSTE_NODO=${AJUSTE_NODO:-0}; AJUSTE_AXIAL=${AJUSTE_AXIAL:-0}; AJUSTE_PY=${AJUSTE_PY:-$HOME/ajuste_parada.py}; AJUSTE_TOPE=${AJUSTE_TOPE:-80}
PARA_F=$AB/para_pedido; EN_CORRE=0     # (candidato C) la marca que deja `para`; sólo la travesía (rama corre) la mira
'''

FUNCION = '''  python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)"
}

# --- (CANDIDATO C, 24-dic-2026, SIN APROBAR NI DESPLEGAR) A · La parada a mano ---------------------------------------
# si_para_pedido: fuera de una travesía, o sin la marca de `para`, no hace nada. Con la marca, la travesía no manda nada
# más: cancela los objetivos, manda el cero y termina como PARADO_A_MANO (lo mismo que su trampa de señales).
si_para_pedido() {
  [ "${EN_CORRE:-0}" = 1 ] && [ -f "$PARA_F" ] || return 0
  say "    PARA pedido a mano (marca $(basename "$PARA_F")): no mando nada más · cancelo y paro"
  cancela_todo; para_base
  fin PARADO_A_MANO 3
}

# --- (CANDIDATO C, 24-dic-2026, SIN APROBAR NI DESPLEGAR) B · Alineación por UN programa, apagada por defecto --------
# inicio_de PID: cuándo arrancó ese proceso (en tics desde el arranque de la máquina). Vacío si no existe.
inicio_de() { sed 's/^.*) //' "/proc/$1/stat" 2>/dev/null | cut -d' ' -f20; }
# corta_ajuste: corta el programa de ajuste si está en marcha (su grupo de procesos). Sin programa no hace nada. El
# fichero lleva el pid Y su hora de arranque: si ese pid es ahora otro proceso (fichero viejo), no se le manda nada.
corta_ajuste() {
  local p i
  [ -f "$AB/ajuste_hijo.pid" ] || return 0
  read -r p i < "$AB/ajuste_hijo.pid"; rm -f "$AB/ajuste_hijo.pid"
  case "$p" in ''|*[!0-9]*) return 0;; esac
  [ -z "$i" ] || [ "$(inicio_de "$p")" = "$i" ] || return 0
  kill -INT -- -"$p" 2>/dev/null; return 0
}
# alinea_parada EJE TOL → 0 alineado · 1 no (y el guion decide como siempre con el rumbo de AMCL).
# Sin AJUSTE_NODO=1 es exactamente alinear(). Con él lanza ajuste_parada.py con el punto de la parada ($AX, $AY) y el
# eje, en su propio grupo de procesos (como vigilado()) y esperándolo con `wait`, para que una señal al guion corra su
# trampa al momento. Al volver manda SIEMPRE el cero del guion. Sólo se fía de un resultado escrito cuyo código coincide
# con la salida del proceso (un python que revienta también sale con 1 o 2): 0 = alineado; 1 o 2 = no alineado o parada
# de seguridad. Si el programa salió CORTADO por una señal (salida 4, o muerto por INT o TERM), o si hay un PARA pedido,
# la travesía TERMINA aquí. Cualquier otra cosa (3 = no pudo empezar y no mandó nada, sin resultado, tope de tiempo) →
# alinear().
alinea_parada() {
  local eje=$1 tol=$2 sal extra="" L rc cod pid
  [ "${AJUSTE_NODO:-0}" = 1 ] || { alinear "$eje" "$tol"; return $?; }
  [ -f "$AJUSTE_PY" ] || { say "    ajuste: falta $AJUSTE_PY · alineo como siempre"; alinear "$eje" "$tol"; return $?; }
  si_para_pedido
  # si el último objetivo de Nav2 no acabó por sí mismo (lo cortó el tope de su cliente) puede seguir vivo en Nav2 y
  # mandar a la vez que el programa: se cancela antes
  [ "${NAV_ACABO:-1}" = 1 ] || { say "    ajuste: el último objetivo de Nav2 no acabó por sí mismo: cancelo los objetivos antes de ajustar"; cancela_todo; }
  sal="$RUN/ajuste_$(date +%H%M%S).json"; rm -f "$sal" "${sal%.json}.txt"
  if [ "${AJUSTE_AXIAL:-0}" = 1 ]; then
    if [ "${CRUCE_MODO:-laser}" = nav2 ]; then extra="$extra --axial"
    else say "    ajuste: el avance a lo largo del eje sólo se usa con el cruce por Nav2: aquí sólo alineo"; fi
  fi
  [ "${CRUCE_MODO:-laser}" = nav2 ] && extra="$extra --sobre 5.7"
  setsid timeout -k 5 "${AJUSTE_TOPE:-80}" python3 "$AJUSTE_PY" --x "$AX" --y "$AY" --eje "$eje" --tol-rumbo "$tol" $extra \\
      --cmd "$CMD" --odom "$ODOM" --padre $$ --salida "$sal" > "${sal%.json}.txt" 2>>"$RUN/ajuste.err" < /dev/null &
  pid=$!; echo "$pid $(inicio_de $pid)" > "$AB/ajuste_hijo.pid"
  wait $pid; rc=$?
  rm -f "$AB/ajuste_hijo.pid"
  para_base
  L=$(tail -n 1 "${sal%.json}.txt" 2>/dev/null)
  cod=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1])).get('codigo'))" "$sal" 2>/dev/null || echo "")
  say "    ${L:-ajuste: sin línea de resultado} · salida $rc"
  si_para_pedido
  case "$rc" in 4|130|143)
    say "    ajuste: el programa salió CORTADO por una señal (salida $rc, código «${cod:-ninguno}»): no sigo · cancelo y paro"
    cancela_todo; para_base
    fin PARADO_A_MANO 3;;
  esac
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

PARA_B = '''para)
  say "PARA pedido a mano"
  [ -f "$PIDF" ] && kill -INT -- -"$(cat $PIDF)" 2>/dev/null
  [ -f "$AB/robusto_hijo.pid" ] && kill -INT -- -"$(cat $AB/robusto_hijo.pid)" 2>/dev/null
  pkill -INT -f "[c]ruza_vano(_v2)?[.]py" 2>/dev/null   # (24-nov) "[c]ruza_vano.py" no casaba con cruza_vano_v2.py
  cancela_todo; for i in 1 2 3; do para_base; done
  sleep 2; [ -f "$PIDF" ] && kill -- -"$(cat $PIDF)" 2>/dev/null; rm -f "$PIDF"
  rm -f "${CORTE_MARCA:-$AB/CORTE_ALINEADO.json}.espera_decision"   # (18-dic) si el guion murió sin pasar por FIN, que no quede «esperando»
  echo "parado: objetivos de Nav2 cancelados, cruce cortado y cero a la base" ;;
'''

PARA_C = '''para)
  : > "$PARA_F"                                   # (candidato C) lo PRIMERO: con esta marca la travesía no manda nada más
  say "PARA pedido a mano"
  KP=$(cat "$PIDF" 2>/dev/null)
  [ -f "$AB/robusto_hijo.pid" ] && kill -INT -- -"$(cat $AB/robusto_hijo.pid)" 2>/dev/null
  corta_ajuste                                    # (candidato C) el programa de ajuste, si está en marcha
  pkill -INT -f "[c]ruza_vano(_v2)?[.]py" 2>/dev/null   # (24-nov) "[c]ruza_vano.py" no casaba con cruza_vano_v2.py
  # (candidato C) TERM, y no INT, al grupo de la travesía: lanzada con `lanza` (segundo plano, sin terminal) hereda INT
  # IGNORADA y su trampa de INT no puede dispararse; la de TERM sí, y corre enseguida (corta, cancela, cero y FIN).
  case "$KP" in ''|*[!0-9]*) KP=""; rm -f "$PIDF";; *) kill -TERM -- -"$KP" 2>/dev/null;; esac
  cancela_todo; for i in 1 2 3; do para_base; done
  # (candidato C) antes de la segunda señal se espera a que la travesía escriba su FIN (al escribirlo borra $PIDF), para
  # no cortarle a medias la cancelación y el cero de su trampa. Los ceros de aquí arriba ya están mandados.
  if [ -n "$KP" ]; then
    for i in $(seq 1 $(( ${PARA_ESPERA:-30} * 2 ))); do
      [ "$(cat "$PIDF" 2>/dev/null)" = "$KP" ] && kill -0 "$KP" 2>/dev/null || break; sleep 0.5
    done
    if [ "$(cat "$PIDF" 2>/dev/null)" = "$KP" ]; then kill -- -"$KP" 2>/dev/null; rm -f "$PIDF"; fi
  fi
  rm -f "${CORTE_MARCA:-$AB/CORTE_ALINEADO.json}.espera_decision"   # (18-dic) si el guion murió sin pasar por FIN, que no quede «esperando»
  echo "parado: objetivos de Nav2 cancelados, cruce cortado y cero a la base" ;;
'''

TRAMPA_B = '''  trap 'say "señal recibida: cancelo y paro"; cancela_todo; pkill -INT -f "[c]ruza_vano(_v2)?[.]py"; para_base; fin PARADO_A_MANO 3' INT TERM
'''
TRAMPA_C = '''  trap 'corta_ajuste; say "señal recibida: cancelo y paro"; cancela_todo; pkill -INT -f "[c]ruza_vano(_v2)?[.]py"; para_base; fin PARADO_A_MANO 3' INT TERM
  EN_CORRE=1; rm -f "$PARA_F"     # (candidato C) desde aquí la travesía mira la marca de `para`; una marca de antes no vale
'''

CAMBIOS = [
    # (ancla, texto nuevo); cada ancla tiene que aparecer UNA vez
    ('#   bash ~/summit_ab_robusto.sh donde        # SIN MOVER: dónde está el robot respecto al punto de pre-cruce pedido\n', CABECERA),
    ('AYUDANTE=${AYUDANTE:-1}; AYUDANTE_PY=${AYUDANTE_PY:-$HOME/ayudante_ros.py}; AYU_DIR=${AYU_DIR:-}; AYU_PID=""; IR_IGUAL=0\n', VARIABLES),
    # A · la parada a mano
    ('vigilado() {\n  local out=$1; shift; LASER_MUDO=0\n',
     'vigilado() {\n  local out=$1; shift; LASER_MUDO=0\n'
     '  si_para_pedido                                  # (candidato C) con un PARA pedido no se manda otro objetivo\n'),
    ('    scan_ok || { para_base; say "    láser mudo al alinear: paro"; return 1; }\n',
     '    scan_ok || { para_base; say "    láser mudo al alinear: paro"; return 1; }\n'
     '    si_para_pedido                                # (candidato C) con un PARA pedido no se manda otro pulso\n'),
    ('    python3 "$CRUZA" --metros "$METROS_EF" --csv "$CSV" --cmd "$CMD" > "$RUN/cruce_$INTENTO.txt" 2>&1\n',
     '    si_para_pedido                                # (candidato C) con un PARA pedido no se lanza el cruce\n'
     '    python3 "$CRUZA" --metros "$METROS_EF" --csv "$CSV" --cmd "$CMD" > "$RUN/cruce_$INTENTO.txt" 2>&1\n'),
    (PARA_B, PARA_C),
    (TRAMPA_B, TRAMPA_C),
    # B · el programa de ajuste
    ('  python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)"\n}\n', FUNCION),
    ('    say "--- 2) alineo con el eje ${EJE}°"\n    if ! alinear "$EJE" 1.5; then\n',
     '    AJ_ROT=""; if [ "${AJUSTE_NODO:-0}" = 1 ]; then AJ_ROT=" · con ajuste_parada.py"; [ "${AJUSTE_AXIAL:-0}" = 1 ] && [ "${CRUCE_MODO:-laser}" = nav2 ] && AJ_ROT="$AJ_ROT y ajuste a lo largo del eje"; fi\n'
     '    say "--- 2) alineo con el eje ${EJE}°$AJ_ROT"\n'
     '    if ! alinea_parada "$EJE" 1.5; then\n'),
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
                 ' · axial ${AJUSTE_AXIAL:-0}$([ "${AJUSTE_AXIAL:-0}" = 1 ] && [ "${CRUCE_MODO:-laser}" != nav2 ] && echo " (NO se usa: sólo con el cruce por Nav2)")'
                 ' · tope ${AJUSTE_TOPE:-80} s"; fi\n') + t[j:]
    # si_para_pedido: una definición y cinco llamadas (vigilado, alinear, cruce por láser, y antes y después del programa)
    llamadas = [l for l in t.split('\n') if l.strip().split(' ')[0] == 'si_para_pedido']
    if len(llamadas) != 5 or t.count('\nsi_para_pedido() {\n') != 1:
        print('NO: si_para_pedido tiene %d llamadas (esperaba 5)' % len(llamadas)); sys.exit(1)
    io.open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
    print('escrito %s · %d líneas · huella %s (parte de %s)' % (sys.argv[2], t.count('\n'), hashlib.sha256(t.encode('utf-8')).hexdigest()[:16], h))


if __name__ == '__main__':
    main()
