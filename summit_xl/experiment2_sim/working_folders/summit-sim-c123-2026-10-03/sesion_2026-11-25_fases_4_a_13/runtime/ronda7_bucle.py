#!/usr/bin/env python3
r"""Sustituciones de la RONDA 7 (26-nov-2026) para bucle_rt.py, corre_rt.sh y cola_rt.sh; las aplica genera_corre_rt.py
DESPUÉS de las de la ronda 6 (y de comprobar las suyas). (texto que tiene que aparecer, texto nuevo, veces). Ver
REVISION_RONDA6.md (R1–R4 y menores) y runtime_humo/RONDA7.md. La defensa de la ronda 6, llevada a la SALIDA: el acta dice
también QUÉ SE CUENTA (muestra.conjunto, rt/acta.py) y nada cuenta dos veces.

corre_rt.sh:
  · (R1, R2) antes de crear nada en el destino: entorno_acta.py trabajo — el trabajo tiene que estar en el conjunto del
    acta con ESA lista y ESE destino, y no estar guardado (ni tener su .jsonl) en OTRO banco del acta («YA GUARDADO EN OTRO
    BANCO», exit 3). El sello del trabajo es el del acta: congelado, acta, trial_id, lote:línea y lista.
cola_rt.sh:
  · (R1, R2) por cada trabajo, lo mismo antes de nada: si está en otro banco, <trabajo>.repetido.txt y no se corre; si no
    está en el acta (o con otra lista u otro destino), <trabajo>.sello_mal.txt; «ya hecho» sólo con el sello del acta.
bucle_rt.py:
  · (R1) «ya hecho» por trial_id GLOBAL: antes de repartir un lote, los trabajos que ya estén en guardados.txt de
    CUALQUIER banco de la máquina (de su destino) no se reparten ni se corren; con su sello del acta, o PARA 6 (sello). Un
    trabajo en dos bancos → PARA 6. marca_guardados se niega a apuntar uno que ya esté en otro banco.
  · (R1) el lote tiene que ser de ESTA máquina según el acta (prepara_acta, lote_en_acta).
  · (R3) excluidos_sistema.txt se escribe con el motivo («TRABAJO<tab>señal»); --prueba-senal-doble TRABAJO (sólo con un
    acta de prueba) fuerza la señal en el lote Y en la repetición, para probar que el bucle escribe excluidos_sistema.txt.
  · (menores) un acta de tipo prueba sólo con --es-prueba; el evento «empieza» apunta el sha y el tipo del acta y el sha del
    congelado; motivo propio para el PARA por sello distinto y por un trabajo ya guardado en otro banco.
"""

# ------------------------------------------------------------------------------------------------ corre_rt.sh
CORRE_TRABAJO = ('''# RONDA 6 (G2): un .jsonl que ya existe sólo se continúa si su sello es el de este congelado y esta acta
if [ -s $C/$NOMBRE.jsonl ] && [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" != "${CONGELADO_SHA:-} $ACTA_SHA" ]; then
  echo "CONGELADO NO CASA: $C/$NOMBRE.jsonl ya existe con otro sello (u otro congelado): no se corre ni se mezcla"; exit 3
fi
''', '''# RONDA 7 (REVISION_RONDA6 R1, R2): el trabajo tiene que estar en el CONJUNTO del acta con esta lista y este destino, y no
# estar ya guardado (ni tener su .jsonl) en otro banco del acta; el sello del acta lleva trial_id, lote:línea y lista
ST=$(python3 -I -B $RT/entorno_acta.py trabajo "$ACTA" "$ACTA_SHA" "${CONGELADO_SHA:-}" $B $NOMBRE $LISTA $DEST < /dev/null); RS=$?
if [ $RS = 4 ]; then echo "YA GUARDADO EN OTRO BANCO: $ST"; exit 3; fi
[ $RS = 0 ] || { echo "NO ESTÁ EN EL ACTA: $ST: no se corre"; exit 3; }
eval "$ST"   # SELLO
# un .jsonl que ya existe sólo se continúa si su sello es el del acta (congelado, acta, trial_id, lote:línea, lista)
if [ -s $C/$NOMBRE.jsonl ] && [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" != "$SELLO" ]; then
  echo "SELLO DISTINTO: $C/$NOMBRE.jsonl ya existe con otro sello (otro congelado, otra acta u otra lista): no se corre ni se mezcla"; exit 3
fi
''', 1)
CORRE_SELLA = ('''[ -s $C/$NOMBRE.jsonl ] || echo "$CONGELADO_SHA $ACTA_SHA" > $C/$NOMBRE.sello   # RONDA 6 (G2): el sello del trabajo
''', '''[ -s $C/$NOMBRE.jsonl ] || echo "$SELLO" > $C/$NOMBRE.sello   # RONDA 7: el sello del acta (congelado acta trial_id lote:línea lista)
''', 1)
RONDA7_CORRE = (CORRE_TRABAJO, CORRE_SELLA)
EXIGIDO_R7_CORRE = ("entorno_acta.py trabajo", "YA GUARDADO EN OTRO BANCO", 'echo "$SELLO" > $C/$NOMBRE.sello', 'eval "$ST"   # SELLO')

