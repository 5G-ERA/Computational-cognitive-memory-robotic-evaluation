#!/usr/bin/env python3
"""LAZO CERRADO del runtime (generado por genera_corre_rt.py desde bucle_rc.py v2 sha 4e535f438b907dde): el mismo bucle
de la recogida lanzando cola_rt.sh, con destinos rt/, rt_D4_sellado/ y rt_prueba/, la guarda de salud de
salud_rt (runtime/) y el ritmo exigido sólo en los bancos con algún episodio que cruza.
Bucle de lotes y cola de repeticiones de la recogida principal con B1 (PLAN_RECOGIDA_FINAL.md §8) · 25-nov-2026.

Corre en el ANFITRIÓN de una máquina (gpuedge o la A6000), sin nice (sólo espera; los bancos llevan su nice), lanzado con
setsid nohup. Por cada lote (rv_guiones/lotes/<LOTE>.txt, una línea por trabajo: NOMBRE CAND LISTA DEST):

  1. reparte los trabajos del lote en turno entre los N bancos (rvg_K en gpuedge, contenedor rva_K en la A6000) y los
     lanza escalonados ESC s; espera a que acaben TODOS;
  2. guarda del lote, CIEGA al desenlace (salud_rc.salud, que no calcula ni devuelve nada del desenlace):
       · ritmo: mediana de las medianas por ensayo de /robot/cmd_vel_nav ≥ 19,5 Hz y ningún banco < 19,5
       · sincronía del ruido fallida en ≤ 2 % de los ensayos
       · señales de sistema: no más de 2 % del lote, o menos de 2 ensayos
     si no pasa → TODO el lote se mueve (sin abrirlo) a <destino>/sustituidos/<lote>_i<intento>/ y se repite con las
     mismas semillas y la mitad de bancos (mínimo 1); la máquina sigue con la mitad. Con 1 banco y sin pasar → PARA.
  3. si pasa: los ensayos con señal de sistema se mueven a sustituidos/ y se repiten UNA vez con la misma semilla; si la
     señal vuelve, el ensayo queda en <destino>/excluidos_sistema.txt (cat. 10, se cuenta, no entra en ningún dataset).
  5. LÁSER V2 (26-nov-2026, Renxi I165): si un arranque dice «NO ES EL LASER V2» o algún ensayo trae laser_v2_ok falso
     (salud_rc), se PARA toda la recogida: el simulador tiene que ser el del banco de B1, sin sesgo común de distancia.
  4. sha de B1: se comprueba al empezar y en el arranque de cada ensayo (corre_rc.sh). Si algún arranque dice «SHA
     DISTINTO» o «NO ES B1», se PARA toda la recogida (B1 no puede cambiar, §6.5).

Lo que escribe en el registro ABIERTO (bucle_<máquina>_<etiqueta>.log, JSON por línea): por lote e intento, bancos,
ensayos, ritmo (mediana y mínimo por banco), sincronías fallidas, número de señales y los trial_id con señal (un trial_id
no dice nada del desenlace). Los motivos de las señales de los trabajos cerrados (sellado / prueba_ruta) van DENTRO de
su carpeta (señales.jsonl). Nunca: estado de Nav2, choque, avance, holgura, etiqueta, categoría ni tiempos por ensayo.

  python3 bucle_rc.py --maquina gpuedge --bancos 4 --etiqueta RC --lotes RC_gpuedge_L01 RC_gpuedge_L02 ...
  pruebas del humo: --prueba-lote-repetido LOTE (la guarda de ese lote falla a la fuerza la 1.ª vez)
                    --prueba-senal TRIAL_ID      (ese ensayo da señal a la fuerza la 1.ª vez)
                    (RONDA 6: con un acta de EVALUACIÓN ninguna de las dos vale)

RONDA 6 (26-nov-2026, REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md): --acta ACTA --acta-sha SHA obligatorios. El acta
manda: RT, PY_RT, HOLGURA_ZONA, MUNDO_B1, guiones, bancos, lotes y listas; las colas y la prueba previa corren con su
entorno; cada cola recibe abierto el cerrojo de su banco; cada trabajo tiene que llevar el sello «congelado acta» de ahora.
  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes L1 … --acta ACTA --acta-sha SHA

RONDA 7 (26-nov-2026, REVISION_RONDA6 R1–R3; runtime_humo/RONDA7.md): el acta dice QUÉ SE CUENTA (muestra.conjunto). Un
trabajo ya guardado en CUALQUIER banco de la máquina no se reparte ni se corre otra vez (aunque se relance con otro
--bancos); el lote tiene que ser de esta máquina; el sello de cada trabajo lleva trial_id, lote:línea y lista; un acta de
prueba sólo con --es-prueba; --prueba-senal-doble TRABAJO (sólo prueba) fuerza la señal en el lote y en la repetición.

RONDA 8 (26/27-nov-2026, REVISION_RONDA7; runtime_humo/RONDA8.md): con un acta de D4 GENERADO, el bucle genera las listas,
los lotes y el conjunto con «lector_d4.py listas» desde el tar sellado (en <runtime>/../rt_D4_sellado, antes del primer
lote) y los lee de ahí; «--lotes D4» = todos los generados de esta máquina. La repetición de los ensayos con señal tiene
que pasar la guarda de ritmo y de sincronía (si no, PARA 4).
  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes D4 --acta ACTA --acta-sha SHA

RONDA 9 (27-nov-2026, REVISION_RONDA8 X1; runtime_humo/RONDA9.md): el congelado se comprueba (entero) antes de nada, y las
listas de D4 se generan DESPUÉS, dentro del cerrojo del bucle y tras una prueba de carga de las políticas; si algo para
después de generar, el motivo dice que las listas siguen valiendo para esta acta y da la orden exacta para apartarlas
(lector_d4.py retira, con la autorización de Adrián) si hay que rehacerla.

RONDA 19 (28-nov-2026, decisión D3 del agente principal POR DELEGACIÓN de Adrián, 28-nov 09:31; runtime_humo/RONDA19.md): toda la
fase 8 corre en gpuedge (plan_lazo: todos los lotes son de gpuedge, con ensayos enteros) y LAS CUATRO POLÍTICAS DE UN ENSAYO VAN AL
MISMO BANCO. El reparto ya no es por posición en el lote (trabajos[i::n]) sino por ensayo (ensayo_de: lo que va tras «__»): el
k-ésimo ensayo del lote, al banco (k mod n) + 1. Lo ya guardado de un ensayo (tras un corte) fija su banco; si no cabe en los bancos
de ahora o dos políticas del mismo ensayo están en bancos distintos, PARA 7. La repetición de un ensayo con señal va al banco donde
corrió. Un lote que se repite con la mitad de bancos se reparte otra vez por ensayo: las cuatro siguen juntas (si un ensayo tenía
algo ya guardado en un banco que ya no se usa, PARA 7). Un trabajo sin «__»
(lotes de prueba de antes) es su propio ensayo.

RONDA 21 (28-nov-2026, decisión D3′ de Adrián, 28-nov 11:25 «dale», que sustituye a D3; runtime_humo/RONDA21.md): la fase 8 corre en
gpuedge (4 bancos, en el anfitrión) Y en la A6000 (8 bancos, uno por contenedor), un bucle en cada máquina, cada uno con SUS lotes
(«--lotes D4» = los de su máquina). En la A6000:
  · NO se generan listas ni se abre D4: el conjunto es el PAQUETE que exportó gpuedge («lector_d4.py exporta»), en
    <raíz>/rt_D4_sellado/ (rt/acta.conjunto_importado, por sha). Sin él, PARA 6; nunca se llama al lector;
  · cada banco corre en un contenedor de la imagen del acta POR SU ID (rt/acta.fase8_maquinas: comprobado con «docker image inspect»
    antes de nada; si no es, PARA 6), con --cpus del acta, el usuario del acta, el árbol del anfitrión (~/summit_banco_a6) montado
    en /home/ros/summit_sesiones (la MISMA ruta que en gpuedge, así que RT, PY_RT, HOME, MUNDO_B1… del acta valen dentro tal cual)
    y el entorno de las colas del acta (ACTA con su ruta de dentro). La prueba previa (politica_de_trabajo y prueba_carga), igual,
    dentro de un contenedor: allí se comprueba el congelado entero; en el anfitrión, sólo su sha y que es de esta acta;
  · el cerrojo de cada banco lo toma su cola DENTRO del contenedor (cola_rt.sh, el mismo fichero bucle.lock por el montaje); el
    bucle del anfitrión sólo toma el de la máquina (bucle_a6000.lock). Un contenedor que no arranca (rc 125–127) PARA 7;
  · los resultados sellados se quedan en rva_K/rt_D4_sellado/ hasta que devuelve_a6000.py los lleva, en un tar con su sha y sin
    abrirlos, a gpuedge, donde se analizan. Aquí no se analiza nada.

RONDA 22 (28-nov-2026; REVISION_RONDA21 m-6, m-11 y m-f; runtime_humo/RONDA22.md):
  · (m-6) en la A6000, el bucle sólo corre con el python del anfitrión que fija el acta (rt/acta.comprueba_python_anfitrion: ruta, sha y
    -I); si no, PARA 6 antes de nada.
  · (m-11) cada contenedor monta el árbol del anfitrión ENTERO EN SÓLO LECTURA (:ro), y en lectura y escritura sólo lo que escribe el
    banco que corre: sus tres destinos (rt/, rt_D4_sellado/, rt_prueba/), su params/ (banco.sh escribe ahí ns_<ET>.yaml) y su
    bucle.lock (montajes_banco). Así, desde un contenedor no se puede escribir nada más del árbol: ni las D4_reserva_sellada de la
    recogida que guardan los rva_K, ni otro banco, ni el runtime. La prueba previa, todo en sólo lectura. El anfitrión crea antes esas
    carpetas y el cerrojo (un montaje cuyo origen no existe lo crearía docker como root).
  · (m-f) mover a sustituidos/ nunca pisa: si <destino>/sustituidos/<et>/<sub>/<fichero> ya existe (un relanzamiento con la misma
    etiqueta de lote), va a sustituidos/<et>_<hora>/.
"""
import argparse, glob, hashlib, json, os, shutil, signal, statistics, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import acta as AC   # noqa: E402  (RONDA 6: el acta de evaluación, lista blanca)
salud_rt = None          # se importa en main(), después de fijar MUNDO_B1 al mundo del banco 1 de esta máquina
# RUNTIME v2 (26-nov): salud_rt.salud = salud_rc.salud con «Setting pose» = 2 + recolocaciones, sin leer la traza
# cuando t0_pared es nulo y con runtime.sistema como señal de sistema (runtime/salud_rt.py)

