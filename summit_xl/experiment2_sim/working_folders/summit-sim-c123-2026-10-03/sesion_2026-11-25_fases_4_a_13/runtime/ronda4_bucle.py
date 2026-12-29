#!/usr/bin/env python3
"""Sustituciones de la RONDA 4 (26-nov-2026) para bucle_rt.py y corre_rt.sh; las aplica genera_corre_rt.py DESPUÉS de las de
la ronda 3. (texto que tiene que aparecer, texto nuevo, veces). Ver REVISION_RONDA3.md §2.1, §2.4, §3.1, §3.7 y RONDA4.md.

bucle_rt.py:
  · G4 · guarda por ensayo: al acabar un lote (guarda y repetición), cada ensayo se apunta en <destino>/guardados.txt,
    dentro de su carpeta (un cerrado no sale de la suya). Antes del primer lote, todo .jsonl de corridas/ que no esté ahí
    (resto de un lote cortado, o de un bucle muerto con kill -9) se aparta SIN ABRIRLO a sustituidos/huerfanos_<etiqueta>_<hora>/;
    y si el bucle sale con un lote a medias (corte o PARA), todo lo de ese lote, a sustituidos/<lote>_cortado_<hora>/.
    Lo hace el propio bucle con mueve(); del registro abierto sólo salen nombres de abiertos y, de cerrados, el número.
  · ESPERA_COLA = PAD_CERRADO + 30 s (150 s con PAD = 120): medido, banco.sh para ≤ 3,6 s y el relleno tras un corte < PAD.
  · prueba previa: politica_de_trabajo.py con CADA banco que va a correr y con rv_guiones (como corre_rt.sh); bucle_rt.py
    tiene que correr desde la carpeta del congelado; un TimeoutExpired es un PARA registrado (rc 124), no una caída.
  · limpia: apunta qué procesos mató por PID que NO eran de los grupos de las colas (p. ej. un «timeout» de banco.sh).
corre_rt.sh:
  · politica_de_trabajo.py recibe el banco ($B) y los guiones ($G): el congelado cubre los montados, ensayo*, celda, sim2d,
    banco.sh, los mapas, salud_rc.py y analiza_v3.py (G1).
  · pg() con «timeout --foreground»: sin él, timeout se pone en su propio grupo y el killpg de la cola no lo alcanza.
"""

ESPERA = ('ESPERA_COLA = 150.0   # RONDA 3: s de espera tras el SIGTERM a una cola (relleno de 120 s de un cerrado + banco.sh para)\n',
          '# RONDA 4 (REVISION_RONDA3 §2.4): banco.sh para tarda ≤ 3,6 s (medido, 24 ensayos del humo 3) y el relleno de un cerrado\n'
          '# tras un corte es < PAD: el peor caso es ≈ PAD + 4 s. Se espera PAD + 30 s (150 s con PAD_CERRADO = 120).\n'
          'ESPERA_COLA = float(os.environ.get("PAD_CERRADO", "120")) + 30.0\n', 1)

INIT = ("        self.procs = []             # RONDA 3, gpuedge: los Popen de cola_rt.sh de ESTE bucle (cada uno, su grupo)\n",
        "        self.procs = []             # RONDA 3, gpuedge: los Popen de cola_rt.sh de ESTE bucle (cada uno, su grupo)\n"
        "        self.curso = None           # RONDA 4: (lote, {(trial_id, banco, destino)}) del lote en curso (aparta_cortado)\n", 1)

CORRE = ("            for t in q:\n                asig[t[0]] = (k, t[3])\n",
         "            for t in q:\n                asig[t[0]] = (k, t[3])\n"
         '                if getattr(self, "curso", None) is not None:          # RONDA 4: lo del lote en curso, por si se corta\n'
         "                    self.curso[1].add((t[0], k, t[3]))\n", 1)

LOTE_INI = ("        trabajos = self.lee_lote(nom); intento = 1\n",
            "        trabajos = self.lee_lote(nom); intento = 1\n"
            "        self.curso = (nom, set())                                       # RONDA 4: lote en curso\n", 1)

LOTE_FIN = ('            self.log(evento="excluidos_sistema", lote=nom, n=len(r2["senales_ids"]), ids=r2["senales_ids"])\n'
            "        return n\n",
            '            self.log(evento="excluidos_sistema", lote=nom, n=len(r2["senales_ids"]), ids=r2["senales_ids"])\n'
            "        fin = dict(asig); fin.update(asig2 if r[\"senales_ids\"] else {})   # RONDA 4: lo que pasó la guarda\n"
            "        self.marca_guardados(nom, fin)\n"
            "        return n\n", 1)

