#!/usr/bin/env python3
r"""Sustituciones de la RONDA 5 (26-nov-2026) para bucle_rt.py y corre_rt.sh; las aplica genera_corre_rt.py DESPUÉS de las de
las rondas 3 y 4. (texto que tiene que aparecer, texto nuevo, veces). Ver REVISION_RONDA4.md §1.2, §1.3, §3.6 y RONDA5.md.

bucle_rt.py:
  · G-B · guarda del lote: un sinc_ok None en un episodio que debía sincronizar (salud_rt «sinc_debia»: pasó por el
    supervisor) cuenta como sincronía fallida, igual que un False. Antes un SINC=0 salía como None y no contaba.
  · G-C · cerrojo: antes de la prueba previa, flock NO bloqueante sobre <raíz>/bucle_<máquina>.lock y sobre
    <banco>/bucle.lock de cada banco que va a usar. Si alguno está tomado, PARA (exit 7) sin tocar nada: ni limpia, ni
    barre, ni colas. Después, PARA (exit 7) si hay procesos vivos con BANCO_ID=rvg_K de esos bancos, o con
    rvg_K/cola_rt.sh o rvg_K/corre_rt.sh en la línea de órdenes (colas de un bucle muerto con kill -9), salvo los
    map_server 943642/943644 y el propio bucle. En la A6000: contenedores rva_* vivos [C: sin probar allí].
    barre_huerfanos no aparta NADA de un banco con procesos vivos (lo apunta).
  · guardados.txt sin duplicados: marca_guardados sólo añade los trial_id que no estaban (relanzar un lote ya guardado
    los repetía).
corre_rt.sh:
  · G-B: SINC distinto de 1 → «CONGELADO NO CASA» (exit 3) antes de nada, dentro del arranque (el bucle PARA con exit 6).
"""

SINC_GUARDA = ('        n = len(S); sinc = sum(1 for s in S.values() if s.get("sinc_ok") is False)\n',
               '        # RONDA 5 (G-B): None en un episodio que debía sincronizar (salud_rt «sinc_debia») también es fallo\n'
               '        n = len(S); sinc = sum(1 for s in S.values() if s.get("sinc_ok") is False or\n'
               '                               (s.get("sinc_ok") is None and s.get("sinc_debia")))\n', 1)

GUARDADOS = (r'''        for (k, dest), ts in sorted(por.items()):
            with open(os.path.join(destino(banco(self.m, k), dest), "guardados.txt"), "a") as f:
                f.write("".join("%s %s\n" % (t, nom) for t in sorted(ts)))
        self.log(evento="guardados", lote=nom, n=len(fin), por_banco={"%d/%s" % kd: len(v) for kd, v in sorted(por.items())})
''', r'''        ya = 0
        for (k, dest), ts in sorted(por.items()):
            g = os.path.join(destino(banco(self.m, k), dest), "guardados.txt")   # RONDA 5: sin duplicados
            hay = {l.split()[0] for l in open(g) if l.strip()} if os.path.exists(g) else set()
            nuevos = [t for t in sorted(ts) if t not in hay]; ya += len(ts) - len(nuevos)
            with open(g, "a") as f:
                f.write("".join("%s %s\n" % (t, nom) for t in nuevos))
        self.log(evento="guardados", lote=nom, n=len(fin), ya_estaban=ya,
                 por_banco={"%d/%s" % kd: len(v) for kd, v in sorted(por.items())})
''', 1)

METODOS5 = (r'''    def marca_guardados(self, nom, fin):
''', r'''    def toma_cerrojos(self):
        """RONDA 5 (REVISION_RONDA4 §1.3, G-C): flock NO bloqueante sobre <raíz>/bucle_<máquina>.lock y <banco>/bucle.lock
        de cada banco que va a usar. Se quedan tomados mientras viva el proceso (los hijos no heredan el descriptor:
        close_fds). Si alguno está tomado: suelta los suyos y devuelve pasa = False con quién lo tiene."""
        import fcntl
        self._cerrojos = []; tomados = []
        rutas = [os.path.join(raiz(self.m), "bucle_%s.lock" % self.m)] + \
            [os.path.join(banco(self.m, k), "bucle.lock") for k in range(1, self.a.bancos + 1)]
        for r in rutas:
            f = open(r, "a+")
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                f.seek(0); quien = f.read().strip()[-200:]; f.close()
                for g in self._cerrojos:
                    g.close()
                self._cerrojos = []
                return dict(pasa=False, ocupado=r, quien=quien, tomados_y_soltados=tomados)
            f.seek(0); f.truncate()
            f.write("pid %d · etiqueta %s · %s\n" % (os.getpid(), self.a.etiqueta, time.strftime("%F %T %Z"))); f.flush()
            self._cerrojos.append(f); tomados.append(r)
        return dict(pasa=True, tomados=tomados)

    def vivos_de_bancos(self, ks):
        """RONDA 5 (G-C): procesos vivos de los bancos ks: BANCO_ID=rvg_K en /proc/<pid>/environ (el filtro de limpia) o
        rvg_K/cola_rt.sh · rvg_K/corre_rt.sh en la línea de órdenes (una cola de un bucle muerto con kill -9, entre dos
        ensayos). Nunca cuenta los map_server 943642/943644 ni este proceso. Sin /proc no se puede mirar: se devuelve
        como vivo (falla cerrado). A6000: contenedores rva_* vivos [C: sin probar allí]."""
        if self.m != "gpuedge":
            ps = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()
            return [dict(contenedor=c) for c in ps if c.startswith("rva_")]
        if not os.path.isdir(PROC):
            return [dict(pid=None, bancos=sorted(ks), cmd="no existe %s: no se puede mirar" % PROC)]
        nombres = {"rvg_%d" % k for k in ks}; yo = os.getpid(); out = []
        for p in os.listdir(PROC):
            if not p.isdigit() or int(p) in (yo, 943642, 943644):
                continue
            try:
                if os.stat(os.path.join(PROC, p)).st_uid != os.getuid():
                    continue
                env = open(os.path.join(PROC, p, "environ"), "rb").read().split(b"\0")
                cmd = open(os.path.join(PROC, p, "cmdline"), "rb").read().replace(b"\0", b" ").decode(errors="replace")
            except OSError:
                continue
            bid = {e[9:].decode(errors="replace") for e in env if e.startswith(b"BANCO_ID=")}
            hit = (bid & nombres) | {n for n in nombres if ("/%s/cola_rt.sh" % n) in cmd or ("/%s/corre_rt.sh" % n) in cmd}
            if hit:
                out.append(dict(pid=int(p), bancos=sorted(hit), cmd=cmd[:120]))
        return out

    def marca_guardados(self, nom, fin):
''', 1)

