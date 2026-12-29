#!/usr/bin/env python3
"""Genera corre_rt.sh a partir de corre_rc.sh cambiando UNA sola línea (la que lanza ensayo_rc.py) · 25-nov-2026.

Todo lo demás —arranque del simulador y de Nav2 por ensayo, comprobación del sha de B1 contra el MANIFIESTO y contra el
literal, parámetros vivos, ROS_LOG_DIR en el destino, relleno a 120 s de los cerrados, parada— queda byte a byte igual.
La línea nueva lanza planta_ros.py con la política de las variables de entorno:
  la política sale del NOMBRE del trabajo (RT_<política>__<trial_id>, plan_lazo.py) y sus artefactos, la configuración y
  el rango, de $RT/congelado.json (politica_de_trabajo.py), el mismo manifiesto que abre D4. RT = carpeta runtime/ en la
  máquina (variable de entorno de la cola). El mapa de Nav2 es el mismo $FN del banco.

RECOGIDA V2 (26-nov-2026, tras HUMO_RUNTIME §3.4–§3.5): se genera desde los guiones de la v2 (guiones_v2/ en el Mac,
rv_guiones/ en las máquinas), no desde los del 25-nov (rc_guiones/):
  python3 genera_corre_rt.py ../../sesion_2026-11-26_recogida_v2/guiones_v2/corre_rc.sh corre_rt.sh
  · corre_rt.sh hereda de corre_rc.sh v2, sin tocarlas, la comprobación del sha de B1 (A1 49f9eac4…) y la del simulador
    del banco de B1 (sim2d.py c894a18c…, el láser sin sesgo común) en CADA arranque; el generador se niega si no están.
  · rutas de la v2: G = rv_guiones, bancos rvg_K (gpuedge) y rva_K (A6000).
  · bucle_rt.py usa salud_rt.salud (runtime/salud_rt.py) en lugar de salud_rc.salud: «Setting pose» = 2 +
    recolocaciones, sin leer la traza cuando t0_pared es nulo, y runtime.sistema como señal de sistema.
  · bucle_rt.py, guarda del lote: el ritmo se exige en los bancos con algún episodio que cruza. Un episodio que no cruza
    no trae llegadas de /robot/cmd_vel_nav (ritmo None) sin que el banco vaya mal; con la regla de la recogida, un banco
    con sólo episodios que no cruzan hacía fallar el lote entero. Un cruce sin ritmo sigue contando como banco sin
    medida (= no pasa), como en la recogida.
  · bucle_rt.py escribe el registro de cada cola en <banco>/rt/corridas/, no en <banco>/corridas/ (la de la recogida).

ARREGLOS FINALES (26-nov-2026, tras REVISION_RUNTIME_V2 §5; runtime_humo/ARREGLOS_FINALES.md):
  · corre_rt.sh comprueba la política y congelado.json (politica_de_trabajo.py) ANTES de «banco.sh arranca»: si no casan
    o el congelado no existe, «CONGELADO NO CASA» y no se arranca nada. Antes el «eval … exit 3» iba después de arrancar
    y salía con el simulador y Nav2 vivos y, en un destino cerrado, sin rellenar el tiempo.
  · corre_rt.sh lleva una trampa de salida (EXIT, INT, TERM): banco.sh para si el banco quedó arrancado y sin parar, y
    relleno hasta el múltiplo de PAD en los destinos cerrados por cualquier salida. Los caminos normales no cambian.
  · bucle_rt.limpia en la A6000: docker stop de los contenedores rva_* que lanzó este bucle y sigan vivos.

RONDA 3 (26-nov-2026, tras REVISION_FINALES §2.1, §2.3 y §3.1; runtime_humo/RONDA3.md) — sólo en bucle_rt.py:
  · limpia en gpuedge: las colas cola_rt.sh que lanzó ESTE bucle (self.procs; cada una con start_new_session, su propio
    grupo de procesos) se paran por GRUPO con os.killpg: SIGTERM (cola_rt.sh muere sin lanzar el trabajo siguiente y la
    trampa de corre_rt.sh para el banco), espera hasta ESPERA_COLA s a que el grupo quede vacío y, si no, SIGKILL. Después,
    lo de antes (pgrep con BANCO_ID=rvg_ y kill -INT por PID). Nunca toca un grupo que no lanzó.
  · SIGTERM al bucle (kill a secas) sale por el finally, como Ctrl-C: limpia corre también así.
  · «CONGELADO NO CASA» en un arranque PARA toda la evaluación (exit 6) con su motivo: es un error de configuración, no un
    fallo del sistema; no cuenta como «sin salida» ni acaba en excluidos_sistema.txt (cat. 10).
  · prueba previa antes del primer lote (prueba_previa): politica_de_trabajo.py para cada clase de trabajo de los lotes y
    prueba_carga.py con $PY_RT (cada política del congelado carga y decide en un estado sintético). Si no pasa, PARA (exit 6)
    en segundos y con su motivo.
  Los textos nuevos están en ronda3_bucle.py (al lado), para que este fichero no crezca con código entre comillas.

RONDA 4 (26-nov-2026, tras REVISION_RONDA3 §2.1, §2.4, §3.1 y §3.7; runtime_humo/RONDA4.md) — ronda4_bucle.py, después de
las de la ronda 3:
  · corre_rt.sh: politica_de_trabajo.py recibe el banco y los guiones ($B $G), para que el congelado cubra lo montado en
    el banco (corre_rt.sh, cola_rt.sh, banco.sh, ensayo*, celda, sim2d, mapas) y salud_rc/analiza_v3; pg() con
    «timeout --foreground» (sin él, timeout se pone en su propio grupo y el killpg de la cola no lo alcanza).
  · bucle_rt.py: guardados.txt por destino (sólo cuenta lo que pasó la guarda), huérfanos apartados antes del primer lote,
    lo del lote a medias apartado al salir, ESPERA_COLA = PAD + 30 s, prueba previa con cada banco y sin caerse por un
    TimeoutExpired, y limpia dice qué mató fuera de los grupos de las colas.

RONDA 5 (26-nov-2026, tras REVISION_RONDA4 §1.2, §1.3 y §3.6; runtime_humo/RONDA5.md) — ronda5_bucle.py, después de las
de la ronda 4:
  · corre_rt.sh: SINC distinto de 1 → «CONGELADO NO CASA» antes de nada (G-B).
  · bucle_rt.py: la guarda cuenta un sinc_ok None en un episodio que debía sincronizar como fallo (G-B); flock no
    bloqueante por máquina y por banco y PARA si hay procesos vivos de los bancos antes del primer lote (G-C);
    barre_huerfanos no aparta nada de un banco con procesos vivos; guardados.txt sin duplicados.

RONDA 6 (26-nov-2026, tras REVISION_RONDA5 §1 y §4; runtime_humo/RONDA6_ACTA.md) — ronda6_bucle.py, después de las de la
ronda 5. La defensa de raíz, el ACTA DE EVALUACIÓN en lista blanca (rt/acta.py):
  · corre_rt.sh: env -i con sólo las variables del acta (entorno_acta.py), PY_RT sin caída a python3, cerrojo en la
    entrada del banco ($B/bucle.lock, heredado del bucle por CERROJO_FD), congelado = el del lote (CONGELADO_SHA),
    politica_de_trabajo.py con el acta, la lista y el destino, sello por trabajo y planta_ros.py con el acta.
  · cola_rt.sh: el mismo cerrojo al empezar; «ya hecho» sólo con el sello de ahora; exit 0 al acabar, 3 si no empieza.
  · bucle_rt.py: --acta y --acta-sha (prepara_acta); colas y prueba previa con el entorno del acta; cerrojo del banco
    pasado a la cola; vivos_de_bancos antes de cada lote; la guarda no cuenta nada sin el sello de ahora.

RONDA 7 (26-nov-2026, tras REVISION_RONDA6 R1–R3 y menores; runtime_humo/RONDA7.md) — ronda7_bucle.py, después de las de
la ronda 6. El acta dice QUÉ SE CUENTA (muestra.conjunto):
  · corre_rt.sh y cola_rt.sh: entorno_acta.py trabajo antes de nada (el trabajo en el conjunto con esa lista y ese destino,
    y no guardado en otro banco); el sello del trabajo lleva trial_id, lote:línea y lista.
  · bucle_rt.py: «ya hecho» por trial_id GLOBAL (guardados.txt de todos los bancos), el lote de esta máquina, --es-prueba,
    --prueba-senal-doble, excluidos_sistema.txt con motivo, el acta en el evento «empieza» y motivos propios de PARA.

RONDA 8 (26/27-nov-2026, tras REVISION_RONDA7 V1–V3 y menores; runtime_humo/RONDA8.md) — ronda8_bucle.py, después de las
de la ronda 7:
  · bucle_rt.py: con un acta de D4 generado, prepara_acta genera listas, lotes y conjunto con «lector_d4.py listas» (el
    lector único, desde el tar sellado) y los lee de ahí; «--lotes D4»; la repetición de los ensayos con señal tiene que
    pasar la guarda de ritmo y de sincronía.
  · cola_rt.sh: la ruta de la lista la da el acta (entorno_acta.py trabajo → LISTA_RUTA).

RONDA 9 (27-nov-2026, tras REVISION_RONDA8 X1; runtime_humo/RONDA9.md) — ronda9_bucle.py, después de las de la ronda 8:
  · bucle_rt.py: el congelado se comprueba entero antes de nada; las listas de D4 se generan en main, DENTRO del cerrojo y
    tras una prueba de carga; un PARA posterior dice cómo apartarlas (lector_d4.py retira) sin borrar a mano. cola_rt.sh y
    corre_rt.sh no cambian.

O-6 (25-nov, 15:5x CET, revisión estática antes del primer humo; arreglos/PLANES_Y_D4.md §3) — tres cambios más, cada
uno contado como los demás:
  (a) bucle_rt.py: se cambian las TRES «cola_rc.sh», no sólo las dos entre comillas. La del contenedor de la A6000
      (inner = "… rva_%d/cola_rc.sh …") seguía lanzando la cola de la RECOGIDA, es decir B1 en lazo abierto con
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
# ARREGLOS FINALES (26-nov, REVISION_RUNTIME_V2 §5): el «eval» de politica_de_trabajo.py ya no va aquí, tras arrancar el
# banco, sino en CONGELADO, antes de «banco.sh arranca» (su «exit 3» salía con el simulador y Nav2 vivos).
NUEVA = ("( cd $B && RC_GUIONES=$B nice -n 10 $PY_RT $RT/planta_ros.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas "
         "--b1 $SHA --config $NOMBRE --politica $POLITICA --artefactos $ARTEFACTOS --runtime-config $RTCFG --rango $RANGO "
         "--mapa-nav $FN >> $C/$NOMBRE.txt 2>&1 )")
# ARREGLOS FINALES (26-nov): (1) la política y congelado.json se comprueban ANTES de arrancar el banco; si no casan (o el
# congelado no existe) no se arranca nada; (2) trampa de salida: en CUALQUIER salida con el banco arrancado y sin parar,
# banco.sh para; en un destino cerrado, relleno hasta el múltiplo de PAD aunque se salga antes (también por SHA DISTINTO,
# NO ES B1 o NO ES EL LASER V2, que antes salían sin rellenar). Los caminos normales marcan PARADO/RELLENO: nada se repite.
ARRANCA = 'bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE\n'
CONGELADO = ("# ARREGLOS FINALES (26-nov): política y congelado.json ANTES de arrancar el banco (si no casan, no se arranca nada)\n"
             'PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json) || '
             '{ echo "CONGELADO NO CASA: no se corre · ${PT:-sin salida (¿falta $RT/congelado.json?)}"; exit 3; }\n'
             'eval "$PT"   # POLITICA ARTEFACTOS RTCFG RANGO\n'
             "ARRANCADO=1\n")
MKDIR = "mkdir -p $C $LOGDIR $ROS_LOG_DIR\n"
RELLENO_PY = ('python3 -c "import math,time,sys; t0=float(sys.argv[1]); p=float(sys.argv[2]); e=time.time()-t0; k=math.ceil(e/p); '
              "print('relleno: ciclo %.1f s -> %d x %.0f s' % (e, k, p)); time.sleep(k*p-e)\" $T0 $PAD")
TRAMPA = ("# ARREGLOS FINALES (26-nov, REVISION_RUNTIME_V2 §5): trampa de salida. Con el banco arrancado y sin parar, lo para;\n"
          "# en un destino cerrado rellena hasta el múltiplo de PAD. SIGINT y SIGTERM salen por aquí también.\n"
          "ARRANCADO=0; PARADO=0; RELLENO=0\n"
          "fin_rt() {\n"
          "  local rc=$?; trap - EXIT INT TERM\n"
          '  if [ "$ARRANCADO" = 1 ] && [ "$PARADO" = 0 ]; then\n'
          '    { echo "=== salida con el banco arrancado (rc $rc): banco.sh para desde la trampa"; bash $B/banco.sh para; } >> $C/$NOMBRE.arranque.txt 2>&1\n'
          "  fi\n"
          '  if [ "$DEST" != abierto ] && [ "$RELLENO" = 0 ]; then\n'
          "    " + RELLENO_PY + " >> $C/$NOMBRE.arranque.txt 2>&1\n"
          "  fi\n"
          "  exit $rc\n"
          "}\n"
          "trap fin_rt EXIT; trap 'exit 130' INT; trap 'exit 143' TERM\n")
# los caminos normales de corre_rc.sh marcan lo que ya hicieron — (texto, texto nuevo, veces)
MARCAS_CORRE = (("  bash $B/banco.sh para >> $C/$NOMBRE.arranque.txt 2>&1\n",
                 "  bash $B/banco.sh para >> $C/$NOMBRE.arranque.txt 2>&1; PARADO=1\n", 1),
                ("time.sleep(math.ceil(e/p)*p-e)\" $T0 $PAD\n  exit 3\n",
                 "time.sleep(math.ceil(e/p)*p-e)\" $T0 $PAD; RELLENO=1\n  exit 3\n", 1),
                ("{ bash $B/banco.sh para; T3=$(date +%s.%N);", "{ bash $B/banco.sh para; PARADO=1; T3=$(date +%s.%N);", 1),
                ("  " + RELLENO_PY + " >> $C/$NOMBRE.arranque.txt 2>&1\nfi\n",
                 "  " + RELLENO_PY + " >> $C/$NOMBRE.arranque.txt 2>&1; RELLENO=1\nfi\n", 1))
# (c): el python de planta_ros. $A vale lo mismo en el anfitrión y dentro del contenedor de la A6000 (montado), así que
# el venv en $A/venv_c25 sirve en los dos sin pasar variables a docker; sin venv, el python3 del sistema (C2.5 no carga).
PY_LINEA = 'PY_RT=${PY_RT:-$A/venv_c25/bin/python}; [ -x "$PY_RT" ] || PY_RT=python3\n'
# v2: la línea de rutas de corre_rc.sh de la recogida v2
LA = "A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/rv_guiones\n"
# v2: lo que corre_rt.sh tiene que comprobar en cada arranque (heredado de corre_rc.sh v2; el generador se niega sin ello)
EXIGIDO_CORRE = ('[ "$SHA" = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8" ] || { echo "NO ES B1: no se corre"; exit 3; }',
                 "SIM2D_B1=c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2",
                 '[ "$S2" = "$SIM2D_B1" ] || { echo "NO ES EL LASER V2: no se corre"; exit 3; }')
# (b): destinos propios del lazo cerrado — (texto en corre_rc.sh, texto nuevo, veces)
DESTINOS_CORRE = (("  abierto) R=$B;;", "  abierto) R=$B/rt;;", 1), ("  sellado) R=$B/D4_reserva_sellada;;", "  sellado) R=$B/rt_D4_sellado;;", 1),
                  ("  prueba_ruta) R=$B/ruta_prueba;;", "  prueba_ruta) R=$B/rt_prueba;;", 1))
DESTINOS_COLA = (("sellado) R=$B/D4_reserva_sellada;; prueba_ruta) R=$B/ruta_prueba;; *) R=$B;;",
                  "sellado) R=$B/rt_D4_sellado;; prueba_ruta) R=$B/rt_prueba;; *) R=$B/rt;;", 1),)
SUB_BUCLE = (('SUB = {"abierto": "", "sellado": "D4_reserva_sellada", "prueba_ruta": "ruta_prueba"}',
              'SUB = {"abierto": "rt", "sellado": "rt_D4_sellado", "prueba_ruta": "rt_prueba"}', 1),
             # v2: salud_rt en lugar de salud_rc (salud_rt importa salud_rc y analiza_v3 de rv_guiones)
             ('salud_rc = None          # se importa en main(), después de fijar MUNDO_B1 al mundo del banco 1 de esta máquina',
              'salud_rt = None          # se importa en main(), después de fijar MUNDO_B1 al mundo del banco 1 de esta máquina\n'
              '# RUNTIME v2 (26-nov): salud_rt.salud = salud_rc.salud con «Setting pose» = 2 + recolocaciones, sin leer la traza\n'
              '# cuando t0_pared es nulo y con runtime.sistema como señal de sistema (runtime/salud_rt.py)', 1),
             ("        S = salud_rc.salud(C, L, nombre)", "        S = salud_rt.salud(C, L, nombre)", 1),
             ("    global salud_rc\n", "    global salud_rt\n", 1),
             ("    import salud_rc as _s\n    salud_rc = _s\n",
              '    sys.path.insert(1, os.path.join(raiz(a.maquina), "rv_guiones"))   # salud_rc y analiza_v3 de la recogida v2\n'
              "    import salud_rt as _s\n    salud_rt = _s\n", 1),
             # v2: el registro de la cola, en la carpeta del lazo cerrado del banco (no en corridas/ de la recogida)
             ("            T = banco(self.m, k)\n",
              '            T = banco(self.m, k)\n            os.makedirs(os.path.join(destino(T, "abierto"), "corridas"), exist_ok=True)\n', 1),
             ('out = open(os.path.join(T, "corridas", "cola_%s.log" % et), "w")',
              'out = open(os.path.join(destino(T, "abierto"), "corridas", "cola_%s.log" % et), "w")', 1),
             ("> %s/rva_%d/corridas/cola_%s.log 2>&1", "> %s/rva_%d/rt/corridas/cola_%s.log 2>&1", 1),
             # v2: el ritmo se exige sólo en los bancos con algún episodio que cruza (ver arriba)
             ("        ok_r = med is not None and med >= UMBRAL_HZ and all(v is not None and v >= UMBRAL_HZ for v in medb.values())\n",
              "        # RUNTIME v2 (26-nov): un episodio que no cruza no trae llegadas de cmd_vel_nav (ritmo None) sin que el banco\n"
              "        # vaya mal. El ritmo se exige en los bancos con algún episodio que cruza; un cruce sin ritmo sigue siendo un\n"
              "        # banco sin medida (= no pasa), como en la recogida. Un lote sin ningún cruce no tiene ritmo que medir.\n"
              '        con_cruce = {k for k, v in porb.items() if any(s.get("cruza") for s in v)}\n'
              "        medb_c = {k: v for k, v in medb.items() if k in con_cruce or v is not None}\n"
              "        ok_r = (med is None and not con_cruce) or (med is not None and med >= UMBRAL_HZ and\n"
              "                                                   all(v is not None and v >= UMBRAL_HZ for v in medb_c.values()))\n", 1),
             # ARREGLOS FINALES (26-nov, REVISION_RUNTIME_V2 §5): limpia también en la A6000
             ("        self.forz_lote = set(a.prueba_lote_repetido or []); self.forz_sen = set(a.prueba_senal or [])\n",
              "        self.forz_lote = set(a.prueba_lote_repetido or []); self.forz_sen = set(a.prueba_senal or [])\n"
              "        self.contenedores = set()   # A6000: nombres de los contenedores que lanza ESTE bucle (limpia)\n", 1),
             ('                p = subprocess.Popen(["docker", "run", "--rm", "--name", "rva_%s_%d" % (et, k),',
              '                self.contenedores.add("rva_%s_%d" % (et, k))\n'
              '                p = subprocess.Popen(["docker", "run", "--rm", "--name", "rva_%s_%d" % (et, k),', 1),
             ('        """ros2-daemon y restos de los bancos de esta máquina (por PID, filtrando por BANCO_ID); nunca pkill -f."""\n'
              '        if self.m != "gpuedge":\n            return\n',
              '        """ros2-daemon y restos de los bancos de esta máquina (por PID, filtrando por BANCO_ID); nunca pkill -f.\n'
              "        A6000 (ARREGLOS FINALES 26-nov, REVISION_RUNTIME_V2 §5): los bancos corren en contenedores «rva_<cola>_<k>»\n"
              "        con --rm; los que lanzó ESTE bucle y sigan vivos (el bucle se cortó a mitad) se paran por nombre con docker\n"
              "        stop, y con ellos todo lo que corre dentro (simulador, Nav2, ros2-daemon). Los de otros bucles no se tocan.\"\"\"\n"
              '        if self.m != "gpuedge":\n'
              '            ps = lambda: subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()\n'
              "            parar = sorted(c for c in ps() if c in self.contenedores)\n"
              "            for c in parar:\n"
              '                subprocess.run(["docker", "stop", "-t", "10", c], capture_output=True, text=True)\n'
              "            quedan = sorted(c for c in ps() if c in self.contenedores)\n"
              '            self.log(evento="limpieza", maquina=self.m, contenedores_parados=parar, contenedores_vivos=quedan)\n'
              "            return\n", 1),
             ("pasa=bool(ok_r and ok_s and ok_e and not forz), forzada=forz, sha_b1_mal=sha_mal,",
              "pasa=bool(ok_r and ok_s and ok_e and not forz), forzada=forz, sha_b1_mal=sha_mal,\n"
              "                 bancos_con_cruce=sorted(con_cruce), bancos_sin_ritmo=sorted(k for k, v in medb.items() if v is None),\n"
              "                 n_setting_pose_mal=sorted(t for t, s in S.items() if s.get(\"n_setting_pose\") is not None and\n"
              "                                           s.get(\"n_setting_pose\") != s.get(\"n_setting_pose_esperado\")),", 1))