# ------------------------------------------------------------------------------------------------ cola_rt.sh
COLA_SELLO = ('SELLO="$CONGELADO_SHA $ACTA_SHA"\n',
              '# RONDA 7: el sello de cada trabajo lo da el acta (entorno_acta.py trabajo), trabajo a trabajo\n'
              'RT=${RT:-$A/rt_runtime}\n', 1)
_TRABAJO = ('    ST=$(python3 -I -B $RT/entorno_acta.py trabajo "$ACTA" "$ACTA_SHA" "$CONGELADO_SHA" $B $NOMBRE $G/listas/$LISTA $DEST < /dev/null); RS=$?\n')
COLA_ABIERTO = ('''    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date '+%T') ya hecho $NOMBRE"; ''',
                '    # RONDA 7 (R1, R2): en el conjunto del acta, con esta lista y este destino, y no guardado en otro banco\n' + _TRABAJO +
                '''    if [ $RS = 4 ]; then echo "$(date '+%T') YA GUARDADO EN OTRO BANCO $NOMBRE: $ST" | tee $C/$NOMBRE.repetido.txt; continue; fi\n'''
                '''    if [ $RS != 0 ]; then echo "$(date '+%T') NO ESTÁ EN EL ACTA $NOMBRE: $ST" | tee $C/$NOMBRE.sello_mal.txt; continue; fi\n'''
                '''    eval "$ST"\n'''
                '''    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date '+%T') ya hecho $NOMBRE"; ''', 1)
COLA_CERRADO = ('''    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date '+%T') ya hecho $NOMBRE" >> $R/cola.log; ''',
                _TRABAJO +
                '''    if [ $RS = 4 ]; then echo "$(date '+%T') YA GUARDADO EN OTRO BANCO $NOMBRE" > $C/$NOMBRE.repetido.txt; continue; fi\n'''
                '''    if [ $RS != 0 ]; then echo "$(date '+%T') NO ESTÁ EN EL ACTA $NOMBRE" > $C/$NOMBRE.sello_mal.txt; continue; fi\n'''
                '''    eval "$ST"\n'''
                '''    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date '+%T') ya hecho $NOMBRE" >> $R/cola.log; ''', 1)
RONDA7_COLA = (COLA_SELLO, COLA_ABIERTO, COLA_CERRADO)
EXIGIDO_R7_COLA = ("RT=${RT:-$A/rt_runtime}", "repetido.txt", 'eval "$ST"')

# ------------------------------------------------------------------------------------------------ bucle_rt.py
MOTIVOS = ('''MOTIVO_CONGELADO = (''', '''MOTIVO_SELLO = ("SELLO DISTINTO: un trabajo trae un .jsonl cuyo <trabajo>.sello no es el del acta de ahora (congelado, acta, "
                "trial_id, lote:línea y lista: RONDA 7), o la cola no lo encontró en el conjunto del acta (sello_mal.txt). No se "
                "cuenta ni se mezcla nada: PARA")
MOTIVO_REPETIDO = ("YA GUARDADO EN OTRO BANCO: un trabajo del lote ya está guardado (o tiene su .jsonl) en otro banco de la "
                   "máquina (RONDA 7, R1): un ensayo no se corre ni se cuenta dos veces. PARA")
MOTIVO_CONGELADO = (''', 1)

