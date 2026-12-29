#!/usr/bin/env python3
"""sha256 de los ORIGINALES que esta adaptación no puede tocar (antes y después). Sólo lee bytes para el sha256 y los
metadatos (tamaño, mtime); no imprime contenido. Uso: huellas.py SALIDA.json"""
import hashlib, json, os, sys, time
from pathlib import Path
AG = Path("/Users/adrianlendinezibanez/Documents/_agentes")
R3 = AG / "exp2-g1-ronda3-2026-12-03"
SS = AG / "summit-sim-c123-2026-10-03"
V2 = SS / "sesion_2026-11-26_recogida_v2"
MAN = V2 / "c2c3_mantle"
F = SS / "sesion_2026-11-25_fases_4_a_13"
CB = AG / "bedrock_exp2_2026-11-27"
VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueB", "SIN_ABRIR",
        "etiquetas", "historia", "referencia", "ids_privados", "solo_auditoria", "validacion_d3", "G18_B_", "REGISTRO_SESION",
        "d4/", "D4_", "privado")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def arbol(raiz, fuera=("__pycache__",)):
    out = {}
    for d, sub, fs in os.walk(raiz):
        sub[:] = sorted(s for s in sub if s not in fuera)
        for n in sorted(fs):
            p = Path(d) / n
            if any(v in str(p) for v in VETO):
                out[str(p)] = "VETADA_NO_SE_ABRE"
                continue
            if p.is_symlink():
                out[str(p)] = "enlace->" + os.readlink(p)
                continue
            st = p.stat()
            out[str(p)] = [sha(p), st.st_size, st.st_mtime_ns]
    return out


def sueltos(raiz):
    out = {}
    for p in sorted(Path(raiz).iterdir()):
        if p.is_file() and not any(v in str(p) for v in VETO):
            st = p.stat()
            out[str(p)] = [sha(p), st.st_size, st.st_mtime_ns]
    return out


def main():
    t0 = time.time()
    h = {}
    h.update(arbol(R3 / "maquinaria"))
    h.update(sueltos(R3))
    h.update(arbol(R3 / "eventos"))
    h.update(arbol(MAN))                                  # guiones, los tres alias (configs, lanzadores, real de Kimi: sólo sha)
    for p in (F / "llm" / "corre_llm.py", F / "llm" / "llm_comun.py", F / "escalera" / "escalera.py",
              SS / "arnes" / "arnes_api.py", CB / "tope.json", CB / "gasto.jsonl", CB / "con_bedrock.sh"):
        st = p.stat()
        h[str(p)] = [sha(p), st.st_size, st.st_mtime_ns]
    h["__cerrojo_real_mantle_existe"] = (MAN / ".corre_mantle.cerrojo").exists()
    out = {"cuando": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "n": len(h), "segundos": round(time.time() - t0, 1), "huellas": h}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    print("huellas: %d rutas · %s · %.1f s" % (len(h), out["cuando"], time.time() - t0))


if __name__ == "__main__":
    main()