# RONDA 3 (26-nov, REVISION_FINALES §2.1, §2.3, §3.1): killpg de las colas, SIGTERM, PARA por «CONGELADO NO CASA» y prueba
# previa. Se aplican DESPUÉS de las de arriba, sobre su resultado (ronda3_bucle.py, al lado de este fichero).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ronda3_bucle import RONDA3_BUCLE, EXIGIDO_R3   # noqa: E402
from ronda4_bucle import RONDA4_BUCLE, EXIGIDO_R4, RONDA4_CORRE, EXIGIDO_R4_CORRE   # noqa: E402
from ronda5_bucle import RONDA5_BUCLE, EXIGIDO_R5, RONDA5_CORRE, EXIGIDO_R5_CORRE   # noqa: E402
from ronda6_bucle import RONDA6_BUCLE, EXIGIDO_R6, RONDA6_CORRE, EXIGIDO_R6_CORRE, RONDA6_COLA, EXIGIDO_R6_COLA   # noqa: E402
from ronda7_bucle import RONDA7_BUCLE, EXIGIDO_R7, RONDA7_CORRE, EXIGIDO_R7_CORRE, RONDA7_COLA, EXIGIDO_R7_COLA   # noqa: E402
from ronda8_bucle import RONDA8_BUCLE, EXIGIDO_R8, RONDA8_COLA, EXIGIDO_R8_COLA   # noqa: E402
from ronda9_bucle import RONDA9_BUCLE, EXIGIDO_R9   # noqa: E402  (RONDA 9: X1, sólo bucle_rt.py)
SUB_BUCLE = SUB_BUCLE + RONDA3_BUCLE + RONDA4_BUCLE + RONDA5_BUCLE   # RONDA6_BUCLE, después de comprobar éstas (main)
DESTINOS_COLA = DESTINOS_COLA + RONDA6_COLA
CABECERA_BUCLE = ('"""Bucle de lotes y cola de repeticiones de la recogida principal con B1 (PLAN_RECOGIDA_FINAL.md §8) · 25-nov-2026.\n',
                  '"""LAZO CERRADO del runtime (generado por genera_corre_rt.py desde bucle_rc.py v2 sha %s): el mismo bucle\n'
                  'de la recogida lanzando cola_rt.sh, con destinos rt/, rt_D4_sellado/ y rt_prueba/, la guarda de salud de\n'
                  'salud_rt (runtime/) y el ritmo exigido sólo en los bancos con algún episodio que cruza.\n'
                  'Bucle de lotes y cola de repeticiones de la recogida principal con B1 (PLAN_RECOGIDA_FINAL.md §8) · 25-nov-2026.\n')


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
    for x in EXIGIDO_CORRE:
        if t.count(x) != 1:
            sys.exit("corre_rc.sh no es el de la v2: falta %r (comprobación de B1 o del simulador): no se genera nada" % x)
    u = t.replace(VIEJA, NUEVA).replace("# Recogida principal con B1 (25-nov-2026)",
                                        "# Lazo cerrado de la interfaz común (generado por genera_corre_rt.py desde corre_rc.sh v2 sha %s)\n# Recogida principal con B1 (25-nov-2026)"
                                        % hashlib.sha256(t.encode()).hexdigest()[:16], 1)
    if u.count(LA) != 1:
        sys.exit("corre_rc.sh no tiene la línea de rutas esperada (la de la v2, G=$A/rv_guiones)")
    u = u.replace(LA, LA + "RT=${RT:-$A/rt_runtime}\n" + PY_LINEA)
    u = sustituye(u, DESTINOS_CORRE, "corre_rc.sh")
    # ARREGLOS FINALES (26-nov): congelado antes de arrancar, trampa de salida y marcas de los caminos normales
    u = sustituye(u, ((ARRANCA, CONGELADO + ARRANCA, 1), (MKDIR, MKDIR + TRAMPA, 1)) + MARCAS_CORRE, "corre_rc.sh")
    u = sustituye(u, RONDA4_CORRE, "corre_rc.sh (ronda 4)")
    u = sustituye(u, RONDA5_CORRE, "corre_rc.sh (ronda 5)")
    for x in EXIGIDO_R4_CORRE + EXIGIDO_R5_CORRE:
        assert u.count(x) == 1, x
    u = sustituye(u, RONDA6_CORRE, "corre_rc.sh (ronda 6)")          # RONDA 6: después de comprobar las de la 4 y la 5
    for x in EXIGIDO_R6_CORRE:
        assert x in u, x
    u = sustituye(u, RONDA7_CORRE, "corre_rc.sh (ronda 7)")          # RONDA 7: después de comprobar las de la 6
    for x in EXIGIDO_R7_CORRE:
        assert x in u, x
    assert u.index("entorno_acta.py trabajo") < u.index("mkdir -p $C $LOGDIR") < u.index('echo "$SELLO" > $C/$NOMBRE.sello'), \
        "el trabajo del acta se comprueba antes de crear nada en el destino"
    # RONDA 6: el env -i, el cerrojo y el sello, antes de crear nada en el destino y antes de arrancar el banco
    assert u.index("exec env -i") < u.index("flock -n 9 ||") < u.index("mkdir -p $C $LOGDIR") < u.index("bash $B/banco.sh arranca")
    assert "PY_RT=python3" not in u, "sin caída a python3"
    assert u.index('[ "$SINC" = 1 ] || {') < u.index("bash $B/banco.sh arranca"), "SINC antes de arrancar"
    for x in EXIGIDO_CORRE:
        assert u.count(x) == 1, x
    assert u.index(EXIGIDO_CORRE[2]) < u.index("bash $B/banco.sh arranca"), "la comprobación del simulador va antes de arrancar"
    assert u.count("politica_de_trabajo.py") == 1 and u.index("politica_de_trabajo.py") < u.index("bash $B/banco.sh arranca"), \
        "la comprobación del congelado va antes de arrancar"
    assert u.index("trap fin_rt EXIT") < u.index("ARRANCADO=1\n") < u.index("bash $B/banco.sh arranca"), "trampa antes de arrancar"
    assert u.count("PARADO=1") == 2 and u.count("RELLENO=1") == 2, "marcas de los caminos normales"
    open(dst, "w").write(u)
    # cola_rt.sh y bucle_rt.py: las mismas, apuntando a corre_rt.sh / cola_rt.sh, con sus destinos propios
    d = os.path.dirname(os.path.abspath(src)); o = os.path.dirname(os.path.abspath(dst))
    for f, a, b, n, extra in (("cola_rc.sh", "bash $B/corre_rc.sh", "bash $B/corre_rt.sh", 2, DESTINOS_COLA),
                              ("bucle_rc.py", "cola_rc.sh", "cola_rt.sh", 3, SUB_BUCLE)):
        t2 = open(os.path.join(d, f)).read()
        if "rv_guiones" not in t2:
            sys.exit("%s no es el de la v2 (no nombra rv_guiones): no se genera nada" % f)
        if t2.count(a) != n:
            sys.exit("%s: %r aparece %d veces, se esperaban %d" % (f, a, t2.count(a), n))
        sha2 = hashlib.sha256(t2.encode()).hexdigest()[:16]
        t2 = sustituye(t2.replace(a, b), extra, f)
        if f == "bucle_rc.py":
            t2 = sustituye(t2, ((CABECERA_BUCLE[0], CABECERA_BUCLE[1] % sha2, 1),), f)
            for x in ('"rvg_%d" if m == "gpuedge" else "rva_%d"', 'BANCO_ID=rvg_', "salud_rt.salud(", "NO ES EL LASER V2",
                      "self.contenedores.add(", '"docker", "stop"') + EXIGIDO_R3 + EXIGIDO_R4 + EXIGIDO_R5:
                assert x in t2, x
            t2 = sustituye(t2, RONDA6_BUCLE, f + " (ronda 6)")
            for x in EXIGIDO_R6:
                assert x in t2, x
            t2 = sustituye(t2, RONDA7_BUCLE, f + " (ronda 7)")
            for x in EXIGIDO_R7:
                assert x in t2, x
            t2 = sustituye(t2, RONDA8_BUCLE, f + " (ronda 8)")          # RONDA 8: después de comprobar las de la 7
            for x in EXIGIDO_R8:
                assert x in t2, x
            t2 = sustituye(t2, RONDA9_BUCLE, f + " (ronda 9)")          # RONDA 9: después de comprobar las de la 8
            for x in EXIGIDO_R9:
                assert x in t2, x
            assert t2.index("def prueba_carga_sola(") < t2.index("def prueba_previa("), "la prueba de carga va antes de generar"
            assert t2.index("ce = b.toma_cerrojos()") < t2.index('gen.get("pendiente") and not gen.get("ya_estaban")') \
                < t2.index("pv = b.prueba_previa()"), "las listas de D4 se generan dentro del cerrojo y antes de la prueba previa"
            assert "salud_rc.salud(" not in t2
        else:
            for x in EXIGIDO_R6_COLA:
                assert x in t2, x
            t2 = sustituye(t2, RONDA7_COLA, f + " (ronda 7)")
            for x in EXIGIDO_R7_COLA:
                assert x in t2, x
            t2 = sustituye(t2, RONDA8_COLA, f + " (ronda 8)")
            for x in EXIGIDO_R8_COLA:
                assert x in t2, x
            assert "$G/listas/$LISTA" not in t2, "la cola ya no arma la ruta de la lista: la da el acta"
            t2 = sustituye(t2, (("# Recogida principal (25-nov-2026), versión FINAL",
                                 "# Lazo cerrado de la interfaz común (generado por genera_corre_rt.py desde cola_rc.sh v2 sha %s)\n"
                                 "# Recogida principal (25-nov-2026), versión FINAL" % sha2, 1),), f)
        open(os.path.join(o, f.replace("_rc", "_rt")), "w").write(t2)
        print("generado %s desde %s v2 sha %s (%d sustituciones de %r y %d más)" % (f.replace("_rc", "_rt"), f, sha2, n, a, len(extra)))
    import difflib
    dif = [l for l in difflib.unified_diff(t.splitlines(), u.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    print("generado %s · %d líneas quitadas (ensayo_rc.py y 3 destinos) y %d puestas (cabecera, RT, PY_RT, planta_ros.py y 3 destinos)"
          % (dst, sum(l[0] == "-" for l in dif), sum(l[0] == "+" for l in dif)))


if __name__ == "__main__":
    main()