B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
UMBRAL_HZ, MAX_SINC, MAX_SENAL = 19.5, 0.02, 0.02
# RONDA 4 (REVISION_RONDA3 §2.4): banco.sh para tarda ≤ 3,6 s (medido, 24 ensayos del humo 3) y el relleno de un cerrado
# tras un corte es < PAD: el peor caso es ≈ PAD + 4 s. Se espera PAD + 30 s (150 s con PAD_CERRADO = 120).
ESPERA_COLA = float(os.environ.get("PAD_CERRADO", "120")) + 30.0
SUB = {"abierto": "rt", "sellado": "rt_D4_sellado", "prueba_ruta": "rt_prueba"}
IMAGEN = "summit-banco:humble-20261014"   # el nombre (la recogida); RONDA 21: la fase 8 corre la imagen por su ID (rt/acta.fase8_maquinas)
PROC = "/proc"            # RONDA 5 (G-C): de aquí se leen los procesos vivos de los bancos
MOTIVO_SELLO = ("SELLO DISTINTO: un trabajo trae un .jsonl cuyo <trabajo>.sello no es el del acta de ahora (congelado, acta, "
                "trial_id, lote:línea y lista: RONDA 7), o la cola no lo encontró en el conjunto del acta (sello_mal.txt). No se "
                "cuenta ni se mezcla nada: PARA")
MOTIVO_REPETIDO = ("YA GUARDADO EN OTRO BANCO: un trabajo del lote ya está guardado (o tiene su .jsonl) en otro banco de la "
                   "máquina (RONDA 7, R1): un ensayo no se corre ni se cuenta dos veces. PARA")
MOTIVO_CONGELADO = ("CONGELADO NO CASA: politica_de_trabajo.py se negó en el arranque (congelado.json falta, no casa con el "
                    "disco o no trae la política del trabajo). Es un error de configuración, no un fallo del sistema: "
                    "no se repite ni va a excluidos_sistema.txt")


def ensayo_de(nombre):
    """RONDA 19 (D3): el ensayo de D4 de un trabajo «RT_<pol>__<trial_id>» (= plan_lazo.ensayo_de); el nombre si no lleva «__»."""
    return nombre.split("__", 1)[1] if "__" in nombre else nombre


def bancos_por_ensayo(trabajos, n, fijos=None):
    """RONDA 19 (D3): {trabajo: banco} con las cuatro políticas de un ensayo en el MISMO banco. El k-ésimo ensayo (en el orden en
    que aparece en `trabajos`), al banco (k mod n) + 1; lo de `fijos` ({trabajo: banco}: lo ya guardado o lo que se repite) fija el
    banco de su ensayo. ValueError si un ensayo tiene dos bancos fijados o uno que no está entre 1 y n."""
    ens = []; fij = {}
    for t in trabajos:
        e = ensayo_de(t[0])
        if e not in ens:
            ens.append(e)
    for nom, k in (fijos or {}).items():
        e = ensayo_de(nom)
        if fij.get(e, k) != k:
            raise ValueError("el ensayo %s tiene políticas en los bancos %d y %d" % (e, fij[e], k))
        fij[e] = k
    base = {e: i % n + 1 for i, e in enumerate(ens)}; base.update(fij)
    malos = sorted(e for e, k in base.items() if not 1 <= k <= n)
    if malos:
        raise ValueError("ensayos con banco fijado fuera de los %d de ahora: %s" % (n, malos[:4]))
    return {t[0]: base[ensayo_de(t[0])] for t in trabajos}


def raiz(m):
    return os.path.expanduser({"gpuedge": "~/summit_sesiones/prep_20261124_ajuste",
                               "a6000": "~/summit_banco_a6/prep_20261124_ajuste"}[m])


def montaje(A):
    """RONDA 21 (D3′): (carpeta del anfitrión de la A6000, la misma carpeta dentro del contenedor) del acta."""
    mo = AC.fase8(A, "a6000").get("montaje") or {}
    return os.path.expanduser(mo.get("anfitrion") or "~/summit_banco_a6"), mo.get("contenedor") or "/home/ros/summit_sesiones"


def al_anfitrion(A, p):
    """RONDA 21: una ruta del acta que vale DENTRO del contenedor (= la de gpuedge), en el anfitrión de la A6000."""
    h, c = montaje(A)
    return h + p[len(c):] if p and (p == c or p.startswith(c.rstrip("/") + "/")) else p


def al_contenedor(A, p):
    """RONDA 21: una ruta del anfitrión de la A6000, dentro del contenedor."""
    h, c = montaje(A); p = os.path.abspath(p) if p else p
    return c + p[len(h):] if p and (p == h or p.startswith(h.rstrip("/") + "/")) else p


ESCRIBE_BANCO = ("rt", "rt_D4_sellado", "rt_prueba", "params")   # RONDA 22 (m-11): lo que escribe un banco (carpetas) y bucle.lock


def montajes_banco(A, T):
    """RONDA 22 (m-11): [(anfitrión, contenedor)] de lo que el banco T (ruta del anfitrión) escribe: sus destinos, params/ y bucle.lock.
    Los crea en el anfitrión si no existen (las carpetas vacías y el cerrojo, vacío), para que docker no los cree como root."""
    out = []
    for d in ESCRIBE_BANCO:
        p = os.path.join(T, d); os.makedirs(p, exist_ok=True); out.append((p, al_contenedor(A, p)))
    lk = os.path.join(T, "bucle.lock")
    if not os.path.exists(lk):
        open(lk, "a").close()
    out.append((lk, al_contenedor(A, lk)))
    return out