BARRE = (r'''        techo = dict(gpuedge=4, a6000=8)[self.m]; res = {}
        for k in range(1, techo + 1):
            T = banco(self.m, k)
            if not os.path.isdir(T):
                continue
''', r'''        techo = dict(gpuedge=4, a6000=8)[self.m]; res = {}
        # RONDA 5 (G-C): de un banco con procesos vivos no se aparta nada (sus .jsonl los puede estar escribiendo otro)
        vivos = self.vivos_de_bancos(range(1, techo + 1)); ocupados = {b for v in vivos for b in v.get("bancos", [])}
        for k in range(1, techo + 1):
            T = banco(self.m, k)
            if not os.path.isdir(T):
                continue
            if ("rvg_%d" % k) in ocupados or (self.m != "gpuedge" and vivos):
                res["%d" % k] = "NO SE BARRE: procesos vivos del banco"
                continue
''', 1)

MAIN = ('''    pv = b.prueba_previa(); b.log(evento="prueba_previa", **pv)
''', '''    # RONDA 5 (REVISION_RONDA4 §1.3, G-C): un solo bucle por máquina y por banco, y ningún resto vivo de otro. Un PARA aquí
    # no toca nada: sale antes del try/finally, así que ni limpia (que mataría por BANCO_ID lo del otro bucle) ni barre.
    ce = b.toma_cerrojos()
    if not ce["pasa"]:
        b.log(evento="PARA", motivo="cerrojo tomado: hay otro bucle en esta máquina o sobre estos bancos", **ce); sys.exit(7)
    vv = b.vivos_de_bancos(range(1, a.bancos + 1))
    if vv:
        b.log(evento="PARA", motivo="procesos vivos de los bancos (otro bucle o colas de un bucle muerto con kill -9)", vivos=vv)
        sys.exit(7)
    b.log(evento="cerrojo", **ce)
    pv = b.prueba_previa(); b.log(evento="prueba_previa", **pv)
''', 1)

PROC_VAR = ('IMAGEN = "summit-banco:humble-20261014"\n',
            'IMAGEN = "summit-banco:humble-20261014"\n'
            'PROC = "/proc"            # RONDA 5 (G-C): de aquí se leen los procesos vivos de los bancos\n', 1)

RONDA5_BUCLE = (SINC_GUARDA, GUARDADOS, METODOS5, BARRE, MAIN, PROC_VAR)

EXIGIDO_R5 = ("def toma_cerrojos(", "def vivos_de_bancos(", "fcntl.LOCK_EX | fcntl.LOCK_NB", "ce = b.toma_cerrojos()",
              'sys.exit(7)', 's.get("sinc_debia")', "NO SE BARRE", "ya_estaban=ya", 'PROC = "/proc"')

# corre_rt.sh (sobre el texto ya generado, tras la ronda 4)
RONDA5_CORRE = (('PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json $B $G) || ',
                 '# RONDA 5 (G-B): con SINC distinto de 1 el ensayo no sincroniza el ruido: no se corre (el bucle PARA)\n'
                 '[ "$SINC" = 1 ] || { echo "CONGELADO NO CASA: SINC=$SINC y el runtime sólo corre con SINC=1: no se corre"; exit 3; }\n'
                 'PT=$(python3 $RT/politica_de_trabajo.py $NOMBRE $RT/congelado.json $B $G) || ', 1),)
EXIGIDO_R5_CORRE = ('[ "$SINC" = 1 ] || {',)