ARGS = ('''    ap.add_argument("--acta", required=True); ap.add_argument("--acta-sha", required=True)   # RONDA 6
''', '''    ap.add_argument("--acta", required=True); ap.add_argument("--acta-sha", required=True)   # RONDA 6
    ap.add_argument("--es-prueba", action="store_true"); ap.add_argument("--prueba-senal-doble", nargs="*")   # RONDA 7
''', 1)

PREPARA_TIPO = ('''    if A["tipo"] == "evaluacion" and (a.prueba_lote_repetido or a.prueba_senal):
        para("con un acta de evaluación no valen --prueba-senal ni --prueba-lote-repetido", 2)
''', '''    if A["tipo"] == "evaluacion" and (a.prueba_lote_repetido or a.prueba_senal or getattr(a, "prueba_senal_doble", None)):
        para("con un acta de evaluación no valen --prueba-senal, --prueba-senal-doble ni --prueba-lote-repetido", 2)
    if (A["tipo"] == "prueba") != bool(getattr(a, "es_prueba", False)):            # RONDA 7 (menor 1)
        para("un acta de tipo «prueba» sólo con --es-prueba (y --es-prueba sólo con un acta de prueba); ésta es de %s" % A["tipo"], 2)
    try:
        AC.conjunto(A)                                                # RONDA 7: el acta dice qué se cuenta
    except AC.Rechazo as e:
        para("acta: %s" % e, 6)
''', 1)

PREPARA_LOTE = ('''            AC.lote_en_acta(A, G, nom)
''', '''            AC.lote_en_acta(A, G, nom, maquina=a.maquina)              # RONDA 7: y de ESTA máquina
''', 1)

INIT = ('''        self.forz_lote = set(a.prueba_lote_repetido or []); self.forz_sen = set(a.prueba_senal or [])
''', '''        self.forz_lote = set(a.prueba_lote_repetido or []); self.forz_sen = set(a.prueba_senal or [])
        self.forz_doble = {t: 2 for t in (getattr(a, "prueba_senal_doble", None) or [])}   # RONDA 7: lote y repetición
''', 1)

GUARDA_FORZ = ('''            if nombre in self.forz_sen and not s.get("senal_sistema"):
                s["senal_sistema"] = "PRUEBA (forzada)"; self.forz_sen.discard(nombre)
''', '''            if nombre in self.forz_sen and not s.get("senal_sistema"):
                s["senal_sistema"] = "PRUEBA (forzada)"; self.forz_sen.discard(nombre)
            if getattr(self, "forz_doble", {}).get(nombre) and not s.get("senal_sistema"):     # RONDA 7: también en la repetición
                s["senal_sistema"] = "PRUEBA (forzada) doble"; self.forz_doble[nombre] -= 1
''', 1)

GUARDA_R = ('''                 congelado_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "CONGELADO"))
''', '''                 congelado_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "CONGELADO"),
                 sello_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "SELLO"),          # RONDA 7
                 repetido_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "REPETIDO"))
''', 1)

SALUD = ('''        if os.path.exists(os.path.join(C, nombre + ".sello_mal.txt")):   # RONDA 6 (G2): la cola vio un .jsonl de otro congelado
            return dict(trial_id=nombre, senal_sistema="CONGELADO", hz_ctl=None, sinc_ok=None, sello="sello_mal")
''', '''        if os.path.exists(os.path.join(C, nombre + ".repetido.txt")):    # RONDA 7 (R1): ya estaba guardado en otro banco
            return dict(trial_id=nombre, senal_sistema="REPETIDO", hz_ctl=None, sinc_ok=None)
        if os.path.exists(os.path.join(C, nombre + ".sello_mal.txt")):   # RONDA 6 (G2): la cola vio un .jsonl de otro congelado
            return dict(trial_id=nombre, senal_sistema="SELLO", hz_ctl=None, sinc_ok=None, sello="sello_mal")
''', 1)
SALUD_SELLO = ('''            if not os.path.exists(fs) or open(fs).read().strip() != "%s %s" % (ac["cong_sha"], ac["A"]["_sha"]):
                return dict(trial_id=nombre, senal_sistema="CONGELADO", hz_ctl=None, sinc_ok=None, sello="distinto o sin sello")
''', '''            if not os.path.exists(fs) or open(fs).read().strip() != AC.sello(ac["A"], ac["cong_sha"], nombre):   # RONDA 7
                return dict(trial_id=nombre, senal_sistema="SELLO", hz_ctl=None, sinc_ok=None, sello="distinto o sin sello")
''', 1)

