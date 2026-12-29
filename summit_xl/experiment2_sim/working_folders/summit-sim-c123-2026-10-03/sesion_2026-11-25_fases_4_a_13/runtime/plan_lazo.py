#!/usr/bin/env python3
"""Plan de la evaluación en lazo cerrado (fase 8, §13.2) sobre las condiciones de D4 · 25-nov-2026.

Por cada ensayo de D4 (su lista de la recogida: misma pose pedida, mismas molestias, misma semilla) y cada política
(B1, C2, C2.5, C3), un trabajo «RT_<pol>__<trial_id>» con una copia de la lista. Orden dentro del lote: permutación sembrada
(SEMILLA_LAZO) que mezcla políticas, como pide §15 para el robot («randomise policy order»). Formato de bucle_rc.py (NOMBRE CAND
LISTA DEST), destino «sellado» (los resultados no se miran hasta que acabe todo y se abren con el manifiesto de congelado).
  python3 plan_lazo.py --listas DIR_LISTAS_D4 --ids IDS_D4.txt --dir SALIDA

RONDA 8 (26/27-nov-2026, REVISION_RONDA7 V2 e I169): B1 YA NO ES OPCIONAL. Con la guarda de incertidumbre aplicada a B1
(I169), B1 en lazo cerrado no es el B1 de los registros de D4 y se corre otra vez sobre CADA ensayo (D-RT8 «se repite»).
--con-b1 se acepta y no cambia nada (B1 va siempre). La receta es planifica(): la usa lector_d4.py listas (el bucle, en el
momento, desde el tar sellado: las listas de la evaluación NO existen sueltas) y este main, con la misma regla.

RONDA 19 (28-nov-2026, decisión D3 del agente principal POR DELEGACIÓN de Adrián, 28-nov 09:31; runtime/DECISIONES_LITERAL_ANCLA.md:
«Toda la fase 8 en lazo cerrado corre en gpuedge, las cuatro políticas de cada ensayo en la misma máquina, y D4 se abre una sola vez
en gpuedge.»):
  · TODOS los trabajos van a lotes de gpuedge (MAQUINA_FASE8), también los de los ensayos que la recogida corrió en la A6000. Se
    RETIRA la regla de antes, «mismo banco (máquina) que el ensayo original» (hasta la ronda 18, MAQS = gpuedge 4 y a6000 8 y cada
    ensayo en la máquina de su recogida). La lista conserva «maquina» (la de la recogida, dato del ensayo) y lleva
    «maquina_fase8» = gpuedge.
  · Cada lote lleva ENSAYOS ENTEROS (las cuatro políticas de un ensayo en el mismo lote): ENSAYOS_POR_LOTE = 2 × bancos = 8, es
    decir, 32 trabajos y 2 ensayos (8 trabajos) por banco. Los ensayos se reparten en lotes en un orden sembrado (SEMILLA_LAZO) y,
    dentro del lote, los trabajos van en otra permutación sembrada (el orden de las políticas, al azar). Que las cuatro corran en
    el MISMO BANCO lo hace bucle_rt.py (reparte por ensayo, no por posición).

RONDA 21 (28-nov-2026, decisión D3′ de Adrián, 28-nov 11:25: «dale»; runtime/DECISIONES_LITERAL_ANCLA.md: «D4 se abre sólo en gpuedge,
que genera las listas con su sha; la A6000 corre ensayos enteros (las cuatro políticas de un ensayo en el mismo banco) desde esas
listas, sin tener nunca el tar de D4, y devuelve los resultados sellados a gpuedge, donde se analizan; la máquina entra como bloque.»;
sustituye a D3):
  · la fase 8 corre en DOS máquinas: gpuedge (4 bancos, rvg_1…rvg_4, en el anfitrión) y la A6000 (8 bancos, rva_1…rva_8, cada uno en
    su contenedor con --cpus 2, como en la recogida). MAQS = {gpuedge: 4, a6000: 8}.
  · el reparto es por BLOQUES ENTEROS: un bloque es la CELDA del ensayo («celda» de su lista; sin celda, el ensayo solo). Las dos
    repeticiones de una celda van a la misma máquina, así que la máquina es un bloque dentro del bootstrap por celdas (§8, §18) y las
    cuatro políticas de cada ensayo siguen en el mismo banco y la misma máquina (bucle_rt.bancos_por_ensayo).
  · orden SEMBRADO y DECLARADO (SEMILLA_LAZO): una permutación de los bloques (ordenados por su clave); el i-ésimo bloque de esa
    permutación va a REPARTO_FASE8[i mod 3] = gpuedge, a6000, a6000 (la proporción de los bancos, 4:8). Dentro de cada máquina, los
    ensayos en ese orden, en lotes de ENSAYOS_POR_LOTE[m] = 2 × bancos (gpuedge 8, A6000 16), y dentro del lote otra permutación
    sembrada de los trabajos (el orden de las políticas, al azar). Lotes «RT_<máquina>_LNN»; la lista lleva «maquina» (la de la
    recogida, dato del ensayo) y «maquina_fase8» (la de la fase 8).
  · duracion(): el suelo del bucle de cada máquina con el relleno de PAD_CERRADO (120 s) y el escalonado ESC (15 s), desde la
    estructura de los lotes (la misma cuenta que REVISION_RONDA19 §1 y RONDA20 §1), y lo que pasa si la guarda baja bancos.
"""
import argparse, json, os
import numpy as np

