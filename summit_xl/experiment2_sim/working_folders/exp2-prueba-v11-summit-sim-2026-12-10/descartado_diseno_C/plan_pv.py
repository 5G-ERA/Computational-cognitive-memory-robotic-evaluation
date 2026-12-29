#!/usr/bin/env python3
"""Prueba de la v1.1 en el Summit simulado · PASO 2 (gpuedge, sin modelos): de las poses candidatas a listas de ensayo.

Cada ensayo se escribe con el MISMO formato y el MISMO sorteo de molestias que la recogida del 26-nov: se importan de
plan_rc.py, sin tocar, sorteo_rc (región «interior», como todo D2-A), escribe_lista y B1_VERSION; la holgura de salida es la
de huella_b1.Mundo, como allí, y una pose con holgura ≤ 0 no se corre (como una celda infactible). Lo único nuevo: las
poses (candidatas.jsonl, sorteadas dentro de la zona del rol) y las semillas.

  semilla del ensayo = BASE_PV + n      (n = índice de la candidata; disjunta de todas las bases de plan_rc.py)
  nombre             = PV11_<n>         (no lleva la pose)
  lotes              = PV11_gpuedge_L01, L02…: las factibles, en orden de n, de 40 en 40 (10 por banco, 4 bancos)
  humo               = HUMOPV_gpuedge: 4 ensayos desde el centro (0,80, 0, 0°), semillas BASE_HUMO_PV + n. No entran en nada.

Imprime sólo recuentos y huellas. Nunca una pose.
  python3 plan_pv.py CANDIDATAS.jsonl SHA256_ESPERADO
"""
import hashlib, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from plan_rc import sorteo_rc, escribe_lista, B1_VERSION, LOTE_POR_BANCO, MAQS, BASE, BASE_HUMO_PAR, BASE_HUMO_V2   # noqa: E402
from huella_b1 import Mundo, de_puerta                                                                             # noqa: E402

BASE_PV = 2026121050000
BASE_HUMO_PV = 2026121059000
N_HUMO = 4
TAM = LOTE_POR_BANCO * MAQS["gpuedge"]      # 40


def main():
    ruta, esperado = sys.argv[1], sys.argv[2]
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == esperado, "candidatas.jsonl no es el fichero declarado"
    cand = [json.loads(l) for l in b.decode().splitlines() if l.strip()]
    assert [c["n"] for c in cand] == list(range(len(cand)))
    for otra in (BASE, BASE_HUMO_PAR, BASE_HUMO_V2):
        assert abs(BASE_PV - otra) > 10 ** 6 and abs(BASE_HUMO_PV - otra) > 10 ** 6, "semillas no disjuntas"
    for s in ("listas", "lotes"):
        assert not os.listdir(os.path.join(AQUI, s)), "%s no está vacío" % s
    m = Mundo()
    fact, infact, h = [], 0, hashlib.sha256()
    for c in cand:
        hs = m.holgura(*de_puerta(c["d"], c["l"], c["th"]))
        if not hs > 0.0:
            infact += 1
            continue
        e = dict(trial_id="PV11_%03d" % c["n"], fase="PV11", config="A1", d=c["d"], l=c["l"], th=c["th"], rep=1, celda=None,
                 particion="PV11", subconjunto="prueba_v1.1", maquina="gpuedge", holgura_salida=round(hs, 4),
                 B1_version=B1_VERSION, **sorteo_rc(BASE_PV + c["n"], "interior"))
        escribe_lista(AQUI, e["trial_id"], e); fact.append(e["trial_id"]); h.update((json.dumps(e) + "\n").encode())
    lotes = {}
    for i in range(0, len(fact), TAM):
        nom = "PV11_gpuedge_L%02d" % (i // TAM + 1); lo = fact[i:i + TAM]; lotes[nom] = len(lo)
        open(os.path.join(AQUI, "lotes", nom + ".txt"), "w").write("".join("%s A1 %s.jsonl abierto\n" % (t, t) for t in lo))
    hs0 = m.holgura(*de_puerta(0.80, 0.0, 0.0)); q = []
    for n in range(N_HUMO):
        e = dict(trial_id="HUMOPV_%02d" % n, fase="humo_pv", config="A1", d=0.80, l=0.0, th=0.0, rep=1, celda=None,
                 particion="humo", subconjunto="humo", maquina="gpuedge", holgura_salida=round(hs0, 4), B1_version=B1_VERSION,
                 **sorteo_rc(BASE_HUMO_PV + n, "interior"))
        escribe_lista(AQUI, e["trial_id"], e); q.append("%s A1 %s.jsonl abierto\n" % (e["trial_id"], e["trial_id"]))
    open(os.path.join(AQUI, "lotes", "HUMOPV_gpuedge.txt"), "w").write("".join(q))
    print(json.dumps(dict(candidatas=len(cand), factibles=len(fact), infactibles=infact, lotes=lotes, humo=N_HUMO,
                          base_semillas=BASE_PV, listas_sha256=h.hexdigest()), indent=1))


if __name__ == "__main__":
    main()