MUEVE = ('''                                        nombre + ".sello", nombre + ".sello_mal.txt")),''',
         '''                                        nombre + ".sello", nombre + ".sello_mal.txt", nombre + ".repetido.txt")),''', 1)

LOTE_ANTES = ('''        trabajos = self.lee_lote(nom); intento = 1
        self.curso = (nom, set())                                       # RONDA 4: lote en curso
''', '''        trabajos = self.lee_lote(nom); intento = 1
        hechos = self.ya_guardados(nom, trabajos)                       # RONDA 7 (R1): «ya hecho» por trial_id GLOBAL
        if hechos:
            self.log(evento="ya_guardados", lote=nom, n=len(hechos),
                     por_banco={"%d/%s" % kd: sum(1 for v in hechos.values() if v == kd) for kd in sorted(set(hechos.values()))})
            trabajos = [t for t in trabajos if t[0] not in hechos]
        if not trabajos:
            self.marca_guardados(nom, {})
            return n
        self.curso = (nom, set())                                       # RONDA 4: lote en curso
''', 1)

LOTE_PARA = ('''            if r["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r["congelado_mal"]); sys.exit(6)
            if r["pasa"]:
''', '''            if r["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r["congelado_mal"]); sys.exit(6)
            if r.get("sello_mal"):                                          # RONDA 7: motivo propio
                self.log(evento="PARA", motivo=MOTIVO_SELLO, ids=r["sello_mal"]); sys.exit(6)
            if r.get("repetido_mal"):
                self.log(evento="PARA", motivo=MOTIVO_REPETIDO, ids=r["repetido_mal"]); sys.exit(6)
            if r["pasa"]:
''', 1)
LOTE_PARA2 = ('''            if r2["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r2["congelado_mal"]); sys.exit(6)
''', '''            if r2["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r2["congelado_mal"]); sys.exit(6)
            if r2.get("sello_mal"):                                         # RONDA 7
                self.log(evento="PARA", motivo=MOTIVO_SELLO, ids=r2["sello_mal"]); sys.exit(6)
            if r2.get("repetido_mal"):
                self.log(evento="PARA", motivo=MOTIVO_REPETIDO, ids=r2["repetido_mal"]); sys.exit(6)
''', 1)
EXCLUIDOS = ('''                with open(os.path.join(R, "excluidos_sistema.txt"), "a") as f:
                    f.write("%s\\n" % t)
''', '''                with open(os.path.join(R, "excluidos_sistema.txt"), "a") as f:   # RONDA 7: con el motivo (la señal)
                    f.write("%s\\t%s\\n" % (t, " ".join(str(S2[t].get("senal_sistema") or "").split())))
''', 1)

