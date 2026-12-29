#!/usr/bin/env python3
r"""Sustituciones de la RONDA 6 (26-nov-2026) para bucle_rt.py, corre_rt.sh y cola_rt.sh; las aplica genera_corre_rt.py
DESPUÉS de las de las rondas 3, 4 y 5. (texto que tiene que aparecer, texto nuevo, veces). Ver REVISION_RONDA5.md §1 y §4
y runtime_humo/RONDA6_ACTA.md. La defensa de raíz: el ACTA DE EVALUACIÓN (rt/acta.py) en lista blanca.

corre_rt.sh:
  · (3) el entorno sale del ACTA: se vuelve a lanzar con «env -i» y sólo las variables del acta (entorno_acta.py exporta)
    más las de la sesión (ACTA, ACTA_SHA, CONGELADO_SHA, CERROJO_FD); tras el env -i, entorno_acta.py comprueba que el
    entorno sea EXACTAMENTE ése. Si quien lanza trae una variable del experimento con otro valor (HOLGURA_ZONA=todo,
    SINC=0, PY_RT a otro python…), no se tapa: no se corre. PY_RT obligatorio, sin caída a python3.
  · (4) cerrojo en la ENTRADA del banco: flock no bloqueante sobre $B/bucle.lock, el mismo fichero que toma bucle_rt.py.
    El bucle se lo pasa abierto a la cola (CERROJO_FD) y la cola a corre_rt.sh: es la misma descripción y el flock pasa.
    Lanzado a mano mientras un bucle o una cola tienen el banco → «BANCO OCUPADO», exit 3, y no se escribe nada.
  · (2) el congelado de $RT tiene que tener el sha del lote (CONGELADO_SHA); politica_de_trabajo.py recibe el acta, la
    lista y el destino; cada trabajo deja <trabajo>.sello = «congelado acta»; un .jsonl que ya existe con otro sello no se
    continúa; planta_ros.py recibe --acta, --acta-sha y --congelado-sha y sella cada episodio.
cola_rt.sh:
  · (4) el mismo cerrojo al empezar; sin ACTA, ACTA_SHA y CONGELADO_SHA no corre nada (exit 3).
  · (2) «ya hecho» sólo si el .jsonl existe Y su <trabajo>.sello es el de ahora; si no, <trabajo>.sello_mal.txt y no se
    corre (la guarda del bucle lo lee y PARA). Sale con 0 al acabar la lista y con 3 si no pudo empezar.
bucle_rt.py:
  · --acta y --acta-sha OBLIGATORIOS (prepara_acta): el acta con el sha tecleado; con un acta de evaluación no valen
    --prueba-senal ni --prueba-lote-repetido (exit 2); el entorno del bucle no puede traer una variable del experimento con
    otro valor (PARA 6); RT, guiones, bancos, lotes y listas tienen que ser los del acta (PARA 6); el congelado de RT se
    tiene que haber escrito con esa acta; HOLGURA_ZONA y MUNDO_B1 salen del acta.
  · las colas y la prueba previa corren con el entorno del acta (rt/acta.entorno_para_hijos) y PY_RT del acta, sin caída;
    cada cola recibe abierto el cerrojo de su banco (pass_fds, CERROJO_FD); una cola que sale con 3 → PARA 7.
  · vivos_de_bancos también ANTES DE CADA LOTE (sin contar ros2-daemon, que queda vivo entre ensayos): PARA 7 sin matar
    nada ajeno.
  · la guarda: un trabajo con <trabajo>.sello_mal.txt, o cuyo <trabajo>.sello no sea «congelado acta» de ahora, es
    CONGELADO → PARA 6 (no se cuenta ni se mezcla nada de otro congelado). mueve() aparta también los sellos.
"""

