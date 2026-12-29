#!/usr/bin/env python3
"""Bucle de lotes y cola de repeticiones de la recogida principal con B1 (PLAN_RECOGIDA_FINAL.md §8) · 25-nov-2026.

Corre en el ANFITRIÓN de una máquina (gpuedge o la A6000), sin nice (sólo espera; los bancos llevan su nice), lanzado con
setsid nohup. Por cada lote (pv_guiones/lotes/<LOTE>.txt, una línea por trabajo: NOMBRE CAND LISTA DEST):

  1. reparte los trabajos del lote en turno entre los N bancos (pvg_K en gpuedge, contenedor rva_K en la A6000) y los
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
"""
import argparse, glob, hashlib, json, os, shutil, statistics, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
salud_rc = None          # se importa en main(), después de fijar MUNDO_B1 al mundo del banco 1 de esta máquina

B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
UMBRAL_HZ, MAX_SINC, MAX_SENAL = 19.5, 0.02, 0.02
SUB = {"abierto": "", "sellado": "D4_reserva_sellada", "prueba_ruta": "ruta_prueba"}
IMAGEN = "summit-banco:humble-20261014"


def raiz(m):
    return os.path.expanduser({"gpuedge": "~/summit_sesiones/prep_20261124_ajuste",
                               "a6000": "~/summit_banco_a6/prep_20261124_ajuste"}[m])


def banco(m, k):
    return os.path.join(raiz(m), ("pvg_%d" if m == "gpuedge" else "rva_%d") % k)


def destino(T, dest):
    return os.path.join(T, SUB[dest]) if SUB[dest] else T