def orden_contenedor(A, env, inner, nombre=None, cpus=True, escribe=()):
    """RONDA 21 (D3′): la orden «docker run» de un banco (o de la prueba previa) en la A6000: la imagen del acta POR SU ID, el usuario y
    las --cpus del acta, el montaje del acta y el entorno `env` (el de las colas, ACTA ya con su ruta de dentro). Sin red propia: la
    de siempre de docker (como la recogida).
    RONDA 22 (m-11): el montaje del acta, EN SÓLO LECTURA; `escribe` = [(anfitrión, contenedor)] lo único en lectura y escritura
    (montajes_banco: lo del banco que corre). Sin `escribe` (la prueba previa), todo en sólo lectura."""
    F = AC.fase8(A, "a6000"); h, c = montaje(A)
    o = ["docker", "run", "--rm"] + (["--name", nombre] if nombre else []) + ["--user", F.get("usuario") or "%d:%d" % (os.getuid(), os.getgid())]
    if cpus:
        o += ["--cpus", str(F.get("cpus") or 2)]
    o += ["-v", "%s:%s:ro" % (h, c)]
    for x, y in escribe:                                              # RONDA 22 (m-11): encima, sólo lo que escribe el banco
        o += ["-v", "%s:%s" % (x, y)]
    for k in sorted(env):
        if k != "CERROJO_FD":
            o += ["-e", "%s=%s" % (k, env[k])]
    return o + [(F.get("imagen") or {}).get("id") or IMAGEN, "bash", "-c", inner]


def imagen_del_acta(A):
    """RONDA 21: [motivo] vacío si la imagen del acta (por su ID) está en esta máquina con ese ID."""
    i = (AC.fase8(A, "a6000").get("imagen") or {}).get("id")
    if not i:
        return ["el acta no dice la imagen del banco de la A6000 por su ID (fase8_maquinas)"]
    try:
        o = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", i], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ["no se puede mirar la imagen %s (%s)" % (i[:19], e)]
    if o.returncode != 0 or o.stdout.strip() != i:
        return ["la imagen %s… del acta no está en esta máquina con ese ID (%s)" % (i[:19], (o.stdout + o.stderr).strip()[:120])]
    return []


def banco(m, k):
    return os.path.join(raiz(m), ("rvg_%d" if m == "gpuedge" else "rva_%d") % k)


def destino(T, dest):
    return os.path.join(T, SUB[dest]) if SUB[dest] else T