# ------------------------------------------------------------------------------------------------ corre_rt.sh
CORRE_ENTRADA = ('PY_RT=${PY_RT:-$A/venv_c25/bin/python}; [ -x "$PY_RT" ] || PY_RT=python3\n',
                 r'''# RONDA 6 (REVISION_RONDA5 §4, G3 y G5): (1) el entorno sale del ACTA: la primera vez, entorno_acta.py lee el acta (con
# el sha tecleado en ACTA_SHA) y esto se vuelve a lanzar con env -i y SÓLO sus variables y las de la sesión; si quien lanza
# trae una variable del experimento con otro valor, o el acta no casa, no se corre nada. (2) Cerrojo en la ENTRADA del
# banco: $B/bucle.lock, el que toma bucle_rt.py; el bucle lo pasa abierto (CERROJO_FD) a la cola y ésta a corre_rt.sh; a
# mano, con un bucle o una cola en el banco → «BANCO OCUPADO» y nada escrito. (3) PY_RT del acta, sin caída a python3.
if [ "${RT_LIMPIO:-}" != 1 ]; then
  [ -n "${ACTA:-}" ] && [ -n "${ACTA_SHA:-}" ] || { echo "ACTA NO CASA: faltan ACTA y ACTA_SHA (el acta de evaluación y su sha): no se corre"; exit 3; }
  EA=$(python3 -I -B $RT/entorno_acta.py exporta "$ACTA" "$ACTA_SHA") || { echo "ACTA NO CASA: $EA: no se corre"; exit 3; }
  eval "exec env -i $EA RT_LIMPIO=1 /bin/bash \"\$0\" \"\$@\""
fi
EM=$(python3 -I -B $RT/entorno_acta.py comprueba "$ACTA" "$ACTA_SHA") || { echo "ACTA NO CASA: $EM: no se corre"; exit 3; }
CL=$B/bucle.lock
if [ -n "${CERROJO_FD:-}" ] && [ "$(readlink -f /proc/$$/fd/$CERROJO_FD 2>/dev/null)" = "$(readlink -f $CL)" ]; then
  flock -n "$CERROJO_FD" || { echo "BANCO OCUPADO: no se puede tomar $CL: no se corre"; exit 3; }
else
  exec 9>>"$CL"; flock -n 9 || { echo "BANCO OCUPADO: $CL lo tiene otro (un bucle o una cola sobre $COPIA): no se corre ni se escribe nada"; exit 3; }
fi
PY_RT=${PY_RT:-}; [ -n "$PY_RT" ] && [ -x "$PY_RT" ] || { echo "ACTA NO CASA: PY_RT=${PY_RT:-(sin poner)} no es un python ejecutable (sin caída a python3): no se corre"; exit 3; }
''', 1)

CORRE_SELLO_ANTES = ('C=$R/corridas; export LOGDIR=$R/log; export ROS_LOG_DIR=$R/ros_log/$NOMBRE; PAD=${PAD_CERRADO:-120}\n',
                     'C=$R/corridas; export LOGDIR=$R/log; export ROS_LOG_DIR=$R/ros_log/$NOMBRE; PAD=${PAD_CERRADO:-120}\n'
                     '# RONDA 6 (G2): un .jsonl que ya existe sólo se continúa si su sello es el de este congelado y esta acta\n'
                     'if [ -s $C/$NOMBRE.jsonl ] && [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" != "${CONGELADO_SHA:-} $ACTA_SHA" ]; then\n'
                     '  echo "CONGELADO NO CASA: $C/$NOMBRE.jsonl ya existe con otro sello (u otro congelado): no se corre ni se mezcla"; exit 3\n'
                     'fi\n', 1)

CORRE_CONGELADO = ('PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json $B $G) || ',
                   '# RONDA 6 (G2): el congelado de $RT tiene que ser el del lote; la comprobación de la política, con el acta, la lista y el destino\n'
                   'CS=$(sha256sum $RT/congelado.json 2>/dev/null | cut -c1-64)\n'
                   '[ -n "${CONGELADO_SHA:-}" ] && [ "$CS" = "$CONGELADO_SHA" ] || { echo "CONGELADO NO CASA: el congelado de $RT es ${CS:-(no existe)} y el del lote ${CONGELADO_SHA:-(sin dar)}: no se corre"; exit 3; }\n'
                   'PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json $B $G "$ACTA" "$ACTA_SHA" $LISTA $DEST) || ', 1)

CORRE_SELLA = ('eval "$PT"   # POLITICA ARTEFACTOS RTCFG RANGO\n',
               'eval "$PT"   # POLITICA ARTEFACTOS RTCFG RANGO\n'
               '[ -s $C/$NOMBRE.jsonl ] || echo "$CONGELADO_SHA $ACTA_SHA" > $C/$NOMBRE.sello   # RONDA 6 (G2): el sello del trabajo\n', 1)