MARCA = ('''    def marca_guardados(self, nom, fin):
''', '''    def ya_guardados(self, nom, trabajos):
        """RONDA 7 (REVISION_RONDA6 R1): los trabajos del lote que ya están en guardados.txt de CUALQUIER banco de esta
        máquina (en la carpeta de su destino) → {trabajo: (banco, destino)}. No se reparten ni se corren otra vez, aunque
        el bucle se relance con otro --bancos. Cada uno tiene que tener su .jsonl y el sello del acta de ahora (si no,
        PARA 6, MOTIVO_SELLO); en dos bancos → PARA 6 (MOTIVO_REPETIDO). Sólo se miran rutas con el nombre exacto."""
        techo = dict(gpuedge=4, a6000=8)[self.m]; out = {}; ac = getattr(self, "acta", None)
        for t in trabajos:
            nombre, dest = t[0], t[3]; donde = []
            for k in range(1, techo + 1):
                R = destino(banco(self.m, k), dest); g = os.path.join(R, "guardados.txt")
                if os.path.exists(g) and any(l.split()[:1] == [nombre] for l in open(g, errors="replace")):
                    donde.append(k)
            if len(donde) > 1:
                self.log(evento="PARA", motivo=MOTIVO_REPETIDO, lote=nom, ids=[nombre], bancos=donde); sys.exit(6)
            if donde:
                k = donde[0]; C = os.path.join(destino(banco(self.m, k), dest), "corridas")
                fs = os.path.join(C, nombre + ".sello")
                bien = os.path.exists(os.path.join(C, nombre + ".jsonl")) and ac is not None and os.path.exists(fs) and \\
                    open(fs).read().strip() == AC.sello(ac["A"], ac["cong_sha"], nombre)
                if not bien:
                    self.log(evento="PARA", motivo=MOTIVO_SELLO + " (ya guardado en el banco %d sin su .jsonl o con otro sello)" % k,
                             lote=nom, ids=[nombre]); sys.exit(6)
                out[nombre] = (k, dest)
        return out

    def marca_guardados(self, nom, fin):
''', 1)
MARCA_OTRO = ('''        ya = 0
        for (k, dest), ts in sorted(por.items()):
            g = os.path.join(destino(banco(self.m, k), dest), "guardados.txt")   # RONDA 5: sin duplicados
''', '''        ya = 0
        techo = dict(gpuedge=4, a6000=8)[self.m]                       # RONDA 7 (R1): ninguno puede estar ya en OTRO banco
        for (k, dest), ts in sorted(por.items()):
            for k2 in range(1, techo + 1):
                g2 = os.path.join(destino(banco(self.m, k2), dest), "guardados.txt")
                if k2 != k and os.path.exists(g2):
                    otros = sorted(set(ts) & {l.split()[0] for l in open(g2, errors="replace") if l.strip()})
                    if otros:
                        self.log(evento="PARA", motivo=MOTIVO_REPETIDO, lote=nom, ids=otros, bancos=[k, k2]); sys.exit(6)
        for (k, dest), ts in sorted(por.items()):
            g = os.path.join(destino(banco(self.m, k), dest), "guardados.txt")   # RONDA 5: sin duplicados
''', 1)

EMPIEZA = ('''    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha)
''', '''    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha,   # RONDA 7: el acta y el congelado
          acta=acta_["A"]["_ruta"], acta_sha256=acta_["A"]["_sha"], acta_tipo=acta_["A"]["tipo"], congelado_sha256=acta_["cong_sha"],
          n_conjunto=len(AC.conjunto(acta_["A"])))
''', 1)

CABECERA = ('''  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes L1 … --acta ACTA --acta-sha SHA
"""''', '''  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes L1 … --acta ACTA --acta-sha SHA

RONDA 7 (26-nov-2026, REVISION_RONDA6 R1–R3; runtime_humo/RONDA7.md): el acta dice QUÉ SE CUENTA (muestra.conjunto). Un
trabajo ya guardado en CUALQUIER banco de la máquina no se reparte ni se corre otra vez (aunque se relance con otro
--bancos); el lote tiene que ser de esta máquina; el sello de cada trabajo lleva trial_id, lote:línea y lista; un acta de
prueba sólo con --es-prueba; --prueba-senal-doble TRABAJO (sólo prueba) fuerza la señal en el lote y en la repetición.
"""''', 1)

RONDA7_BUCLE = (MOTIVOS, ARGS, PREPARA_TIPO, PREPARA_LOTE, INIT, GUARDA_FORZ, GUARDA_R, SALUD, SALUD_SELLO, MUEVE, LOTE_ANTES,
                LOTE_PARA, LOTE_PARA2, EXCLUIDOS, MARCA, MARCA_OTRO, EMPIEZA, CABECERA)
EXIGIDO_R7 = ("def ya_guardados(", "hechos = self.ya_guardados(nom, trabajos)", "MOTIVO_SELLO", "MOTIVO_REPETIDO",
              'ap.add_argument("--es-prueba", action="store_true")', "AC.lote_en_acta(A, G, nom, maquina=a.maquina)",
              'AC.sello(ac["A"], ac["cong_sha"], nombre)', 'acta_sha256=acta_["A"]["_sha"]', '"PRUEBA (forzada) doble"')