SEMILLA_LAZO = 20261129
MAQUINAS_FASE8 = ("gpuedge", "a6000")           # RONDA 21 (D3′): las dos; D4 se abre sólo en gpuedge (lector_d4.MAQUINA_D4)
MAQS = {"gpuedge": 4, "a6000": 8}               # bancos: rvg_1…rvg_4 en el anfitrión; rva_1…rva_8, un contenedor cada uno
MAQUINA_FASE8 = "gpuedge"                       # RONDA 19 (D3), RETIRADA en la 21: queda como la máquina de D4
BANCOS_FASE8 = MAQS["gpuedge"]                  # (RONDA 19) los de gpuedge
ENSAYOS_POR_LOTE = {m: 2 * k for m, k in MAQS.items()}   # RONDA 21: ensayos enteros por lote; 2 por banco (gpuedge 8, A6000 16)
REPARTO_FASE8 = ("gpuedge", "a6000", "a6000")   # RONDA 21: el i-ésimo bloque (celda) de la permutación sembrada → [i mod 3]
POLITICAS = ("B1", "C2", "C25", "C3")          # RONDA 8: las cuatro, siempre (nombre de trabajo: C25 = C2.5)
MAQUINAS_RECOGIDA = ("gpuedge", "a6000")        # de dónde puede venir un ensayo de D4 (su «maquina» en la lista)
PAD_CERRADO = 120.0                              # = corre_rt.sh PAD=${PAD_CERRADO:-120} (y rt/acta.SIN_PONER_EXPERIMENTO)
ESC = 15.0                                       # = bucle_rt.py --esc por defecto


def ensayo_de(nombre):
    """RONDA 19 (D3): el ensayo de D4 de un trabajo «RT_<pol>__<trial_id>» (lo que va después del primer «__»); el nombre
    entero si no lo lleva (lo usa bucle_rt.py para poner las cuatro políticas de un ensayo en el mismo banco)."""
    return nombre.split("__", 1)[1] if "__" in nombre else nombre


def bloque_de(e):
    """RONDA 21 (D3′): el bloque de un ensayo de D4: su celda («celda» de la lista) o, si no la lleva, el propio ensayo."""
    c = e.get("celda")
    return ("celda", str(c)) if c is not None else ("ensayo", e["trial_id"])