class Bucle:
    def __init__(self, a):
        self.a = a; self.m = a.maquina; self.G = os.path.join(raiz(self.m), "rv_guiones")
        self.log_f = os.path.join(raiz(self.m), "bucle_%s_%s.log" % (self.m, a.etiqueta))
        self.forz_lote = set(a.prueba_lote_repetido or []); self.forz_sen = set(a.prueba_senal or [])
        self.forz_doble = {t: 2 for t in (getattr(a, "prueba_senal_doble", None) or [])}   # RONDA 7: lote y repetición
        self.contenedores = set()   # A6000: nombres de los contenedores que lanza ESTE bucle (limpia)
        self.procs = []             # RONDA 3, gpuedge: los Popen de cola_rt.sh de ESTE bucle (cada uno, su grupo)
        self.curso = None           # RONDA 4: (lote, {(trial_id, banco, destino)}) del lote en curso (aparta_cortado)
        os.makedirs(os.path.join(self.G, "colas"), exist_ok=True)

    def log(self, **kw):
        kw = dict(hora=time.strftime("%F %T %Z"), **kw)
        with open(self.log_f, "a") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")
        print(json.dumps(kw, ensure_ascii=False), flush=True)

    def lee_lote(self, nom):
        f = AC.fichero_lote(self.acta["A"], self.G, nom) if getattr(self, "acta", None) else os.path.join(self.G, "lotes", nom + ".txt")
        return [tuple(l.split()) for l in open(f) if l.strip() and not l.startswith("#")]   # RONDA 8: o los generados

    # ---------------------------------------------------------------- lanzar y esperar
    def corre(self, trabajos, n, et, fijos=None):
        # RONDA 19 (D3): por ensayo, no por posición (las cuatro políticas de un ensayo, en el mismo banco). Lo fijado ({trabajo:
        # banco}: lo ya guardado o lo que se repite) llega en self.fijos_d3, que pone lote() antes de cada llamada (así la firma
        # corre(trabajos, n, et) de siempre no cambia).
        fijos = fijos if fijos is not None else getattr(self, "fijos_d3", None)
        try:
            bd = bancos_por_ensayo(trabajos, n, fijos)
        except ValueError as e:
            self.log(evento="PARA", motivo="D3: %s (las cuatro políticas de un ensayo van al mismo banco)" % e, etiqueta=et)
            self.no_matar = True; sys.exit(7)
        colas = [[t for t in trabajos if bd[t[0]] == k] for k in range(1, n + 1)]; procs = []; asig = {}
        for k, q in enumerate(colas, 1):
            if not q:
                continue
            J = os.path.join(self.G, "colas", "%s_b%d.txt" % (et, k))
            open(J, "w").write("".join(" ".join(t) + "\n" for t in q))
            T = banco(self.m, k)
            os.makedirs(os.path.join(destino(T, "abierto"), "corridas"), exist_ok=True)
            for t in q:
                asig[t[0]] = (k, t[3])
                if getattr(self, "curso", None) is not None:          # RONDA 4: lo del lote en curso, por si se corta
                    self.curso[1].add((t[0], k, t[3]))
            if self.m == "gpuedge":
                out = open(os.path.join(destino(T, "abierto"), "corridas", "cola_%s.log" % et), "w")
                fd = self._cerrojos[k].fileno()                       # RONDA 6 (G5): el cerrojo del banco, abierto, a la cola
                p = subprocess.Popen(["nice", "-n", "10", "bash", os.path.join(T, "cola_rt.sh"), J], cwd=T, stdout=out,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                                     env=dict(self.acta["env"], CERROJO_FD=str(fd)), pass_fds=(fd,))   # RONDA 6: entorno del acta
                self.procs.append(p)
            else:
                # RONDA 21 (D3′): el banco en SU contenedor (imagen del acta por su ID, montaje en la ruta de gpuedge, entorno del acta)
                A_ = self.acta["A"]; Tc = al_contenedor(A_, T); Jc = al_contenedor(A_, J)
                inner = "nice -n 10 bash %s/cola_rt.sh %s > %s/rt/corridas/cola_%s.log 2>&1" % (Tc, Jc, Tc, et)
                self.contenedores.add("rva_%s_%d" % (et, k))
                p = subprocess.Popen(orden_contenedor(A_, self.acta["env_contenedor"], inner, nombre="rva_%s_%d" % (et, k),
                                                      escribe=montajes_banco(A_, T)),             # RONDA 22 (m-11)
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            procs.append(p)
            if k < n:
                time.sleep(self.a.esc)
        for p in procs:
            p.wait()
        malas = [p.args[-1] for p in procs if p.returncode == 3]     # RONDA 6: una cola que no arrancó (BANCO OCUPADO / ACTA)
        if self.m != "gpuedge" and any(p.returncode in (125, 126, 127) for p in procs):   # RONDA 21: el contenedor no arrancó
            self.log(evento="PARA", motivo="un contenedor de banco no arrancó (docker rc 125–127: imagen, montaje o usuario)",
                     rc=[p.returncode for p in procs])
            self.no_matar = True; sys.exit(7)
        if malas:
            self.log(evento="PARA", motivo="una cola no arrancó (BANCO OCUPADO o ACTA NO CASA: ver su cola_*.log)", colas=malas)
            self.no_matar = True; sys.exit(7)
        return asig

    # ---------------------------------------------------------------- guarda (ciega al desenlace)
    def salud(self, nombre, k, dest):
        R = destino(banco(self.m, k), dest); C = os.path.join(R, "corridas"); L = os.path.join(R, "log")
        arr = os.path.join(C, nombre + ".arranque.txt")
        if os.path.exists(arr):
            txt = open(arr, errors="replace").read()
            if "SHA DISTINTO" in txt or "NO ES B1" in txt:
                return dict(trial_id=nombre, senal_sistema="SHA_B1", hz_ctl=None, sinc_ok=None)
            if "NO ES EL LASER V2" in txt:
                return dict(trial_id=nombre, senal_sistema="LASER_V2", hz_ctl=None, sinc_ok=None, laser_v2_ok=False)
            # RONDA 3 (REVISION_FINALES §3.1): el congelado no casa → error de configuración (PARA), no «sin salida»
            if "CONGELADO NO CASA" in txt:
                return dict(trial_id=nombre, senal_sistema="CONGELADO", hz_ctl=None, sinc_ok=None)
        if os.path.exists(os.path.join(C, nombre + ".repetido.txt")):    # RONDA 7 (R1): ya estaba guardado en otro banco
            return dict(trial_id=nombre, senal_sistema="REPETIDO", hz_ctl=None, sinc_ok=None)
        if os.path.exists(os.path.join(C, nombre + ".sello_mal.txt")):   # RONDA 6 (G2): la cola vio un .jsonl de otro congelado
            return dict(trial_id=nombre, senal_sistema="SELLO", hz_ctl=None, sinc_ok=None, sello="sello_mal")
        f = os.path.join(C, nombre + ".jsonl")
        if not os.path.exists(f) or os.path.getsize(f) == 0:
            return dict(trial_id=nombre, senal_sistema="sin salida", hz_ctl=None, sinc_ok=None)
        ac = getattr(self, "acta", None)                              # RONDA 6 (G2): sólo cuenta lo de ESTE congelado y ESTA acta
        if ac is not None:
            fs = os.path.join(C, nombre + ".sello")
            if not os.path.exists(fs) or open(fs).read().strip() != AC.sello(ac["A"], ac["cong_sha"], nombre):   # RONDA 7
                return dict(trial_id=nombre, senal_sistema="SELLO", hz_ctl=None, sinc_ok=None, sello="distinto o sin sello")
        S = salud_rt.salud(C, L, nombre)
        return S[0] if S else dict(trial_id=nombre, senal_sistema="sin registro", hz_ctl=None, sinc_ok=None)

    def guarda(self, asig, lote, intento):
        porb = {}; S = {}
        for nombre, (k, dest) in asig.items():
            s = self.salud(nombre, k, dest)
            if nombre in self.forz_sen and not s.get("senal_sistema"):
                s["senal_sistema"] = "PRUEBA (forzada)"; self.forz_sen.discard(nombre)
            if getattr(self, "forz_doble", {}).get(nombre) and not s.get("senal_sistema"):     # RONDA 7: también en la repetición
                s["senal_sistema"] = "PRUEBA (forzada) doble"; self.forz_doble[nombre] -= 1
            S[nombre] = s; porb.setdefault(k, []).append(s)
            if s.get("senal_sistema") and dest != "abierto":     # el motivo de un cerrado, dentro de su carpeta
                with open(os.path.join(destino(banco(self.m, k), dest), "senales.jsonl"), "a") as f:
                    f.write(json.dumps(dict(lote=lote, intento=intento, **s), ensure_ascii=False) + "\n")
        hz = [s["hz_ctl"] for s in S.values() if s.get("hz_ctl")]
        medb = {k: (statistics.median([s["hz_ctl"] for s in v if s.get("hz_ctl")]) if any(s.get("hz_ctl") for s in v) else None)
                for k, v in porb.items()}
        med = statistics.median(hz) if hz else None
        # RONDA 5 (G-B): None en un episodio que debía sincronizar (salud_rt «sinc_debia») también es fallo
        n = len(S); sinc = sum(1 for s in S.values() if s.get("sinc_ok") is False or
                               (s.get("sinc_ok") is None and s.get("sinc_debia")))
        sen = sorted(t for t, s in S.items() if s.get("senal_sistema"))
        sha_mal = [t for t, s in S.items() if s.get("senal_sistema") == "SHA_B1"]
        laser_mal = sorted(t for t, s in S.items() if s.get("laser_v2_ok") is False)
        laser_ok = sum(1 for s in S.values() if s.get("laser_v2_ok") is True)
        # RUNTIME v2 (26-nov): un episodio que no cruza no trae llegadas de cmd_vel_nav (ritmo None) sin que el banco
        # vaya mal. El ritmo se exige en los bancos con algún episodio que cruza; un cruce sin ritmo sigue siendo un
        # banco sin medida (= no pasa), como en la recogida. Un lote sin ningún cruce no tiene ritmo que medir.
        con_cruce = {k for k, v in porb.items() if any(s.get("cruza") for s in v)}
        medb_c = {k: v for k, v in medb.items() if k in con_cruce or v is not None}
        ok_r = (med is None and not con_cruce) or (med is not None and med >= UMBRAL_HZ and
                                                   all(v is not None and v >= UMBRAL_HZ for v in medb_c.values()))
        ok_s = sinc <= MAX_SINC * n
        ok_e = not (len(sen) > MAX_SENAL * n and len(sen) >= 2)
        forz = lote in self.forz_lote and intento == 1
        motivos = {t: S[t]["senal_sistema"] for t in sen if asig[t][1] == "abierto"}
        r = dict(lote=lote, intento=intento, bancos=len(porb), ensayos=n, hz_mediana=round(med, 2) if med else None,
                 hz_min_banco=round(min(v for v in medb.values() if v), 2) if any(medb.values()) else None,
                 sinc_fallida=sinc, senales=len(sen), senales_ids=sen, motivos_abiertos=motivos,
                 n_setting_pose=dict(sorted(((str(x), sum(1 for s in S.values() if s.get("n_setting_pose") == x))
                                             for x in {s.get("n_setting_pose") for s in S.values()}), key=lambda z: z[0])),
                 pasa=bool(ok_r and ok_s and ok_e and not forz), forzada=forz, sha_b1_mal=sha_mal,
                 ok_ritmo=bool(ok_r), ok_sinc=bool(ok_s), ok_senal=bool(ok_e),                          # RONDA 8
                 bancos_con_cruce=sorted(con_cruce), bancos_sin_ritmo=sorted(k for k, v in medb.items() if v is None),
                 n_setting_pose_mal=sorted(t for t, s in S.items() if s.get("n_setting_pose") is not None and
                                           s.get("n_setting_pose") != s.get("n_setting_pose_esperado")),
                 laser_v2_ok=laser_ok, laser_v2_mal=laser_mal,
                 congelado_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "CONGELADO"),
                 sello_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "SELLO"),          # RONDA 7
                 repetido_mal=sorted(t for t, s in S.items() if s.get("senal_sistema") == "REPETIDO"))
        return r, S

    # ---------------------------------------------------------------- mover sin abrir
    def mueve(self, nombre, k, dest, et):
        R = destino(banco(self.m, k), dest); Z = os.path.join(R, "sustituidos", et)
        for sub, pats in (("corridas", (nombre + ".jsonl", nombre + ".txt", nombre + ".arranque.txt", nombre + ".trazas",
                                        nombre + ".sello", nombre + ".sello_mal.txt", nombre + ".repetido.txt")),
                          ("log", (nombre,)), ("ros_log", (nombre,))):
            for p in pats:
                src = os.path.join(R, sub, p)
                if os.path.exists(src):
                    Zd = Z                                            # RONDA 22 (m-f): nunca se pisa lo ya sustituido
                    while os.path.lexists(os.path.join(Zd, sub, p)):
                        Zd = "%s_%s" % (Z, time.strftime("%Y%m%d_%H%M%S")) if Zd == Z else Zd + "x"
                    os.makedirs(os.path.join(Zd, sub), exist_ok=True); shutil.move(src, os.path.join(Zd, sub, p))

    # ---------------------------------------------------------------- un lote entero
    def lote(self, nom, n):
        vv = [v for v in self.vivos_de_bancos(range(1, n + 1)) if "ros2_daemon" not in v.get("cmd", "") and "ros2-daemon" not in v.get("cmd", "")]
        if vv:                                                        # RONDA 6 (G5): también antes de CADA lote
            self.log(evento="PARA", motivo="procesos vivos de los bancos antes del lote (otro proceso sobre el banco): no se mata nada",
                     lote=nom, vivos=vv)
            self.no_matar = True; sys.exit(7)
        trabajos = self.lee_lote(nom); intento = 1
        hechos = self.ya_guardados(nom, trabajos)                       # RONDA 7 (R1): «ya hecho» por trial_id GLOBAL
        fijos = {t: kd[0] for t, kd in hechos.items()}                  # RONDA 19 (D3): lo guardado fija el banco de su ensayo
        if hechos:
            self.log(evento="ya_guardados", lote=nom, n=len(hechos),
                     por_banco={"%d/%s" % kd: sum(1 for v in hechos.values() if v == kd) for kd in sorted(set(hechos.values()))})
            trabajos = [t for t in trabajos if t[0] not in hechos]
        if not trabajos:
            self.marca_guardados(nom, {})
            return n
        self.curso = (nom, set())                                       # RONDA 4: lote en curso
        while True:
            et = "%s_i%d" % (nom, intento)
            self.log(evento="lanza", lote=nom, intento=intento, bancos=n, ensayos=len(trabajos))
            self.fijos_d3 = fijos                                           # RONDA 19 (D3): también con la mitad de bancos
            asig = self.corre(trabajos, n, et)
            r, S = self.guarda(asig, nom, intento); self.log(evento="guarda", **r)
            if r["sha_b1_mal"]:
                self.log(evento="PARA", motivo="sha de B1 distinto en el arranque", ids=r["sha_b1_mal"]); sys.exit(3)
            if r["laser_v2_mal"]:
                self.log(evento="PARA", motivo="láser no es el v2 (sim2d o ajuste con sesgo)", ids=r["laser_v2_mal"]); sys.exit(5)
            if r["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r["congelado_mal"]); sys.exit(6)
            if r.get("sello_mal"):                                          # RONDA 7: motivo propio
                self.log(evento="PARA", motivo=MOTIVO_SELLO, ids=r["sello_mal"]); sys.exit(6)
            if r.get("repetido_mal"):
                self.log(evento="PARA", motivo=MOTIVO_REPETIDO, ids=r["repetido_mal"]); sys.exit(6)
            if r["pasa"]:
                break
            for t, (k, dest) in asig.items():
                self.mueve(t, k, dest, et)
            self.log(evento="lote_sustituido", lote=nom, intento=intento, a="sustituidos/" + et)
            if n == 1:
                self.log(evento="PARA", motivo="la guarda no pasa ni con 1 banco", lote=nom); sys.exit(4)
            n = max(1, n // 2); intento += 1
        if r["senales_ids"]:
            rep = [t for t in trabajos if t[0] in r["senales_ids"]]; et = "%s_r" % nom
            for t in rep:
                k, dest = asig[t[0]]; self.mueve(t[0], k, dest, et)
            self.log(evento="repite_senales", lote=nom, ensayos=len(rep))
            self.fijos_d3 = {t[0]: asig[t[0]][0] for t in rep}              # RONDA 19 (D3): al banco donde corrió
            asig2 = self.corre(rep, n, et)
            r2, S2 = self.guarda(asig2, nom, "repeticion"); self.log(evento="guarda_repeticion", **r2)
            if r2["sha_b1_mal"]:
                self.log(evento="PARA", motivo="sha de B1 distinto en el arranque", ids=r2["sha_b1_mal"]); sys.exit(3)
            if r2["laser_v2_mal"]:
                self.log(evento="PARA", motivo="láser no es el v2 (sim2d o ajuste con sesgo)", ids=r2["laser_v2_mal"]); sys.exit(5)
            if r2["congelado_mal"]:
                self.log(evento="PARA", motivo=MOTIVO_CONGELADO, ids=r2["congelado_mal"]); sys.exit(6)
            if r2.get("sello_mal"):                                         # RONDA 7
                self.log(evento="PARA", motivo=MOTIVO_SELLO, ids=r2["sello_mal"]); sys.exit(6)
            if r2.get("repetido_mal"):
                self.log(evento="PARA", motivo=MOTIVO_REPETIDO, ids=r2["repetido_mal"]); sys.exit(6)
            if not (r2.get("ok_ritmo") and r2.get("ok_sinc")):         # RONDA 8 (menor 1): la repetición, con guarda
                self.log(evento="PARA", motivo="la repetición de los ensayos con señal no pasa la guarda (ritmo o sincronía): "
                         "no se guarda ni se cuenta nada del lote; se aparta entero", lote=nom,
                         hz_mediana=r2.get("hz_mediana"), sinc_fallida=r2.get("sinc_fallida")); sys.exit(4)
            for t in r2["senales_ids"]:
                k, dest = asig2[t]; R = destino(banco(self.m, k), dest)
                with open(os.path.join(R, "excluidos_sistema.txt"), "a") as f:   # RONDA 7: con el motivo (la señal)
                    f.write("%s\t%s\n" % (t, " ".join(str(S2[t].get("senal_sistema") or "").split())))
            self.log(evento="excluidos_sistema", lote=nom, n=len(r2["senales_ids"]), ids=r2["senales_ids"])
        fin = dict(asig); fin.update(asig2 if r["senales_ids"] else {})   # RONDA 4: lo que pasó la guarda
        self.marca_guardados(nom, fin)
        return n

    def toma_cerrojos(self):
        """RONDA 5 (REVISION_RONDA4 §1.3, G-C): flock NO bloqueante sobre <raíz>/bucle_<máquina>.lock y <banco>/bucle.lock
        de cada banco que va a usar. Se quedan tomados mientras viva el proceso (los hijos no heredan el descriptor:
        close_fds). Si alguno está tomado: suelta los suyos y devuelve pasa = False con quién lo tiene."""
        import fcntl
        self._cerrojos = []; tomados = []
        rutas = [os.path.join(raiz(self.m), "bucle_%s.lock" % self.m)] + \
            ([os.path.join(banco(self.m, k), "bucle.lock") for k in range(1, self.a.bancos + 1)] if self.m == "gpuedge" else [])
        # RONDA 21 (D3′): en la A6000 el cerrojo de cada banco lo toma su cola DENTRO del contenedor (el mismo bucle.lock, por el
        # montaje): si el bucle del anfitrión lo tuviera, la cola diría «BANCO OCUPADO»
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

    def ya_guardados(self, nom, trabajos):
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
                bien = os.path.exists(os.path.join(C, nombre + ".jsonl")) and ac is not None and os.path.exists(fs) and \
                    open(fs).read().strip() == AC.sello(ac["A"], ac["cong_sha"], nombre)
                if not bien:
                    self.log(evento="PARA", motivo=MOTIVO_SELLO + " (ya guardado en el banco %d sin su .jsonl o con otro sello)" % k,
                             lote=nom, ids=[nombre]); sys.exit(6)
                out[nombre] = (k, dest)
        return out

    def marca_guardados(self, nom, fin):
        """RONDA 4 (REVISION_RONDA3 §2.4): cada ensayo del lote que pasó la guarda (y, si hizo falta, su repetición) se
        apunta en <destino>/guardados.txt, «trial_id lote», DENTRO de su carpeta: el de un cerrado no sale de la suya.
        Sólo lo que está ahí entra en un recuento (analiza_runtime.py lo exige). Los excluidos (cat. 10) también pasaron
        por la guarda: se apuntan, y excluidos_sistema.txt sigue diciendo que no cuentan."""
        por = {}
        for t, (k, dest) in fin.items():
            por.setdefault((k, dest), []).append(t)
        ya = 0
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
            hay = {l.split()[0] for l in open(g) if l.strip()} if os.path.exists(g) else set()
            nuevos = [t for t in sorted(ts) if t not in hay]; ya += len(ts) - len(nuevos)
            with open(g, "a") as f:
                f.write("".join("%s %s\n" % (t, nom) for t in nuevos))
        self.log(evento="guardados", lote=nom, n=len(fin), ya_estaban=ya,
                 por_banco={"%d/%s" % kd: len(v) for kd, v in sorted(por.items())})
        self.curso = None

    def barre_huerfanos(self):
        """RONDA 4 (REVISION_RONDA3 §2.4): antes del primer lote, todo <destino>/corridas/<trial_id>.jsonl que no esté en
        <destino>/guardados.txt —resto de un lote cortado o de un bucle muerto sin limpia— se aparta SIN ABRIRLO (mueve) a
        sustituidos/huerfanos_<etiqueta>_<hora>/. En los tres destinos de todos los bancos de la máquina. Al registro
        abierto van los trial_id de los abiertos y, de los cerrados, sólo cuántos."""
        et = "huerfanos_%s_%s" % (self.a.etiqueta, time.strftime("%Y%m%d_%H%M%S"))
        techo = dict(gpuedge=4, a6000=8)[self.m]; res = {}
        # RONDA 5 (G-C): de un banco con procesos vivos no se aparta nada (sus .jsonl los puede estar escribiendo otro)
        vivos = self.vivos_de_bancos(range(1, techo + 1)); ocupados = {b for v in vivos for b in v.get("bancos", [])}
        for k in range(1, techo + 1):
            T = banco(self.m, k)
            if not os.path.isdir(T):
                continue
            if ("rvg_%d" % k) in ocupados or (self.m != "gpuedge" and vivos):
                res["%d" % k] = "NO SE BARRE: procesos vivos del banco"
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

    def prueba_carga_sola(self):
        """RONDA 9 (X1): antes de extraer nada de D4, que cada política del congelado cargue y decida (prueba_carga.py con
        el PY_RT y el entorno del acta, sin listas). En la A6000 no se hace aquí (sin probar allí): lo dice."""
        if self.m != "gpuedge":                                   # RONDA 21: en la A6000 no se genera nada (no se llega aquí)
            return dict(pasa=False, motivo="la A6000 no genera listas: importa el paquete de gpuedge (D3′)")
        V = AC.valores(self.acta["A"]); RT, PY = V.get("RT"), V.get("PY_RT")
        if not (PY and os.access(PY, os.X_OK)):
            return dict(pasa=False, motivo="PY_RT del acta %r no es un python ejecutable" % PY)
        c = [PY, os.path.join(RT, "prueba_carga.py"), os.path.join(RT, "congelado.json"), "--acta", self.acta["A"]["_ruta"],
             "--acta-sha", self.acta["A"]["_sha"]]
        try:
            o = subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900, env=self.acta["env"])
        except subprocess.TimeoutExpired:
            return dict(pasa=False, motivo="prueba_carga.py no acabó en 900 s")
        filas = []
        for l in o.stdout.splitlines():
            try:
                filas.append(json.loads(l))
            except ValueError:
                pass
        cargan = sorted(f["politica"] for f in filas if f.get("carga"))
        pols = AC.politicas_del_diseno(self.acta["A"])
        return dict(pasa=bool(o.returncode == 0 and set(pols) <= set(cargan)), politicas=pols, cargan=cargan, rc=o.returncode,
                    error=None if o.returncode == 0 else (o.stderr or "")[-400:])

    def prueba_previa(self):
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
            V = AC.valores(self.acta["A"])                               # RONDA 6: RT y PY_RT del ACTA, sin caída a python3
            RT, PY = V.get("RT"), V.get("PY_RT")
            if not (PY and os.access(PY, os.X_OK)):
                return dict(pasa=False, rt=RT, py_rt=PY, clases=[], politicas_de_los_lotes=[], cargan=[], carga=[], rc_carga=None,
                            congelado_no_casa={"PY_RT": "PY_RT del acta %r no es un python ejecutable" % PY}, error_carga=None)
            run = lambda c: subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900,
                                           env=self.acta["env"])         # RONDA 6: el entorno del acta, como las colas
        else:
            # RONDA 21 (D3′): dentro de un contenedor de la imagen del acta, con el montaje y el entorno del acta (RT y PY_RT del acta
            # valen tal cual dentro); sin caída a python3
            import shlex
            V = AC.valores(self.acta["A"]); RT, PY = V.get("RT"), V.get("PY_RT"); A_ = self.acta["A"]
            run = lambda c: subprocess.run(orden_contenedor(A_, self.acta["env_contenedor"], " ".join(shlex.quote(x) for x in c)),
                                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
        man = os.path.join(RT, "congelado.json"); malos = {}
        # RONDA 4 (REVISION_RONDA3 §2.1, §3.7): con CADA banco que va a correr y con rv_guiones, como corre_rt.sh; el
        # bucle tiene que correr desde la carpeta del congelado; un TimeoutExpired es un PARA registrado (rc 124).
        RB = A if self.m == "gpuedge" else al_contenedor(self.acta["A"], A)                      # RONDA 21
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
        ruta_acta = self.acta["A"]["_ruta"] if self.m == "gpuedge" else al_contenedor(self.acta["A"], self.acta["A"]["_ruta"])
        for pref, nombre in sorted(clases.items()):
            for Bk in BB:
                o = run_t(["python3", os.path.join(RT, "politica_de_trabajo.py"), nombre, man, Bk, GG,
                           ruta_acta, self.acta["A"]["_sha"]])                     # RONDA 6: con el acta (RONDA 21: su ruta de dentro)
                if o.returncode != 0:
                    malos["%s@%s" % (pref, os.path.basename(Bk))] = (o.stdout + o.stderr).strip()[-400:]
        o = run_t([PY, os.path.join(RT, "prueba_carga.py"), man, "--acta", ruta_acta, "--acta-sha", self.acta["A"]["_sha"]])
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
        """ros2-daemon y restos de los bancos de esta máquina (por PID, filtrando por BANCO_ID); nunca pkill -f.
        A6000 (ARREGLOS FINALES 26-nov, REVISION_RUNTIME_V2 §5): los bancos corren en contenedores «rva_<cola>_<k>»
        con --rm; los que lanzó ESTE bucle y sigan vivos (el bucle se cortó a mitad) se paran por nombre con docker
        stop, y con ellos todo lo que corre dentro (simulador, Nav2, ros2-daemon). Los de otros bucles no se tocan."""
        if self.m != "gpuedge":
            ps = lambda: subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()
            parar = sorted(c for c in ps() if c in self.contenedores)
            for c in parar:
                subprocess.run(["docker", "stop", "-t", "10", c], capture_output=True, text=True)
            quedan = sorted(c for c in ps() if c in self.contenedores)
            cortado = self.aparta_cortado()                           # RONDA 4: lo del lote a medias, aparte
            self.log(evento="limpieza", maquina=self.m, contenedores_parados=parar, contenedores_vivos=quedan,
                     cortado=cortado)
            return
        colas = self.para_colas()                                     # RONDA 3: primero las colas de este bucle
        cortado = self.aparta_cortado()                               # RONDA 4: lo del lote a medias, aparte
        # RONDA 6: un PARA por procesos AJENOS (antes de un lote, o una cola que no arrancó) no los mata
        out = [] if getattr(self, "no_matar", False) else \
            subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "ros2|sim2d|nav2|scan_latido"], capture_output=True, text=True).stdout.split()
        muertos = []
        for p in out:
            try:
                env = open("/proc/%s/environ" % p, "rb").read().split(b"\0")
            except OSError:
                continue
            bid = [e for e in env if e.startswith(b"BANCO_ID=rvg_")]
            if bid and int(p) not in (943642, 943644):
                cmd = open("/proc/%s/cmdline" % p, "rb").read().replace(b"\0", b" ")[:120].decode(errors="replace")
                try:
                    pg = os.getpgid(int(p))                           # RONDA 4: ¿era de un grupo de las colas?
                    os.kill(int(p), 2); muertos.append((int(p), bid[0].decode(), cmd, pg))
                except OSError:
                    pass
        fuera = [m[0] for m in muertos if m[3] not in colas["grupos_SIGTERM"]]
        self.log(evento="limpieza", colas=colas, kill_INT=muertos, fuera_de_los_grupos=fuera, cortado=cortado)