METODOS = '''    def marca_guardados(self, nom, fin):
        """RONDA 4 (REVISION_RONDA3 §2.4): cada ensayo del lote que pasó la guarda (y, si hizo falta, su repetición) se
        apunta en <destino>/guardados.txt, «trial_id lote», DENTRO de su carpeta: el de un cerrado no sale de la suya.
        Sólo lo que está ahí entra en un recuento (analiza_runtime.py lo exige). Los excluidos (cat. 10) también pasaron
        por la guarda: se apuntan, y excluidos_sistema.txt sigue diciendo que no cuentan."""
        por = {}
        for t, (k, dest) in fin.items():
            por.setdefault((k, dest), []).append(t)
        for (k, dest), ts in sorted(por.items()):
            with open(os.path.join(destino(banco(self.m, k), dest), "guardados.txt"), "a") as f:
                f.write("".join("%s %s\\n" % (t, nom) for t in sorted(ts)))
        self.log(evento="guardados", lote=nom, n=len(fin), por_banco={"%d/%s" % kd: len(v) for kd, v in sorted(por.items())})
        self.curso = None

    def barre_huerfanos(self):
        """RONDA 4 (REVISION_RONDA3 §2.4): antes del primer lote, todo <destino>/corridas/<trial_id>.jsonl que no esté en
        <destino>/guardados.txt —resto de un lote cortado o de un bucle muerto sin limpia— se aparta SIN ABRIRLO (mueve) a
        sustituidos/huerfanos_<etiqueta>_<hora>/. En los tres destinos de todos los bancos de la máquina. Al registro
        abierto van los trial_id de los abiertos y, de los cerrados, sólo cuántos."""
        et = "huerfanos_%s_%s" % (self.a.etiqueta, time.strftime("%Y%m%d_%H%M%S"))
        techo = dict(gpuedge=4, a6000=8)[self.m]; res = {}
        for k in range(1, techo + 1):
            T = banco(self.m, k)
            if not os.path.isdir(T):
                continue
            for dest in SUB:
                R = destino(T, dest); C = os.path.join(R, "corridas")
                if not os.path.isdir(C):
                    continue
                g = os.path.join(R, "guardados.txt")
                ok = {l.split()[0] for l in open(g) if l.strip()} if os.path.exists(g) else set()
                hu = sorted(f[:-6] for f in os.listdir(C) if f.endswith(".jsonl") and f[:-6] not in ok)
                for nombre in hu:
                    self.mueve(nombre, k, dest, et)
                if hu:
                    res["%d/%s" % (k, dest)] = hu if dest == "abierto" else len(hu)
        self.log(evento="huerfanos", a="sustituidos/" + et, apartados=res)

    def aparta_cortado(self):
        """RONDA 4 (REVISION_RONDA3 §2.4): si el bucle sale con un lote a medias (corte o PARA), todo lo de ese lote —en
        cualquier banco e intento— se aparta SIN ABRIRLO (mueve) a sustituidos/<lote>_cortado_<hora>/: ningún .jsonl suyo
        se queda en corridas/ sin haber pasado la guarda. Va después de parar las colas."""
        if not getattr(self, "curso", None):                          # (un Bucle de prueba hecho con __new__ no lo trae)
            return None
        nom, ts = self.curso; et = "%s_cortado_%s" % (nom, time.strftime("%Y%m%d_%H%M%S")); n = {}
        for nombre, k, dest in sorted(ts):
            C = os.path.join(destino(banco(self.m, k), dest), "corridas")
            if any(os.path.exists(os.path.join(C, nombre + x)) for x in (".jsonl", ".arranque.txt", ".txt")):
                n[dest] = n.get(dest, 0) + 1
            self.mueve(nombre, k, dest, et)
        self.curso = None
        return dict(lote=nom, a="sustituidos/" + et, apartados_por_destino=n)

    def prueba_previa(self):
'''