CORRE_PLANTA = ('--mapa-nav $FN >> $C/$NOMBRE.txt 2>&1 )',
                '--mapa-nav $FN --acta "$ACTA" --acta-sha $ACTA_SHA --congelado-sha $CONGELADO_SHA >> $C/$NOMBRE.txt 2>&1 )', 1)

RONDA6_CORRE = (CORRE_ENTRADA, CORRE_SELLO_ANTES, CORRE_CONGELADO, CORRE_SELLA, CORRE_PLANTA)
EXIGIDO_R6_CORRE = ('eval "exec env -i $EA RT_LIMPIO=1 /bin/bash', 'entorno_acta.py comprueba', 'flock -n 9 ||', 'BANCO OCUPADO',
                    '"$ACTA" "$ACTA_SHA" $LISTA $DEST', '> $C/$NOMBRE.sello', '--congelado-sha $CONGELADO_SHA')

# ------------------------------------------------------------------------------------------------ cola_rt.sh
COLA_ENTRADA = ('A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/rv_guiones\n',
                r'''A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/rv_guiones
# RONDA 6 (REVISION_RONDA5 §1.5 G5 y §1.2 G2): cerrojo en la entrada del banco ($B/bucle.lock, el del bucle: heredado si la
# lanza bucle_rt.py; nuevo si la lanza alguien a mano → «BANCO OCUPADO» mientras haya un bucle o una cola en el banco) y
# sello: un .jsonl que existe sólo es «ya hecho» si <trabajo>.sello dice el congelado y el acta de ahora; si no, se apunta
# <trabajo>.sello_mal.txt (la guarda del bucle lo lee y PARA) y no se corre.
CL=$B/bucle.lock
if [ -n "${CERROJO_FD:-}" ] && [ "$(readlink -f /proc/$$/fd/$CERROJO_FD 2>/dev/null)" = "$(readlink -f $CL)" ]; then
  flock -n "$CERROJO_FD" || { echo "BANCO OCUPADO: no se puede tomar $CL: no se corre nada"; exit 3; }
else
  exec 9>>"$CL"; flock -n 9 || { echo "BANCO OCUPADO: $CL lo tiene otro (un bucle o una cola sobre __COPIA__): no se corre nada"; exit 3; }
  export CERROJO_FD=9
fi
[ -n "${ACTA:-}" ] && [ -n "${ACTA_SHA:-}" ] && [ -n "${CONGELADO_SHA:-}" ] || { echo "ACTA NO CASA: la cola necesita ACTA, ACTA_SHA y CONGELADO_SHA: no se corre nada"; exit 3; }
SELLO="$CONGELADO_SHA $ACTA_SHA"
''', 1)
COLA_ABIERTO = ('    [ -s $C/$NOMBRE.jsonl ] && { echo "$(date \'+%T\') ya hecho $NOMBRE"; continue; }\n',
                '    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date \'+%T\') ya hecho $NOMBRE"; '
                'else echo "$(date \'+%T\') SELLO DISTINTO $NOMBRE: es de otro congelado u otra acta: no se corre" | tee $C/$NOMBRE.sello_mal.txt; fi; continue; }\n', 1)
COLA_CERRADO = ('    [ -s $C/$NOMBRE.jsonl ] && { echo "$(date \'+%T\') ya hecho $NOMBRE" >> $R/cola.log; continue; }\n',
                '    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date \'+%T\') ya hecho $NOMBRE" >> $R/cola.log; '
                'else echo "$(date \'+%T\') SELLO DISTINTO $NOMBRE: no se corre" > $C/$NOMBRE.sello_mal.txt; fi; continue; }\n', 1)
COLA_FIN = ('done < $1\n', 'done < $1\nexit 0\n', 1)
RONDA6_COLA = (COLA_ENTRADA, COLA_ABIERTO, COLA_CERRADO, COLA_FIN)
EXIGIDO_R6_COLA = ("CL=$B/bucle.lock", 'flock -n 9 ||', 'SELLO="$CONGELADO_SHA $ACTA_SHA"', "sello_mal.txt", "exit 0\n")

# ------------------------------------------------------------------------------------------------ bucle_rt.py
IMPORTA = ('sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nsalud_rt = None',
           'sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n'
           'from rt import acta as AC   # noqa: E402  (RONDA 6: el acta de evaluación, lista blanca)\nsalud_rt = None', 1)