def planifica(entradas):
    """entradas: las listas de D4 (un dict por ensayo: trial_id, particion «D4», maquina, celda, …), en el orden que se quiera
    (se ordenan por trial_id). Devuelve (listas {nombre_de_trabajo: dict de la lista}, lotes {lote: [(NOMBRE, CAND, LISTA,
    DEST)]}). Determinista: mismas entradas → mismas listas y lotes en cualquier máquina.
    RONDA 21 (D3′): los bloques (celdas) enteros se reparten entre gpuedge y la A6000 en un orden sembrado (REPARTO_FASE8) y cada
    máquina hace sus lotes «RT_<máquina>_LNN» de ENSAYOS_POR_LOTE[máquina] ensayos enteros."""
    listas = {}; ens = []; bloques = {}
    for e in sorted(entradas, key=lambda x: x["trial_id"]):
        t = e["trial_id"]
        if e.get("particion") != "D4" or e.get("maquina") not in MAQUINAS_RECOGIDA:
            raise ValueError("planifica: %s no es un ensayo de D4 de una máquina conocida" % t)
        if t in ens:
            raise ValueError("planifica: el ensayo %s dos veces" % t)
        ens.append(t); bloques.setdefault(bloque_de(e), []).append(t)
    rng = np.random.default_rng(SEMILLA_LAZO)
    claves = sorted(bloques)
    orden_b = [claves[i] for i in rng.permutation(len(claves))]
    maq_de = {}; por_maq = {m: [] for m in MAQUINAS_FASE8}
    for i, b in enumerate(orden_b):
        m = REPARTO_FASE8[i % len(REPARTO_FASE8)]
        for t in bloques[b]:
            maq_de[t] = m; por_maq[m].append(t)
    for e in sorted(entradas, key=lambda x: x["trial_id"]):
        t = e["trial_id"]
        for p in POLITICAS:
            n = "RT_%s__%s" % (p, t)
            if n in listas:
                raise ValueError("planifica: %s dos veces" % n)
            listas[n] = dict(e, trial_id=n, trial_id_d4=t, politica=p.replace("C25", "C2.5"), maquina_fase8=maq_de[t])
    lotes = {}
    for m in MAQUINAS_FASE8:
        orden, k_l = por_maq[m], ENSAYOS_POR_LOTE[m]
        for k in range(0, len(orden), k_l):
            L = ["RT_%s__%s" % (p, t) for t in orden[k:k + k_l] for p in POLITICAS]
            L = [L[i] for i in rng.permutation(len(L))]
            lotes["RT_%s_L%02d" % (m, k // k_l + 1)] = [(n, "A1", n + ".jsonl", "sellado") for n in L]
    return listas, lotes


def _maquina_del_lote(nom):
    m = [x for x in MAQUINAS_FASE8 if x in nom.split("_")]
    if len(m) != 1:
        raise ValueError("el lote %s no dice su máquina" % nom)
    return m[0]


def _t_lote(trabajos, n, pad=PAD_CERRADO, esc=ESC):
    """Suelo de UN intento de un lote con n bancos (bucle_rt.corre): el k-ésimo ensayo al banco (k mod n) + 1; las colas que
    tienen algo arrancan escalonadas `esc` s (banco b a (b − 1)·esc); cada trabajo dura un múltiplo de `pad` (aquí, uno); el lote
    espera a la cola más lenta."""
    ens = []
    for t in trabajos:
        e = ensayo_de(t[0])
        if e not in ens:
            ens.append(e)
    por_b = {}
    for i, e in enumerate(ens):
        b = i % n + 1
        por_b[b] = por_b.get(b, 0) + sum(1 for t in trabajos if ensayo_de(t[0]) == e)
    return max(((b - 1) * esc + j * pad) for b, j in por_b.items()) if por_b else 0.0


def duracion(lotes, bancos=None, fallan=None, pad=PAD_CERRADO, esc=ESC):
    """RONDA 21 (G1 de la revisión 19, m-a de la revisión 20 y D3′): {máquina: segundos} del SUELO de cada bucle, con un trabajo
    = un relleno de `pad` s (ninguno pasa de 120 s) y el escalonado `esc`. `bancos` = {máquina: n} al empezar (por defecto MAQS).
    `fallan` = {máquina: [índice del lote, desde 0, cuya guarda falla UNA vez]}: ese intento se descarta (cuenta su tiempo), se
    repite con la mitad de bancos (mínimo 1) y la máquina SIGUE con la mitad hasta el final (bucle_rt.lote devuelve la n nueva y
    main la usa para los lotes que siguen: «la máquina sigue con la mitad»). Las dos máquinas corren a la vez: la corrida dura el
    máximo de las dos."""
    bancos = dict(MAQS, **(bancos or {})); fallan = fallan or {}; out = {}
    for m in MAQUINAS_FASE8:
        noms = sorted(x for x in lotes if _maquina_del_lote(x) == m); n = bancos[m]; s = 0.0
        for i, nom in enumerate(noms):
            if i in (fallan.get(m) or ()):
                s += _t_lote(lotes[nom], n, pad, esc); n = max(1, n // 2)
            s += _t_lote(lotes[nom], n, pad, esc)
        out[m] = s
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--listas", required=True); ap.add_argument("--ids", required=True)
    ap.add_argument("--dir", required=True); ap.add_argument("--con-b1", action="store_true", help="sin efecto: B1 va siempre (RONDA 8)")
    a = ap.parse_args()
    ids = [l.strip() for l in open(a.ids) if l.strip()]
    os.makedirs(a.dir + "/listas", exist_ok=True); os.makedirs(a.dir + "/lotes", exist_ok=True)
    ent = []
    for t in ids:
        e = json.loads(open(os.path.join(a.listas, t + ".jsonl")).readline())
        assert e["trial_id"] == t and e.get("particion") == "D4", t
        ent.append(e)
    listas, lotes = planifica(ent)
    for n, e in listas.items():
        open(os.path.join(a.dir, "listas", n + ".jsonl"), "w").write(json.dumps(e) + "\n")
    for nom, ls in lotes.items():
        open(os.path.join(a.dir, "lotes", nom + ".txt"), "w").write("".join("%s %s %s %s\n" % x for x in ls))
    tr = {m: sum(len(v) for k, v in lotes.items() if k.startswith("RT_%s_" % m)) for m in MAQUINAS_FASE8}
    print(json.dumps(dict(politicas=[p for p in POLITICAS], ensayos_d4=len(ids), trabajos=tr,
                          lotes={k: len(v) for k, v in lotes.items()}, suelo_s=duracion(lotes))))


if __name__ == "__main__":
    main()