def prepara_acta(a):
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
    if A["tipo"] == "evaluacion" and (a.prueba_lote_repetido or a.prueba_senal or getattr(a, "prueba_senal_doble", None)):
        para("con un acta de evaluación no valen --prueba-senal, --prueba-senal-doble ni --prueba-lote-repetido", 2)
    if (A["tipo"] == "prueba") != bool(getattr(a, "es_prueba", False)):            # RONDA 7 (menor 1)
        para("un acta de tipo «prueba» sólo con --es-prueba (y --es-prueba sólo con un acta de prueba); ésta es de %s" % A["tipo"], 2)
    try:
        if not AC.generado(A):                                        # RONDA 8: el generado se comprueba tras generarlo
            AC.conjunto(A)                                            # RONDA 7: el acta dice qué se cuenta
    except AC.Rechazo as e:
        para("acta: %s" % e, 6)
    V = AC.valores(A)
    fuera = ["%s=%r y el acta dice %r" % (k, os.environ[k], V.get(k)) for k in AC.DE_EXPERIMENTO if k in os.environ and os.environ[k] != V.get(k)]
    fuera += ["%s=%r puesto y el acta lo quiere sin poner" % (k, os.environ[k]) for k in AC.SIN_PONER_EXPERIMENTO if k in os.environ]
    if fuera:
        para("el entorno del bucle no es el del acta: %s" % "; ".join(fuera), 6)
    aqui = os.path.dirname(os.path.abspath(__file__))
    RTm = V.get("RT") if a.maquina == "gpuedge" else al_anfitrion(A, V.get("RT"))   # RONDA 21: en la A6000, la RT en el anfitrión
    if os.path.realpath(aqui) != os.path.realpath(RTm or ""):
        para("bucle_rt.py corre desde %s y el acta dice RT=%s%s" % (aqui, V.get("RT"), "" if RTm == V.get("RT") else " (%s aquí)" % RTm), 6)
    G = os.path.join(raiz(a.maquina), "rv_guiones")
    if os.path.realpath(G) != os.path.realpath(AC.ab(A, A["guiones"])):
        para("los guiones %s no son los del acta %s" % (G, A["guiones"]), 6)
    bs = {os.path.realpath(AC.ab(A, x)) for x in A.get("bancos") or []}
    fuera_b = [banco(a.maquina, k) for k in range(1, a.bancos + 1) if os.path.realpath(banco(a.maquina, k)) not in bs]
    if fuera_b:                                                       # RONDA 21: también en la A6000
        para("bancos que no están en el acta: %s" % fuera_b, 6)
    if a.maquina != "gpuedge":                                        # RONDA 22 (m-6): el python del anfitrión, el del acta
        mp = AC.comprueba_python_anfitrion(A, a.maquina)
        if mp:
            para("A6000: %s" % "; ".join(mp), 6)
    if a.maquina != "gpuedge":                                        # RONDA 21 (D3′): la imagen del acta, por su ID
        mi = imagen_del_acta(A)
        if mi:
            para("A6000: %s" % "; ".join(mi), 6)
        if AC.generado(A) and not AC.importado(A):
            para("A6000: el conjunto de D4 se IMPORTA de gpuedge (D3′): falta el paquete (EXPORTADO.json) en %s o está GENERADO.json "
                 "(aquí no se generan listas ni se abre D4)" % AC.dir_gen(A), 6)
    # RONDA 9 (REVISION_RONDA8 X1): el congelado ANTES de nada que toque D4, y entero (rt/acta.comprueba_congelado)
    cong = os.path.join(RTm or "", "congelado.json")
    if not os.path.isfile(cong):
        para("no existe el congelado %s" % cong, 6)
    try:
        M = json.load(open(cong))
    except ValueError as e:
        para("el congelado %s no se lee (%s)" % (cong, e), 6)
    if (M.get("acta") or {}).get("sha256") != A["_sha"]:
        para("el congelado %s se escribió con el acta %s, no con la tecleada %s" % (cong, str((M.get("acta") or {}).get("sha256"))[:16], A["_sha"][:16]), 6)
    # RONDA 21: en la A6000 el congelado entero se comprueba DENTRO del contenedor (la prueba previa: politica_de_trabajo), donde
    # sus rutas absolutas (/opt/ros…, /home/ros/summit_sim2d_v2…) son las de gpuedge; aquí, su sha y que es de esta acta
    mc = AC.comprueba_congelado(A, M, os.path.dirname(os.path.abspath(cong))) if a.maquina == "gpuedge" else []
    if mc:
        para("el congelado %s no es el del acta: %s" % (cong, "; ".join(mc[:3])), 6)
    cs = hashlib.sha256(open(cong, "rb").read()).hexdigest()
    gen = None
    if AC.generado(A):                # RONDA 9 (X1): NO se genera aquí, sino en main, DENTRO del cerrojo y tras la prueba de carga
        gen = dict(pendiente=True, ya_estaban=os.path.exists(os.path.join(AC.dir_gen(A), "GENERADO.json")) or AC.importado(A),
                   importado=AC.importado(A))                         # RONDA 21: en la A6000, el paquete importado
        if gen["ya_estaban"]:
            resuelve_lotes(a, A, G, lambda m, rc, **kw: para(m + aviso_generado(A), rc, **kw))
    else:
        if a.lotes == ["D4"]:
            para("--lotes D4 sólo con un acta de D4 generado", 6)
        resuelve_lotes(a, A, G, para)
    for k in ("HOLGURA_ZONA", "MUNDO_B1"):
        if V.get(k) is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = V[k] if a.maquina == "gpuedge" or k != "MUNDO_B1" else al_anfitrion(A, V[k])   # RONDA 21
    env = AC.entorno_para_hijos(A, ACTA=A["_ruta"], ACTA_SHA=A["_sha"], CONGELADO_SHA=cs)
    envc = AC.entorno_para_hijos(A, ACTA=al_contenedor(A, A["_ruta"]), ACTA_SHA=A["_sha"], CONGELADO_SHA=cs) if a.maquina != "gpuedge" else None
    return dict(A=A, cong_sha=cs, generado=gen, env=env, env_contenedor=envc)