ARGS = ('    ap.add_argument("--prueba-lote-repetido", nargs="*"); ap.add_argument("--prueba-senal", nargs="*")\n    a = ap.parse_args()\n',
        '    ap.add_argument("--prueba-lote-repetido", nargs="*"); ap.add_argument("--prueba-senal", nargs="*")\n'
        '    ap.add_argument("--acta", required=True); ap.add_argument("--acta-sha", required=True)   # RONDA 6\n'
        '    a = ap.parse_args()\n', 1)

MUNDO = ('    os.environ.setdefault("MUNDO_B1", os.path.join(banco(a.maquina, 1), "mapa_fino", "mapa_25mm_vano.yaml"))\n',
         '    # RONDA 6 (REVISION_RONDA5 §4): el ACTA manda (prepara_acta): HOLGURA_ZONA y MUNDO_B1 salen de ella, antes de importar\n'
         '    # la guarda; el entorno de este bucle no puede traer una variable del experimento con otro valor (G3: PARA, no se tapa).\n'
         '    acta_ = prepara_acta(a)\n', 1)

BUCLE_ACTA = ('    b = Bucle(a)\n    sha = hashlib.sha256(', '    b = Bucle(a); b.acta = acta_                                     # RONDA 6\n'
                                                           '    sha = hashlib.sha256(', 1)

PREPARA = ('def main():\n', r'''def prepara_acta(a):
    """RONDA 6 (REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md): lee el acta con el sha TECLEADO y comprueba, antes de tocar
    nada (fuera del try/finally: un PARA aquí no limpia ni barre):
      · con un acta de evaluación, --prueba-senal y --prueba-lote-repetido no valen (exit 2);
      · el entorno del bucle no trae ninguna variable del experimento con otro valor que el acta (PARA 6);
      · este bucle corre desde el RT del acta, y los guiones, los bancos, cada lote y cada lista son los del acta (PARA 6);
      · el congelado de RT existe y se escribió con esta acta (PARA 6).
    Fija HOLGURA_ZONA y MUNDO_B1 del acta y devuelve {A, cong_sha, env}: env = el entorno de las colas y de la prueba previa
    (rt/acta.entorno_para_hijos: los valores del acta y ACTA, ACTA_SHA, CONGELADO_SHA)."""
    def para(motivo, rc, **kw):
        kw = dict(hora=time.strftime("%F %T %Z"), evento="PARA", motivo=motivo, **kw)
        with open(os.path.join(raiz(a.maquina), "bucle_%s_%s.log" % (a.maquina, a.etiqueta)), "a") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")
        print(json.dumps(kw, ensure_ascii=False), flush=True); sys.exit(rc)
    try:
        A = AC.lee(a.acta, a.acta_sha)
    except AC.Rechazo as e:
        para("acta: %s" % e, 6)
    if A["tipo"] == "evaluacion" and (a.prueba_lote_repetido or a.prueba_senal):
        para("con un acta de evaluación no valen --prueba-senal ni --prueba-lote-repetido", 2)
    V = AC.valores(A)
    fuera = ["%s=%r y el acta dice %r" % (k, os.environ[k], V.get(k)) for k in AC.DE_EXPERIMENTO if k in os.environ and os.environ[k] != V.get(k)]
    fuera += ["%s=%r puesto y el acta lo quiere sin poner" % (k, os.environ[k]) for k in AC.SIN_PONER_EXPERIMENTO if k in os.environ]
    if fuera:
        para("el entorno del bucle no es el del acta: %s" % "; ".join(fuera), 6)
    aqui = os.path.dirname(os.path.abspath(__file__))
    if a.maquina == "gpuedge" and os.path.realpath(aqui) != os.path.realpath(V.get("RT") or ""):
        para("bucle_rt.py corre desde %s y el acta dice RT=%s" % (aqui, V.get("RT")), 6)
    G = os.path.join(raiz(a.maquina), "rv_guiones")
    if a.maquina == "gpuedge" and os.path.realpath(G) != os.path.realpath(AC.ab(A, A["guiones"])):
        para("los guiones %s no son los del acta %s" % (G, A["guiones"]), 6)
    bs = {os.path.realpath(AC.ab(A, x)) for x in A.get("bancos") or []}
    fuera_b = [banco(a.maquina, k) for k in range(1, a.bancos + 1) if os.path.realpath(banco(a.maquina, k)) not in bs]
    if a.maquina == "gpuedge" and fuera_b:
        para("bancos que no están en el acta: %s" % fuera_b, 6)
    for nom in a.lotes:
        try:
            AC.lote_en_acta(A, G, nom)
        except AC.Rechazo as e:
            para("lote %s: %s" % (nom, e), 6)
    cong = os.path.join(V.get("RT") or "", "congelado.json")
    if not os.path.isfile(cong):
        para("no existe el congelado %s" % cong, 6)
    try:
        M = json.load(open(cong))
    except ValueError as e:
        para("el congelado %s no se lee (%s)" % (cong, e), 6)
    if (M.get("acta") or {}).get("sha256") != A["_sha"]:
        para("el congelado %s se escribió con el acta %s, no con la tecleada %s" % (cong, str((M.get("acta") or {}).get("sha256"))[:16], A["_sha"][:16]), 6)
    cs = hashlib.sha256(open(cong, "rb").read()).hexdigest()
    for k in ("HOLGURA_ZONA", "MUNDO_B1"):
        if V.get(k) is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = V[k]
    return dict(A=A, cong_sha=cs, env=AC.entorno_para_hijos(A, ACTA=A["_ruta"], ACTA_SHA=A["_sha"], CONGELADO_SHA=cs))


def main():
''', 1)

