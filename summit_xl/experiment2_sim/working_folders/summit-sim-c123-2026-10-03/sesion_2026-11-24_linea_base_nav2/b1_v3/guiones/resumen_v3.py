#!/usr/bin/env python3
"""Resumen B1 v3 (24-nov-2026). Copia de b1_v2/guiones/resumen_v2.py (sha 7d33ee3e…c873) con dos cambios
(b1_v3/CRITERIOS_V3.md §2): la columna «h<1cm» cuenta la holgura del CRUCE (campo `holgura_cruce` de analiza_v3.py), y
una holgura de 0,0 cuenta como baja (se quita el `or 9`: sólo un valor ausente no cuenta).
  RESUMEN_ZONA=cruce (por defecto) · cuenta `holgura_cruce`
  RESUMEN_ZONA=todo                · cuenta `minimum_clearance` (todo el recorrido, como v2, pero con el 0,0 contado)
No decide nada: cuenta.

Texto de v2:
Resumen de una tanda de B1 v2 (24-nov-2026) por candidato y máquina, con los criterios v2 a la vista y las guardas
del banco. No decide nada: cuenta.

  python3 resumen_v2.py RAIZ ANALISIS.jsonl [ANALISIS2.jsonl …]
     RAIZ = carpeta con las copias de los bancos (v2g_K / v2a_K, con corridas/), para leer «sinc» y las llegadas.

Por candidato × máquina: válidos, éxito seguro (y Wilson 95 %), choques, holguras < 1 cm, reparto de categorías,
excluidos (cat. 10) y sus motivos. Guardas del banco (POR_QUE.md, arreglo del banco): fracción con sincronía correcta,
mediana de cmd_vel_nav por segundo durante el ensayo (controlador; 20 Hz pedido) y avisos «missed its desired rate».
"""
import json, math, os, sys
from collections import Counter, defaultdict


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


CAMPO = {"cruce": "holgura_cruce", "todo": "minimum_clearance"}[os.environ.get("RESUMEN_ZONA", "cruce")]


def baja(r):
    h = r.get(CAMPO)
    return h is not None and h < 0.010


def mediana(v):
    v = sorted(v); n = len(v)
    return None if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


def main():
    raiz = sys.argv[1]; R = []
    for f in sys.argv[2:]:
        R += [json.loads(l) for l in open(f)]
    crudo = {}
    for r in R:
        clave = (r["banco"], r["trabajo"])
        if clave not in crudo:
            p = os.path.join(raiz, r["banco"], "corridas", r["trabajo"] + ".jsonl")
            crudo[clave] = {json.loads(l)["trial_id"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
    G = defaultdict(list)
    for r in R:
        maq = "gpuedge" if r["banco"].startswith("v2g") else ("a6000" if r["banco"].startswith("v2a") else r["banco"])
        G[(r["config"].split("_")[1] if "_" in r["config"] else r["config"], maq)].append(r)
    print("%-4s %-8s %4s %10s %13s %4s %5s %4s  %-28s %s" % ("cand", "máquina", "n", "éxito", "Wilson95", "choq", "h<1cm", "c10", "categorías de fallo", "guardas: sinc ok · ctrl Hz med · avisos ritmo/ensayo"))
    for (c, m), F in sorted(G.items()):
        V = [r for r in F if not r.get("excluido")]; x = sum(1 for r in V if r["success_label"]); n = len(V)
        lo, hi = wilson(x, n)
        cats = Counter(str(r["failure_category"]) for r in V if not r["success_label"])
        c10 = [r for r in F if r.get("failure_category") == 10]
        sinc = []; hz = []
        for r in F:
            e = crudo.get((r["banco"], r["trabajo"]), {}).get(r["trial_id"], {})
            s = e.get("sinc") or {}
            sinc.append(s.get("ok") is True)
            tp = os.path.join(raiz, r["banco"], "corridas", r["trabajo"] + ".trazas", r["trial_id"] + ".json")
            if os.path.exists(tp):
                ll = (json.load(open(tp)).get("llegadas") or {}).get("cmd_nav") or []
                if len(ll) > 20:
                    hz.append((len(ll) - 1) / (ll[-1] - ll[0]))
        rit = [r.get("n_ritmo_perdido") or 0 for r in V]
        print("%-4s %-8s %4d %4d (%3.0f%%) %5.0f–%3.0f%% %4d %5d %4d  %-28s sinc %d/%d · %s Hz · %s" % (
            c, m, n, x, 100 * x / n if n else float("nan"), 100 * lo, 100 * hi, sum(1 for r in V if r.get("choque")),
            sum(1 for r in V if baja(r) and not r.get("choque")), len(c10),
            " ".join("%s:%d" % kv for kv in sorted(cats.items())), sum(sinc), len(sinc),
            "%.2f" % mediana(hz) if hz else "-", "%.1f" % (sum(rit) / len(rit)) if rit else "-"))
        for r in c10:
            print("      excluido %s: %s" % (r["trial_id"], r.get("motivo_sistema")))


if __name__ == "__main__":
    main()