def _para(a, motivo, rc, **kw):
    """RONDA 9: un PARA del bucle fuera de prepara_acta (el mismo formato: registro del bucle y salida)."""
    kw = dict(hora=time.strftime("%F %T %Z"), evento="PARA", motivo=motivo, **kw)
    with open(os.path.join(raiz(a.maquina), "bucle_%s_%s.log" % (a.maquina, a.etiqueta)), "a") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")
    print(json.dumps(kw, ensure_ascii=False), flush=True); sys.exit(rc)


def aviso_generado(A):
    """RONDA 9 (REVISION_RONDA8 X1): lo que se añade a un PARA posterior a la generación de las listas de D4: que siguen
    valiendo para ESTA acta y, si hay que rehacerla, la orden exacta para apartarlas (sin borrar nada a mano)."""
    if not AC.generado(A):
        return ""
    g = os.path.join(AC.dir_gen(A), "GENERADO.json")
    if not os.path.exists(g):
        return ""
    V = AC.valores(A); LD = os.path.normpath(os.path.join(V.get("RT") or "", "..", "d4", "lector_d4.py"))
    try:
        de = json.load(open(g)).get("acta_sha256")
    except ValueError:
        de = None
    if de != A["_sha"]:
        return (" · OJO: en %s hay listas de D4 generadas para OTRA acta (%s…): no valen para ésta y no se borran a mano. "
                "Apartarlas es otra apertura de D4 y la decide Adrián: %s -I -B %s retira --acta <el acta de sha %s> --acta-sha %s "
                "--autoriza \"Adrián, <hora>, <motivo>\"%s" % (AC.dir_gen(A), str(de)[:16], V.get("PY_RT"), LD, str(de)[:16], de,
                                                         " --prueba" if A["tipo"] == "prueba" else ""))
    return (" · OJO: las listas de D4 YA ESTÁN GENERADAS para esta acta (GENERADO.json sha %s…, en %s) y el próximo bucle con "
            "ella las reutiliza. Si hay que REHACER el acta, NO se borra %s a mano: es otra apertura de D4 y la decide Adrián. "
            "La orden es: %s -I -B %s retira --acta %s --acta-sha %s --autoriza \"Adrián, <hora>, <motivo>\"%s" % (
                hashlib.sha256(open(g, "rb").read()).hexdigest()[:16], AC.dir_gen(A), AC.GENERADO, V.get("PY_RT"), LD,
                A["_ruta"], A["_sha"], " --prueba" if A["tipo"] == "prueba" else ""))


