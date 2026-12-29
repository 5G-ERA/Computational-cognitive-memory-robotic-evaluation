#!/usr/bin/env python3
"""Sustituciones de la RONDA 3 (26-nov-2026) para bucle_rt.py; las aplica genera_corre_rt.py DESPUÉS de las suyas.
(texto que tiene que aparecer en bucle_rt.py, texto nuevo, veces). Ver REVISION_FINALES §2.1, §2.3, §3.1 y RONDA3.md."""

MOTIVO = '''MOTIVO_CONGELADO = ("CONGELADO NO CASA: politica_de_trabajo.py se negó en el arranque (congelado.json falta, no casa con el "
                    "disco o no trae la política del trabajo). Es un error de configuración, no un fallo del sistema: "
                    "no se repite ni va a excluidos_sistema.txt")
'''

METODOS = '''    def prueba_previa(self):
        """RONDA 3 (REVISION_FINALES §2.1 y §3.1): antes del primer lote, con el mismo RT y el mismo PY_RT que corre_rt.sh.
        1. politica_de_trabajo.py con un trabajo de cada clase de los lotes (prefijo RT_<política>): si alguna no casa,
           no se corre nada;
        2. prueba_carga.py con $PY_RT: cada política del congelado carga (rt/carga.py) y decide en un estado sintético.
        Así un C2.5 sin sklearn, un llm_comun que falta o un congelado que no casa salen en segundos y con su motivo, no
        tras horas de lotes «sin salida». En la A6000, dentro del contenedor, como las colas [C: sin probar allí]."""
        A = raiz(self.m); clases = {}
        for nom in self.a.lotes:
            for t in self.lee_lote(nom):
                clases.setdefault(t[0].split("__")[0], t[0])
        if self.m == "gpuedge":
            RT = os.environ.get("RT") or os.path.join(A, "rt_runtime")
            PY = os.environ.get("PY_RT") or os.path.join(A, "venv_c25", "bin", "python")
            PY = PY if os.access(PY, os.X_OK) else "python3"                     # como corre_rt.sh
            run = lambda c: subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
        else:
            IN = "/tmp/h/summit_sesiones/prep_20261124_ajuste"; RT = IN + "/rt_runtime"; PY = IN + "/venv_c25/bin/python"
            u, g = os.getuid(), os.getgid()
            run = lambda c: subprocess.run(["docker", "run", "--rm", "--user", "%d:%d" % (u, g), "-e", "HOME=/tmp/h",
                                            "-v", os.path.expanduser("~/summit_banco_a6") + ":/tmp/h/summit_sesiones", IMAGEN,
                                            "bash", "-c", 'P=%s; [ -x "$P" ] || P=python3; ' % PY +
                                            " ".join(c).replace(PY, '"$P"')],
                                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
        man = os.path.join(RT, "congelado.json"); malos = {}
        for pref, nombre in sorted(clases.items()):
            o = run(["python3", os.path.join(RT, "politica_de_trabajo.py"), nombre, man])
            if o.returncode != 0:
                malos[pref] = (o.stdout + o.stderr).strip()[-400:]
        o = run([PY, os.path.join(RT, "prueba_carga.py"), man])
        filas = []
        for l in o.stdout.splitlines():
            try:
                filas.append(json.loads(l))
            except ValueError:
                pass
        cargan = sorted(f["politica"] for f in filas if f.get("carga"))
        pedidas = sorted({c[3:].replace("C25", "C2.5") for c in clases})
        return dict(pasa=bool(o.returncode == 0 and not malos and set(pedidas) <= set(cargan)), rt=RT, py_rt=PY,
                    clases=sorted(clases), politicas_de_los_lotes=pedidas, cargan=cargan, congelado_no_casa=malos,
                    carga=filas, rc_carga=o.returncode, error_carga=None if o.returncode == 0 else (o.stderr or "")[-600:])

    def para_colas(self):
        """RONDA 3 (REVISION_FINALES §2.3): las colas cola_rt.sh que lanzó ESTE bucle y sigan vivas (el bucle se cortó a
        mitad) se paran por GRUPO DE PROCESOS. Cada una se lanzó con start_new_session=True: su grupo es su PID y sólo
        tiene cola_rt.sh, corre_rt.sh, planta_ros.py y lo que ellos arrancaron. SIGTERM primero: cola_rt.sh muere sin
        lanzar el trabajo siguiente, planta_ros.py muere, y la trampa de corre_rt.sh para el banco (y rellena en un
        destino cerrado). Se espera hasta ESPERA_COLA s a que el grupo quede vacío; si no, SIGKILL al grupo. Nunca se
        toca un grupo que no lanzó este bucle."""
        signal.signal(signal.SIGTERM, signal.SIG_IGN); signal.signal(signal.SIGINT, signal.SIG_IGN)   # que nada corte la limpieza
        vivos = [p for p in self.procs if p.poll() is None]

        def grupo_vivo(p):
            p.poll()                                                  # recoge al jefe del grupo si ya acabó
            try:
                os.killpg(p.pid, 0)
                return True
            except OSError:
                return False
        term = []
        for p in vivos:
            try:
                if os.getpgid(p.pid) == p.pid:
                    os.killpg(p.pid, signal.SIGTERM); term.append(p.pid)
            except OSError:
                pass
        t0 = time.time()
        while time.time() - t0 < ESPERA_COLA and any(grupo_vivo(p) for p in vivos if p.pid in term):
            time.sleep(0.5)
        kill = []
        for p in vivos:
            if p.pid in term and grupo_vivo(p):
                try:
                    os.killpg(p.pid, signal.SIGKILL); kill.append(p.pid)
                except OSError:
                    pass
        for p in vivos:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        return dict(grupos_SIGTERM=term, grupos_SIGKILL=kill, espera_s=round(time.time() - t0, 1),
                    grupos_vivos=[p.pid for p in vivos if grupo_vivo(p)])

    def limpia(self):
'''