class Bucle:
    def __init__(self, a):
        self.a = a; self.m = a.maquina; self.G = os.path.join(raiz(self.m), "pv_guiones")
        self.log_f = os.path.join(raiz(self.m), "bucle_%s_%s.log" % (self.m, a.etiqueta))
        self.forz_lote = set(a.prueba_lote_repetido or []); self.forz_sen = set(a.prueba_senal or [])
        os.makedirs(os.path.join(self.G, "colas"), exist_ok=True)

    def log(self, **kw):
        kw = dict(hora=time.strftime("%F %T %Z"), **kw)
        with open(self.log_f, "a") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")
        print(json.dumps(kw, ensure_ascii=False), flush=True)

    def lee_lote(self, nom):
        return [tuple(l.split()) for l in open(os.path.join(self.G, "lotes", nom + ".txt")) if l.strip() and not l.startswith("#")]

    # ---------------------------------------------------------------- lanzar y esperar
    def corre(self, trabajos, n, et):
        colas = [trabajos[i::n] for i in range(n)]; procs = []; asig = {}
        for k, q in enumerate(colas, 1):
            if not q:
                continue
            J = os.path.join(self.G, "colas", "%s_b%d.txt" % (et, k))
            open(J, "w").write("".join(" ".join(t) + "\n" for t in q))
            T = banco(self.m, k)
            for t in q:
                asig[t[0]] = (k, t[3])
            if self.m == "gpuedge":
                out = open(os.path.join(T, "corridas", "cola_%s.log" % et), "w")
                p = subprocess.Popen(["nice", "-n", "10", "bash", os.path.join(T, "cola_rc.sh"), J], cwd=T, stdout=out,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            else:
                IN = "/tmp/h/summit_sesiones/prep_20261124_ajuste"; u, g = os.getuid(), os.getgid()
                inner = "nice -n 10 bash %s/rva_%d/cola_rc.sh %s/pv_guiones/colas/%s_b%d.txt > %s/rva_%d/corridas/cola_%s.log 2>&1" % (
                    IN, k, IN, et, k, IN, k, et)
                p = subprocess.Popen(["docker", "run", "--rm", "--name", "rva_%s_%d" % (et, k), "--user", "%d:%d" % (u, g),
                                      "-e", "HOME=/tmp/h", "-e", "ROS_LOG_DIR=/tmp/rlog", "--tmpfs", "/tmp/rlog:uid=%d" % u,
                                      "-v", os.path.expanduser("~/summit_banco_a6") + ":/tmp/h/summit_sesiones", "--cpus", "2",
                                      IMAGEN, "bash", "-c", inner],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            procs.append(p)
            if k < n:
                time.sleep(self.a.esc)
        for p in procs:
            p.wait()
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
        f = os.path.join(C, nombre + ".jsonl")
        if not os.path.exists(f) or os.path.getsize(f) == 0:
            return dict(trial_id=nombre, senal_sistema="sin salida", hz_ctl=None, sinc_ok=None)
        S = salud_rc.salud(C, L, nombre)
        return S[0] if S else dict(trial_id=nombre, senal_sistema="sin registro", hz_ctl=None, sinc_ok=None)

    def guarda(self, asig, lote, intento):
        porb = {}; S = {}
        for nombre, (k, dest) in asig.items():
            s = self.salud(nombre, k, dest)
            if nombre in self.forz_sen and not s.get("senal_sistema"):
                s["senal_sistema"] = "PRUEBA (forzada)"; self.forz_sen.discard(nombre)
            S[nombre] = s; porb.setdefault(k, []).append(s)
            if s.get("senal_sistema") and dest != "abierto":     # el motivo de un cerrado, dentro de su carpeta
                with open(os.path.join(destino(banco(self.m, k), dest), "senales.jsonl"), "a") as f:
                    f.write(json.dumps(dict(lote=lote, intento=intento, **s), ensure_ascii=False) + "\n")
        hz = [s["hz_ctl"] for s in S.values() if s.get("hz_ctl")]
        medb = {k: (statistics.median([s["hz_ctl"] for s in v if s.get("hz_ctl")]) if any(s.get("hz_ctl") for s in v) else None)
                for k, v in porb.items()}
        med = statistics.median(hz) if hz else None
        n = len(S); sinc = sum(1 for s in S.values() if s.get("sinc_ok") is False)
        sen = sorted(t for t, s in S.items() if s.get("senal_sistema"))
        sha_mal = [t for t, s in S.items() if s.get("senal_sistema") == "SHA_B1"]
        laser_mal = sorted(t for t, s in S.items() if s.get("laser_v2_ok") is False)
        laser_ok = sum(1 for s in S.values() if s.get("laser_v2_ok") is True)
        ok_r = med is not None and med >= UMBRAL_HZ and all(v is not None and v >= UMBRAL_HZ for v in medb.values())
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
                 laser_v2_ok=laser_ok, laser_v2_mal=laser_mal)
        return r, S

    # ---------------------------------------------------------------- mover sin abrir
    def mueve(self, nombre, k, dest, et):
        R = destino(banco(self.m, k), dest); Z = os.path.join(R, "sustituidos", et)
        for sub, pats in (("corridas", (nombre + ".jsonl", nombre + ".txt", nombre + ".arranque.txt", nombre + ".trazas")),
                          ("log", (nombre,)), ("ros_log", (nombre,))):
            for p in pats:
                src = os.path.join(R, sub, p)
                if os.path.exists(src):
                    os.makedirs(os.path.join(Z, sub), exist_ok=True); shutil.move(src, os.path.join(Z, sub, p))

    # ---------------------------------------------------------------- un lote entero
    def lote(self, nom, n):
        trabajos = self.lee_lote(nom); intento = 1
        while True:
            et = "%s_i%d" % (nom, intento)
            self.log(evento="lanza", lote=nom, intento=intento, bancos=n, ensayos=len(trabajos))
            asig = self.corre(trabajos, n, et)
            r, S = self.guarda(asig, nom, intento); self.log(evento="guarda", **r)
            if r["sha_b1_mal"]:
                self.log(evento="PARA", motivo="sha de B1 distinto en el arranque", ids=r["sha_b1_mal"]); sys.exit(3)
            if r["laser_v2_mal"]:
                self.log(evento="PARA", motivo="láser no es el v2 (sim2d o ajuste con sesgo)", ids=r["laser_v2_mal"]); sys.exit(5)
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
            asig2 = self.corre(rep, min(n, len(rep)), et)
            r2, S2 = self.guarda(asig2, nom, "repeticion"); self.log(evento="guarda_repeticion", **r2)
            if r2["sha_b1_mal"]:
                self.log(evento="PARA", motivo="sha de B1 distinto en el arranque", ids=r2["sha_b1_mal"]); sys.exit(3)
            if r2["laser_v2_mal"]:
                self.log(evento="PARA", motivo="láser no es el v2 (sim2d o ajuste con sesgo)", ids=r2["laser_v2_mal"]); sys.exit(5)
            for t in r2["senales_ids"]:
                k, dest = asig2[t]; R = destino(banco(self.m, k), dest)
                with open(os.path.join(R, "excluidos_sistema.txt"), "a") as f:
                    f.write("%s\n" % t)
            self.log(evento="excluidos_sistema", lote=nom, n=len(r2["senales_ids"]), ids=r2["senales_ids"])
        return n

    def limpia(self):
        """ros2-daemon y restos de los bancos de esta máquina (por PID, filtrando por BANCO_ID); nunca pkill -f."""
        if self.m != "gpuedge":
            return
        out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "ros2|sim2d|nav2|scan_latido"], capture_output=True, text=True).stdout.split()
        muertos = []
        for p in out:
            try:
                env = open("/proc/%s/environ" % p, "rb").read().split(b"\0")
            except OSError:
                continue
            bid = [e for e in env if e.startswith(b"BANCO_ID=pvg_")]
            if bid and int(p) not in (943642, 943644):
                cmd = open("/proc/%s/cmdline" % p, "rb").read().replace(b"\0", b" ")[:120].decode(errors="replace")
                try:
                    os.kill(int(p), 2); muertos.append((int(p), bid[0].decode(), cmd))
                except OSError:
                    pass
        self.log(evento="limpieza", kill_INT=muertos)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maquina", choices=("gpuedge", "a6000"), required=True); ap.add_argument("--bancos", type=int, required=True)
    ap.add_argument("--lotes", nargs="+", required=True); ap.add_argument("--etiqueta", required=True)
    ap.add_argument("--esc", type=float, default=15.0)
    ap.add_argument("--prueba-lote-repetido", nargs="*"); ap.add_argument("--prueba-senal", nargs="*")
    a = ap.parse_args()
    techo = dict(gpuedge=4, a6000=8)[a.maquina]
    if not 1 <= a.bancos <= techo:
        sys.exit("bancos fuera de 1..%d" % techo)
    global salud_rc
    os.environ.setdefault("MUNDO_B1", os.path.join(banco(a.maquina, 1), "mapa_fino", "mapa_25mm_vano.yaml"))
    import salud_rc as _s
    salud_rc = _s
    b = Bucle(a)
    sha = hashlib.sha256(open(os.path.join(b.G, "params", "A1.yaml"), "rb").read()).hexdigest()
    if sha != B1_SHA:
        b.log(evento="PARA", motivo="sha de B1 distinto al empezar", sha=sha); sys.exit(3)
    for k in range(1, a.bancos + 1):
        if not os.path.exists(os.path.join(banco(a.maquina, k), "cola_rc.sh")):
            sys.exit("falta el banco %s" % banco(a.maquina, k))
    b.log(evento="empieza", maquina=a.maquina, bancos=a.bancos, lotes=a.lotes, sha_b1=sha)
    n = a.bancos
    try:
        for nom in a.lotes:
            n = b.lote(nom, n)
    finally:
        b.limpia()
    b.log(evento="fin", bancos_al_final=n)


if __name__ == "__main__":
    main()