PREVIA = ('''        man = os.path.join(RT, "congelado.json"); malos = {}
        for pref, nombre in sorted(clases.items()):
            o = run(["python3", os.path.join(RT, "politica_de_trabajo.py"), nombre, man])
            if o.returncode != 0:
                malos[pref] = (o.stdout + o.stderr).strip()[-400:]
        o = run([PY, os.path.join(RT, "prueba_carga.py"), man])
''', '''        man = os.path.join(RT, "congelado.json"); malos = {}
        # RONDA 4 (REVISION_RONDA3 §2.1, §3.7): con CADA banco que va a correr y con rv_guiones, como corre_rt.sh; el
        # bucle tiene que correr desde la carpeta del congelado; un TimeoutExpired es un PARA registrado (rc 124).
        RB = A if self.m == "gpuedge" else "/tmp/h/summit_sesiones/prep_20261124_ajuste"
        GG = os.path.join(RB, "rv_guiones")
        BB = [os.path.join(RB, ("rvg_%d" if self.m == "gpuedge" else "rva_%d") % k) for k in range(1, self.a.bancos + 1)]
        aqui = os.path.dirname(os.path.abspath(__file__))
        if self.m == "gpuedge" and os.path.realpath(aqui) != os.path.realpath(RT):
            malos["bucle_rt.py"] = "corre desde %s y el congelado es el de %s" % (aqui, RT)

        def run_t(c):
            try:
                return run(c)
            except subprocess.TimeoutExpired as e:
                return subprocess.CompletedProcess(c, 124, "", "TimeoutExpired: %s" % e)
        for pref, nombre in sorted(clases.items()):
            for Bk in BB:
                o = run_t(["python3", os.path.join(RT, "politica_de_trabajo.py"), nombre, man, Bk, GG])
                if o.returncode != 0:
                    malos["%s@%s" % (pref, os.path.basename(Bk))] = (o.stdout + o.stderr).strip()[-400:]
        o = run_t([PY, os.path.join(RT, "prueba_carga.py"), man])
''', 1)

LIMPIA_A6 = ('            self.log(evento="limpieza", maquina=self.m, contenedores_parados=parar, contenedores_vivos=quedan)\n',
             "            cortado = self.aparta_cortado()                           # RONDA 4: lo del lote a medias, aparte\n"
             '            self.log(evento="limpieza", maquina=self.m, contenedores_parados=parar, contenedores_vivos=quedan,\n'
             "                     cortado=cortado)\n", 1)

LIMPIA_G = ("        colas = self.para_colas()                                     # RONDA 3: primero las colas de este bucle\n",
            "        colas = self.para_colas()                                     # RONDA 3: primero las colas de este bucle\n"
            "        cortado = self.aparta_cortado()                               # RONDA 4: lo del lote a medias, aparte\n", 1)

MATA = ("                    os.kill(int(p), 2); muertos.append((int(p), bid[0].decode(), cmd))\n",
        "                    pg = os.getpgid(int(p))                           # RONDA 4: ¿era de un grupo de las colas?\n"
        "                    os.kill(int(p), 2); muertos.append((int(p), bid[0].decode(), cmd, pg))\n", 1)

LOG_LIMPIA = ('        self.log(evento="limpieza", colas=colas, kill_INT=muertos)\n',
              "        fuera = [m[0] for m in muertos if m[3] not in colas[\"grupos_SIGTERM\"]]\n"
              '        self.log(evento="limpieza", colas=colas, kill_INT=muertos, fuera_de_los_grupos=fuera, cortado=cortado)\n', 1)

EMPIEZA = ('    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha)\n',
           "    b.barre_huerfanos()                                               # RONDA 4: lo que no pasó la guarda, aparte\n"
           '    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha)\n', 1)

RONDA4_BUCLE = (ESPERA, INIT, CORRE, LOTE_INI, LOTE_FIN, ("    def prueba_previa(self):\n", METODOS, 1), PREVIA,
                LIMPIA_A6, LIMPIA_G, MATA, LOG_LIMPIA, EMPIEZA)

EXIGIDO_R4 = ("def marca_guardados(", "def barre_huerfanos(", "def aparta_cortado(", "b.barre_huerfanos()",
              "self.marca_guardados(nom, fin)", "run_t([PY", "nombre, man, Bk, GG]", "subprocess.TimeoutExpired",
              'ESPERA_COLA = float(os.environ.get("PAD_CERRADO", "120")) + 30.0', "fuera_de_los_grupos=fuera")

# corre_rt.sh (sobre el texto ya generado)
RONDA4_CORRE = (('PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json) || ',
                 'PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json $B $G) || ', 1),
                ('pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }\n',
                 '# RONDA 4: --foreground para que timeout no se ponga en su propio grupo (el killpg de la cola lo alcanza)\n'
                 'pg() { timeout --foreground 8 ros2 param get "$@" 2>&1 | tail -1; }\n', 1))
EXIGIDO_R4_CORRE = ("$RT/congelado.json $B $G)", "timeout --foreground 8")