PREVIA = ('''            RT = os.environ.get("RT") or os.path.join(A, "rt_runtime")
            PY = os.environ.get("PY_RT") or os.path.join(A, "venv_c25", "bin", "python")
            PY = PY if os.access(PY, os.X_OK) else "python3"                     # como corre_rt.sh
            run = lambda c: subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
''', '''            V = AC.valores(self.acta["A"])                               # RONDA 6: RT y PY_RT del ACTA, sin caída a python3
            RT, PY = V.get("RT"), V.get("PY_RT")
            if not (PY and os.access(PY, os.X_OK)):
                return dict(pasa=False, rt=RT, py_rt=PY, clases=[], politicas_de_los_lotes=[], cargan=[], carga=[], rc_carga=None,
                            congelado_no_casa={"PY_RT": "PY_RT del acta %r no es un python ejecutable" % PY}, error_carga=None)
            run = lambda c: subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900,
                                           env=self.acta["env"])         # RONDA 6: el entorno del acta, como las colas
''', 1)
PREVIA_PT = ('''                o = run_t(["python3", os.path.join(RT, "politica_de_trabajo.py"), nombre, man, Bk, GG])
''', '''                o = run_t(["python3", os.path.join(RT, "politica_de_trabajo.py"), nombre, man, Bk, GG,
                           self.acta["A"]["_ruta"], self.acta["A"]["_sha"]])          # RONDA 6: con el acta
''', 1)
PREVIA_PC = ('''        o = run_t([PY, os.path.join(RT, "prueba_carga.py"), man])
''', '''        o = run_t([PY, os.path.join(RT, "prueba_carga.py"), man, "--acta", self.acta["A"]["_ruta"], "--acta-sha", self.acta["A"]["_sha"]])
''', 1)