PARA_LASER = '''            if r["laser_v2_mal"]:
                self.log(evento="PARA", motivo="láser no es el v2 (sim2d o ajuste con sesgo)", ids=r["laser_v2_mal"]); sys.exit(5)
'''
PARA_LASER2 = PARA_LASER.replace('r["laser_v2_mal"]', 'r2["laser_v2_mal"]')

EMPIEZA = '''    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha)
'''
ANTES_DE_EMPEZAR = '''    # RONDA 3 (REVISION_FINALES §2.3): kill a secas (SIGTERM) sale por el finally, como Ctrl-C, y limpia corre
    def _corta(sig, _frm):
        signal.signal(signal.SIGTERM, signal.SIG_IGN); signal.signal(signal.SIGINT, signal.SIG_IGN)
        b.log(evento="cortado", senal=sig)
        raise SystemExit(128 + sig)
    signal.signal(signal.SIGTERM, _corta)
    # RONDA 3 (REVISION_FINALES §2.1, §3.1): prueba previa de carga antes del primer lote
    pv = b.prueba_previa(); b.log(evento="prueba_previa", **pv)
    if not pv["pasa"]:
        b.log(evento="PARA", motivo="prueba previa: el congelado no casa o alguna política no carga (ver prueba_previa)")
        sys.exit(6)
'''

RONDA3_BUCLE = (
    ("import argparse, glob, hashlib, json, os, shutil, statistics, subprocess, sys, time\n",
     "import argparse, glob, hashlib, json, os, shutil, signal, statistics, subprocess, sys, time\n", 1),
    ("UMBRAL_HZ, MAX_SINC, MAX_SENAL = 19.5, 0.02, 0.02\n",
     "UMBRAL_HZ, MAX_SINC, MAX_SENAL = 19.5, 0.02, 0.02\n"
     "ESPERA_COLA = 150.0   # RONDA 3: s de espera tras el SIGTERM a una cola (relleno de 120 s de un cerrado + banco.sh para)\n", 1),
    ('IMAGEN = "summit-banco:humble-20261014"\n', 'IMAGEN = "summit-banco:humble-20261014"\n' + MOTIVO, 1),
    ("        self.contenedores = set()   # A6000: nombres de los contenedores que lanza ESTE bucle (limpia)\n",
     "        self.contenedores = set()   # A6000: nombres de los contenedores que lanza ESTE bucle (limpia)\n"
     "        self.procs = []             # RONDA 3, gpuedge: los Popen de cola_rt.sh de ESTE bucle (cada uno, su grupo)\n", 1),
    ("                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)\n",
     "                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)\n"
     "                self.procs.append(p)\n", 1),
    ('                return dict(trial_id=nombre, senal_sistema="LASER_V2", hz_ctl=None, sinc_ok=None, laser_v2_ok=False)\n',
     '                return dict(trial_id=nombre, senal_sistema="LASER_V2", hz_ctl=None, sinc_ok=None, laser_v2_ok=False)\n'
     "            # RONDA 3 (REVISION_FINALES §3.1): el congelado no casa → error de configuración (PARA), no «sin salida»\n"
     '            if "CONGELADO NO CASA" in txt:\n'
     '                return dict(trial_id=nombre, senal_sistema="CONGELADO", hz_ctl=None, sinc_ok=None)\n', 1),
    ("                 laser_v2_ok=laser_ok, laser_v2_mal=laser_mal)\n",
     "                 laser_v2_ok=laser_ok, laser_v2_mal=laser_mal,\n"
     '                 congelado_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "CONGELADO"))\n', 1),
    (PARA_LASER, PARA_LASER + '''            if r["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r["congelado_mal"]); sys.exit(6)
''', 1),
    (PARA_LASER2, PARA_LASER2 + '''            if r2["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r2["congelado_mal"]); sys.exit(6)
''', 1),
    ("    def limpia(self):\n", METODOS, 1),
    ('        out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "ros2|sim2d|nav2|scan_latido"], capture_output=True, text=True).stdout.split()\n',
     "        colas = self.para_colas()                                     # RONDA 3: primero las colas de este bucle\n"
     '        out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "ros2|sim2d|nav2|scan_latido"], capture_output=True, text=True).stdout.split()\n', 1),
    ('        self.log(evento="limpieza", kill_INT=muertos)\n', '        self.log(evento="limpieza", colas=colas, kill_INT=muertos)\n', 1),
    (EMPIEZA, ANTES_DE_EMPEZAR + EMPIEZA, 1),
    ("    try:\n        for nom in a.lotes:\n",
     "    try:\n        signal.signal(signal.SIGINT, _corta)                          # RONDA 3: Ctrl-C también deja rastro\n"
     "        for nom in a.lotes:\n", 1),
)

EXIGIDO_R3 = ("os.killpg(p.pid, signal.SIGTERM)", "self.procs.append(p)", '"CONGELADO NO CASA" in txt',
              'MOTIVO_CONGELADO, ids=r["congelado_mal"]', 'MOTIVO_CONGELADO, ids=r2["congelado_mal"]', "b.prueba_previa()",
              "signal.signal(signal.SIGTERM, _corta)", "colas = self.para_colas()")