def resuelve_lotes(a, A, G, para):
    """RONDA 9: los lotes que corre este bucle, del acta o de los generados (--lotes D4 = los de esta máquina), comprobados."""
    if AC.generado(A):
        try:
            AC.conjunto(A)
        except AC.Rechazo as e:
            para("acta: %s" % e, 6)
        mias = sorted(n for n, L in AC.lotes_de(A).items() if L.get("maquina") == a.maquina)
        if a.lotes == ["D4"]:
            a.lotes = mias
        if not a.lotes:
            para("el conjunto generado no tiene lotes de %s" % a.maquina, 6)
    for nom in a.lotes:
        try:
            AC.lote_en_acta(A, G, nom, maquina=a.maquina)              # RONDA 7: y de ESTA máquina
        except AC.Rechazo as e:
            para("lote %s: %s" % (nom, e), 6)


def genera_listas_d4(a, A, V, para):
    """RONDA 8 (REVISION_RONDA7, listas de D4): «lector_d4.py listas» con el PY_RT del acta (plan_lazo usa numpy), si las
    listas no están ya generadas en <runtime>/../rt_D4_sellado. El lector comprueba el acta, la receta, el tar (sha y
    manifiesto), el número de ensayos y el árbol (ancla), escribe listas, lotes y conjunto y lo apunta en su registro.
    De lo que imprime sólo se apunta aquí lo que da: recuentos y sha. Si se niega: PARA 6 con su motivo."""
    G = AC.dir_gen(A)
    if os.path.exists(os.path.join(G, "GENERADO.json")):
        return dict(ya_estaban=True, generado=G)
    LD = os.path.normpath(os.path.join(V.get("RT") or "", "..", "d4", "lector_d4.py")); PY = V.get("PY_RT")
    if not (PY and os.access(PY, os.X_OK)) or not os.path.isfile(LD):
        para("no se pueden generar las listas de D4: falta el lector %s o PY_RT %r no es un python ejecutable" % (LD, PY), 6)
    c = [PY, "-I", "-B", LD, "listas", "--acta", A["_ruta"], "--acta-sha", A["_sha"]] + (["--prueba"] if A["tipo"] == "prueba" else [])
    try:
        o = subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1800, env=AC.entorno_para_hijos(A))
    except subprocess.TimeoutExpired:
        para("lector_d4.py listas no acabó en 1800 s", 6)
    if o.returncode != 0:
        para("lector_d4.py listas se negó (rc %d): %s" % (o.returncode, (o.stdout + o.stderr).strip()[-400:]), 6)
    try:
        r = json.loads(o.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        para("lector_d4.py listas no dio su resumen", 6)
    with open(os.path.join(raiz(a.maquina), "bucle_%s_%s.log" % (a.maquina, a.etiqueta)), "a") as f:
        f.write(json.dumps(dict(hora=time.strftime("%F %T %Z"), evento="listas_d4_generadas", **r), ensure_ascii=False) + "\n")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maquina", choices=("gpuedge", "a6000"), required=True); ap.add_argument("--bancos", type=int, required=True)
    ap.add_argument("--lotes", nargs="+", required=True); ap.add_argument("--etiqueta", required=True)
    ap.add_argument("--esc", type=float, default=15.0)
    ap.add_argument("--prueba-lote-repetido", nargs="*"); ap.add_argument("--prueba-senal", nargs="*")
    ap.add_argument("--acta", required=True); ap.add_argument("--acta-sha", required=True)   # RONDA 6
    ap.add_argument("--es-prueba", action="store_true"); ap.add_argument("--prueba-senal-doble", nargs="*")   # RONDA 7
    a = ap.parse_args()
    techo = dict(gpuedge=4, a6000=8)[a.maquina]
    if not 1 <= a.bancos <= techo:
        sys.exit("bancos fuera de 1..%d" % techo)
    global salud_rt
    # RONDA 6 (REVISION_RONDA5 §4): el ACTA manda (prepara_acta): HOLGURA_ZONA y MUNDO_B1 salen de ella, antes de importar
    # la guarda; el entorno de este bucle no puede traer una variable del experimento con otro valor (G3: PARA, no se tapa).
    acta_ = prepara_acta(a)
    sys.path.insert(1, os.path.join(raiz(a.maquina), "rv_guiones"))   # salud_rc y analiza_v3 de la recogida v2
    import salud_rt as _s
    salud_rt = _s
    b = Bucle(a); b.acta = acta_                                     # RONDA 6
    sha = hashlib.sha256(open(os.path.join(b.G, "params", "A1.yaml"), "rb").read()).hexdigest()
    if sha != B1_SHA:
        b.log(evento="PARA", motivo="sha de B1 distinto al empezar", sha=sha); sys.exit(3)
    for k in range(1, a.bancos + 1):
        if not os.path.exists(os.path.join(banco(a.maquina, k), "cola_rt.sh")):
            sys.exit("falta el banco %s" % banco(a.maquina, k))
    # RONDA 3 (REVISION_FINALES §2.3): kill a secas (SIGTERM) sale por el finally, como Ctrl-C, y limpia corre
    def _corta(sig, _frm):
        signal.signal(signal.SIGTERM, signal.SIG_IGN); signal.signal(signal.SIGINT, signal.SIG_IGN)
        b.log(evento="cortado", senal=sig)
        raise SystemExit(128 + sig)
    signal.signal(signal.SIGTERM, _corta)
    # RONDA 3 (REVISION_FINALES §2.1, §3.1): prueba previa de carga antes del primer lote
    # RONDA 5 (REVISION_RONDA4 §1.3, G-C): un solo bucle por máquina y por banco, y ningún resto vivo de otro. Un PARA aquí
    # no toca nada: sale antes del try/finally, así que ni limpia (que mataría por BANCO_ID lo del otro bucle) ni barre.
    ce = b.toma_cerrojos()
    if not ce["pasa"]:
        b.log(evento="PARA", motivo="cerrojo tomado: hay otro bucle en esta máquina o sobre estos bancos", **ce); sys.exit(7)
    vv = b.vivos_de_bancos(range(1, a.bancos + 1))
    if vv:
        b.log(evento="PARA", motivo="procesos vivos de los bancos (otro bucle o colas de un bucle muerto con kill -9)", vivos=vv)
        sys.exit(7)
    b.log(evento="cerrojo", **ce)
    gen = acta_.get("generado") or {}
    if gen.get("pendiente") and not gen.get("ya_estaban") and a.maquina != "gpuedge":    # RONDA 21 (D3′): no se llega (prepara_acta)
        b.log(evento="PARA", motivo="A6000: aquí no se generan listas ni se abre D4 (D3′)"); sys.exit(6)
    if gen.get("pendiente") and not gen.get("ya_estaban"):
        # RONDA 9 (REVISION_RONDA8 X1): D4 se extrae AQUÍ, dentro del cerrojo, con el congelado ya comprobado (prepara_acta)
        # y las políticas cargando; si algo para antes, no se ha extraído nada
        pc = b.prueba_carga_sola(); b.log(evento="prueba_carga_antes_de_generar", **pc)
        if not pc["pasa"]:
            b.log(evento="PARA", motivo="prueba de carga antes de generar las listas de D4: alguna política no carga "
                                       "(no se ha extraído nada de D4)", **pc); sys.exit(6)
        pg = lambda m, rc, **kw: _para(a, m + aviso_generado(acta_["A"]), rc, **kw)
        acta_["generado"] = dict(genera_listas_d4(a, acta_["A"], AC.valores(acta_["A"]), pg), dentro_del_cerrojo=True)
        resuelve_lotes(a, acta_["A"], os.path.join(raiz(a.maquina), "rv_guiones"), pg)
    pv = b.prueba_previa(); b.log(evento="prueba_previa", **pv)
    if not pv["pasa"]:
        b.log(evento="PARA", motivo="prueba previa: el congelado no casa o alguna política no carga (ver prueba_previa)"
              + aviso_generado(acta_["A"]))
        sys.exit(6)
    b.barre_huerfanos()                                               # RONDA 4: lo que no pasó la guarda, aparte
    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha,   # RONDA 7: el acta y el congelado
          acta=acta_["A"]["_ruta"], acta_sha256=acta_["A"]["_sha"], acta_tipo=acta_["A"]["tipo"], congelado_sha256=acta_["cong_sha"],
          n_conjunto=len(AC.conjunto(acta_["A"])), conjunto_sha256=AC.sha_conjunto(acta_["A"]), generado=acta_.get("generado"))   # RONDA 8
    n = a.bancos
    try:
        signal.signal(signal.SIGINT, _corta)                          # RONDA 3: Ctrl-C también deja rastro
        for nom in a.lotes:
            n = b.lote(nom, n)
    finally:
        b.limpia()
    b.log(evento="fin", bancos_al_final=n)


if __name__ == "__main__":
    main()