POPEN = ('''                p = subprocess.Popen(["nice", "-n", "10", "bash", os.path.join(T, "cola_rt.sh"), J], cwd=T, stdout=out,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
''', '''                fd = self._cerrojos[k].fileno()                       # RONDA 6 (G5): el cerrojo del banco, abierto, a la cola
                p = subprocess.Popen(["nice", "-n", "10", "bash", os.path.join(T, "cola_rt.sh"), J], cwd=T, stdout=out,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                                     env=dict(self.acta["env"], CERROJO_FD=str(fd)), pass_fds=(fd,))   # RONDA 6: entorno del acta
''', 1)
ESPERA = ('''        for p in procs:
            p.wait()
        return asig
''', '''        for p in procs:
            p.wait()
        malas = [p.args[-1] for p in procs if p.returncode == 3]     # RONDA 6: una cola que no arrancó (BANCO OCUPADO / ACTA)
        if malas:
            self.log(evento="PARA", motivo="una cola no arrancó (BANCO OCUPADO o ACTA NO CASA: ver su cola_*.log)", colas=malas)
            self.no_matar = True; sys.exit(7)
        return asig
''', 1)
ANTES_LOTE = ('''        trabajos = self.lee_lote(nom); intento = 1
''', '''        vv = [v for v in self.vivos_de_bancos(range(1, n + 1)) if "ros2_daemon" not in v.get("cmd", "") and "ros2-daemon" not in v.get("cmd", "")]
        if vv:                                                        # RONDA 6 (G5): también antes de CADA lote
            self.log(evento="PARA", motivo="procesos vivos de los bancos antes del lote (otro proceso sobre el banco): no se mata nada",
                     lote=nom, vivos=vv)
            self.no_matar = True; sys.exit(7)
        trabajos = self.lee_lote(nom); intento = 1
''', 1)
SALUD_SELLO = ('''        f = os.path.join(C, nombre + ".jsonl")
        if not os.path.exists(f) or os.path.getsize(f) == 0:
            return dict(trial_id=nombre, senal_sistema="sin salida", hz_ctl=None, sinc_ok=None)
''', '''        if os.path.exists(os.path.join(C, nombre + ".sello_mal.txt")):   # RONDA 6 (G2): la cola vio un .jsonl de otro congelado
            return dict(trial_id=nombre, senal_sistema="CONGELADO", hz_ctl=None, sinc_ok=None, sello="sello_mal")
        f = os.path.join(C, nombre + ".jsonl")
        if not os.path.exists(f) or os.path.getsize(f) == 0:
            return dict(trial_id=nombre, senal_sistema="sin salida", hz_ctl=None, sinc_ok=None)
        ac = getattr(self, "acta", None)                              # RONDA 6 (G2): sólo cuenta lo de ESTE congelado y ESTA acta
        if ac is not None:
            fs = os.path.join(C, nombre + ".sello")
            if not os.path.exists(fs) or open(fs).read().strip() != "%s %s" % (ac["cong_sha"], ac["A"]["_sha"]):
                return dict(trial_id=nombre, senal_sistema="CONGELADO", hz_ctl=None, sinc_ok=None, sello="distinto o sin sello")
''', 1)
MUEVE = ('''(nombre + ".jsonl", nombre + ".txt", nombre + ".arranque.txt", nombre + ".trazas")''',
         '''(nombre + ".jsonl", nombre + ".txt", nombre + ".arranque.txt", nombre + ".trazas",
                                        nombre + ".sello", nombre + ".sello_mal.txt")''', 1)
NO_MATAR = ('''        out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "ros2|sim2d|nav2|scan_latido"], capture_output=True, text=True).stdout.split()
''', '''        # RONDA 6: un PARA por procesos AJENOS (antes de un lote, o una cola que no arrancó) no los mata
        out = [] if getattr(self, "no_matar", False) else \\
            subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "ros2|sim2d|nav2|scan_latido"], capture_output=True, text=True).stdout.split()
''', 1)
CABECERA = ('''  pruebas del humo: --prueba-lote-repetido LOTE (la guarda de ese lote falla a la fuerza la 1.ª vez)
                    --prueba-senal TRIAL_ID      (ese ensayo da señal a la fuerza la 1.ª vez)
"""''', '''  pruebas del humo: --prueba-lote-repetido LOTE (la guarda de ese lote falla a la fuerza la 1.ª vez)
                    --prueba-senal TRIAL_ID      (ese ensayo da señal a la fuerza la 1.ª vez)
                    (RONDA 6: con un acta de EVALUACIÓN ninguna de las dos vale)

RONDA 6 (26-nov-2026, REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md): --acta ACTA --acta-sha SHA obligatorios. El acta
manda: RT, PY_RT, HOLGURA_ZONA, MUNDO_B1, guiones, bancos, lotes y listas; las colas y la prueba previa corren con su
entorno; cada cola recibe abierto el cerrojo de su banco; cada trabajo tiene que llevar el sello «congelado acta» de ahora.
  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes L1 … --acta ACTA --acta-sha SHA
"""''', 1)

RONDA6_BUCLE = (IMPORTA, ARGS, MUNDO, BUCLE_ACTA, PREPARA, PREVIA, PREVIA_PT, PREVIA_PC, POPEN, ESPERA, ANTES_LOTE,
                SALUD_SELLO, MUEVE, NO_MATAR, CABECERA)
EXIGIDO_R6 = ("def prepara_acta(", "acta_ = prepara_acta(a)", "pass_fds=(fd,)", 'CERROJO_FD=str(fd)', "self.no_matar = True",
              '"--acta", self.acta["A"]["_ruta"]', 'sello="distinto o sin sello"', 'nombre + ".sello"', 'ap.add_argument("--acta", required=True)')
