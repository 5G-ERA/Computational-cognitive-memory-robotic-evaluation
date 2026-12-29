#!/usr/bin/env python3
"""Genera corre_rt.sh a partir de corre_rc.sh cambiando UNA sola línea (la que lanza ensayo_rc.py) · 25-nov-2026.

Todo lo demás —arranque del simulador y de Nav2 por ensayo, comprobación del sha de B1 contra el MANIFIESTO y contra el
literal, parámetros vivos, ROS_LOG_DIR en el destino, relleno a 120 s de los cerrados, parada— queda byte a byte igual.
La línea nueva lanza planta_ros.py con la política de las variables de entorno:
  la política sale del NOMBRE del trabajo (RT_<política>__<trial_id>, plan_lazo.py) y sus artefactos, la configuración y
  el rango, de $RT/congelado.json (politica_de_trabajo.py), el mismo manifiesto que abre D4. RT = carpeta runtime/ en la
  máquina (variable de entorno de la cola). El mapa de Nav2 es el mismo $FN del banco.
  python3 genera_corre_rt.py corre_rc.sh corre_rt.sh

O-6 (25-nov, 15:5x CET, revisión estática antes del primer humo; arreglos/PLANES_Y_D4.md §3) — tres cambios más, cada
uno contado como los demás:
  (a) bucle_rt.py: se cambian las TRES «cola_rc.sh», no sólo las dos entre comillas. La del contenedor de la A6000
      (inner = "… rca_%d/cola_rc.sh …") seguía lanzando la cola de la RECOGIDA, es decir B1 en lazo abierto con
      ensayo_rc.py, no el runtime.
  (b) los destinos del lazo cerrado van a carpetas propias del banco: abierto → rt/, sellado → rt_D4_sellado/,
      prueba_ruta → rt_prueba/. Antes «sellado» escribía en <banco>/D4_reserva_sellada, la carpeta de la D4 de la
      RECOGIDA (sellada con chmod a-w: o fallaba al escribir o mezclaba episodios con D4), y «abierto» en sus corridas/.
  (c) planta_ros.py se lanza con $PY_RT: por defecto $A/venv_c25/bin/python, el venv con sklearn 1.5.2 (D-RT2,
      arreglos/c25_maquinas/instala_venv_c25.sh); si no existe, el python3 del sistema, como antes.
"""
import hashlib, os, sys

VIEJA = ("( cd $B && nice -n 10 python3 $B/ensayo_rc.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas "
         "--b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )")
NUEVA = ('eval "$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json)"   # POLITICA ARTEFACTOS RTCFG RANGO\n'
         "( cd $B && RC_GUIONES=$B nice -n 10 $PY_RT $RT/planta_ros.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas "
         "--b1 $SHA --config $NOMBRE --politica $POLITICA --artefactos $ARTEFACTOS --runtime-config $RTCFG --rango $RANGO "
         "--mapa-nav $FN >> $C/$NOMBRE.txt 2>&1 )")
# (c): el python de planta_ros. $A vale lo mismo en el anfitrión y dentro del contenedor de la A6000 (montado), así que
# el venv en $A/venv_c25 sirve en los dos sin pasar variables a docker; sin venv, el python3 del sistema (C2.5 no carga).
PY_LINEA = 'PY_RT=${PY_RT:-$A/venv_c25/bin/python}; [ -x "$PY_RT" ] || PY_RT=python3\n'
# (b): destinos propios del lazo cerrado — (texto en corre_rc.sh, texto nuevo, veces)
DESTINOS_CORRE = (("  abierto) R=$B;;", "  abierto) R=$B/rt;;", 1), ("  sellado) R=$B/D4_reserva_sellada;;", "  sellado) R=$B/rt_D4_sellado;;", 1),
                  ("  prueba_ruta) R=$B/ruta_prueba;;", "  prueba_ruta) R=$B/rt_prueba;;", 1))
DESTINOS_COLA = (("sellado) R=$B/D4_reserva_sellada;; prueba_ruta) R=$B/ruta_prueba;; *) R=$B;;",
                  "sellado) R=$B/rt_D4_sellado;; prueba_ruta) R=$B/rt_prueba;; *) R=$B/rt;;", 1),)
SUB_BUCLE = (('SUB = {"abierto": "", "sellado": "D4_reserva_sellada", "prueba_ruta": "ruta_prueba"}',
              'SUB = {"abierto": "rt", "sellado": "rt_D4_sellado", "prueba_ruta": "rt_prueba"}', 1),)


def sustituye(t, cambios, nombre):
    for a, b, n in cambios:
        if t.count(a) != n:
            sys.exit("%s: %r aparece %d veces, se esperaban %d: no se genera nada" % (nombre, a, t.count(a), n))
        t = t.replace(a, b)
    return t


def main():
    src, dst = sys.argv[1:3]; t = open(src).read()
    if t.count(VIEJA) != 1:
        sys.exit("corre_rc.sh no tiene exactamente una vez la línea de ensayo_rc.py: no se genera nada")
    u = t.replace(VIEJA, NUEVA).replace("# Recogida principal con B1 (25-nov-2026)",
                                        "# Lazo cerrado de la interfaz común (generado por genera_corre_rt.py desde corre_rc.sh sha %s)\n# Recogida principal con B1 (25-nov-2026)"
                                        % hashlib.sha256(t.encode()).hexdigest()[:16], 1)
    LA = "A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/rc_guiones\n"
    if u.count(LA) != 1:
        sys.exit("corre_rc.sh no tiene la línea de rutas esperada")
    u = u.replace(LA, LA + "RT=${RT:-$A/rt_runtime}\n" + PY_LINEA)
    u = sustituye(u, DESTINOS_CORRE, "corre_rc.sh")
    open(dst, "w").write(u)
    # cola_rt.sh y bucle_rt.py: las mismas, apuntando a corre_rt.sh / cola_rt.sh, con sus destinos propios
    d = os.path.dirname(os.path.abspath(src)); o = os.path.dirname(os.path.abspath(dst))
    for f, a, b, n, extra in (("cola_rc.sh", "bash $B/corre_rc.sh", "bash $B/corre_rt.sh", 2, DESTINOS_COLA),
                              ("bucle_rc.py", "cola_rc.sh", "cola_rt.sh", 3, SUB_BUCLE)):
        t2 = open(os.path.join(d, f)).read()
        if t2.count(a) != n:
            sys.exit("%s: %r aparece %d veces, se esperaban %d" % (f, a, t2.count(a), n))
        t2 = sustituye(t2.replace(a, b), extra, f)
        open(os.path.join(o, f.replace("_rc", "_rt")), "w").write(t2)
        print("generado %s (%d sustituciones de %r y %d de destino)" % (f.replace("_rc", "_rt"), n, a, len(extra)))
    import difflib
    dif = [l for l in difflib.unified_diff(t.splitlines(), u.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    print("generado %s · %d líneas quitadas (ensayo_rc.py y 3 destinos) y %d puestas (cabecera, RT, planta_ros.py y 3 destinos)"
          % (dst, sum(l[0] == "-" for l in dif), sum(l[0] == "+" for l in dif)))


if __name__ == "__main__":
    main()
