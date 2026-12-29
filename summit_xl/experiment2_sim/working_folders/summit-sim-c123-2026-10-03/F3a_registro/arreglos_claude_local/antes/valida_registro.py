#!/usr/bin/env python3
"""Valida custodia, cadena, §22 y HIC. Interpretación sólo mediante mapeo congelado.

El mapeo externo exporta verifica(registro_crudo, contexto), con su SHA-256 esperado
y procedencia (release o PH-17). No existe interpretación por defecto del Apéndice B.
En real sin mapeo: NO EVALUABLE, incluso con cero fronteras. En prueba se puede
comprobar sólo custodia, con aviso explícito de interpretación sin comprobar.
Inventario único: F3a_maquinaria/inventario.py, episodes[].opportunities.
--sha256-inventario es el digest esperado recibido aparte del anclaje PH-23.
Salida: 0 PASA, 1 NO PASA, 2 NO EVALUABLE.
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registro_frontera as rf  # noqa: E402
from contratos import Contrato, ContratoInvalido
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "F3a_maquinaria"))
import inventario as contrato_inventario

ENVOLTURA = ("contenido", "hash", "hash_previo", "secuencia", "sello_mono_ns", "sello_pared", "tipo")
CONTENIDO = {
    "cabecera": ("condicion", "episodio_id", "esquema", "modo", "parametros", "release_condicion",
                 "release_versions"),
    "llm": ("api", "boundary_id", "request", "response", "sha256_request", "sha256_response"),
    "propuesta": ("boundary_id", "intento", "proposal", "sha256_proposal"),
    "frontera": ("boundary_id", "intento", "ref_propuesta", "registro_ccm", "release_condicion", "sello_custodia_ns",
                 "sellos_etapas"),
    "terminal": ("boundary_id", "physical_consequence", "ref_frontera", "terminal_record"),
    "hic": ("boundary_id", "categoria", "descripcion"),
    "cierre": ("n_registros",),
}
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _sin_duplicados(pares):
    d = {}
    for k, v in pares:
        if k in d:
            raise ValueError(f"clave duplicada «{k}»")
        d[k] = v
    return d


def _no_constante(c):
    raise ValueError(f"constante no JSON {c}")


def _es_texto(v):
    return isinstance(v, str) and bool(v)


def _es_entero(v):
    return isinstance(v, int) and not isinstance(v, bool)


class Informe:
    def __init__(self, ruta):
        self.ruta, self.motivos, self.avisos, self.faltan, self.resumen = ruta, [], [], [], {}

    def no(self, texto):
        self.motivos.append(texto)

    @property
    def veredicto(self):
        if self.faltan:
            return "NO EVALUABLE"
        return "NO PASA" if self.motivos else "PASA"

    def como_dict(self):
        return {"ruta": self.ruta, "veredicto": self.veredicto, "faltan": self.faltan, "motivos": self.motivos,
                "avisos": self.avisos, "resumen": self.resumen}


def lee_inventario(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def valida(lineas, *, ruta="(memoria)", modo="prueba", parametros=None, inventario=None, ancla=None,
           sha256_inventario_esperado=None, ruta_mapeo=None, sha256_mapeo_esperado=None, procedencia_mapeo=None):
    """Custodia siempre; interpretación sólo si se carga el mapeo congelado."""
    inf = Informe(ruta)
    if modo not in rf.MODOS:
        raise ValueError(f"modo {modo!r}")
    try:
        par = rf.normaliza_parametros(parametros)
    except ValueError as e:
        inf.faltan.append(f"parámetros mal formados: {e}")
        return inf
    mapeo = None
    if ruta_mapeo is not None:
        try:
            mapeo = Contrato(ruta_mapeo, sha256_mapeo_esperado, procedencia_mapeo)
        except (OSError, ValueError, SyntaxError) as e:
            inf.faltan.append("PH-17/PH-23: mapeo de release no cargable: " + str(e))
    elif modo == "real":
        inf.faltan.append("PH-17: falta fichero de mapeo de la release o resolución humana")
    else:
        inf.avisos.append("sólo custodia: interpretación del Apéndice B sin comprobar (falta mapeo PH-17/release)")
    if modo == "real":
        inf.faltan += rf.puertas_que_faltan(par)
    if inventario is None:
        if modo == "real":
            inf.faltan.append("PH-03/PH-15/PH-23: falta inventario congelado y aprobado")
    else:
        try:
            contrato_inventario.verifica(inventario)
            if modo == "real":
                contrato_inventario.exige_ancla(inventario, sha256_inventario_esperado)
        except (contrato_inventario.InventarioInvalido, contrato_inventario.FaltaPuerta, TypeError, ValueError) as e:
            inf.faltan.append("inventario NO EVALUABLE: " + str(e))
    if inf.faltan:
        return inf

    # 1. Forma y cadena.
    regs = []
    previo = rf.GENESIS
    for n, texto in enumerate(lineas):
        donde = f"línea {n + 1}"
        texto = texto.rstrip("\n")
        try:
            r = json.loads(texto, object_pairs_hook=_sin_duplicados, parse_constant=_no_constante)
            if not isinstance(r, dict):
                raise ValueError("no es un objeto")
            if rf.canonico(r) != texto:
                raise ValueError("no está en forma canónica (claves ordenadas, sin espacios)")
        except ValueError as e:
            inf.no(f"{donde}: {e}; la cadena se corta aquí")
            break
        if tuple(sorted(r)) != ENVOLTURA:
            inf.no(f"{donde}: sobre con claves {sorted(r)}, se esperaban {list(ENVOLTURA)}; la cadena se corta aquí")
            break
        if r["tipo"] not in CONTENIDO or not isinstance(r["contenido"], dict) \
                or tuple(sorted(r["contenido"])) != CONTENIDO[r["tipo"]]:
            claves = sorted(r["contenido"]) if isinstance(r["contenido"], dict) else "?"
            inf.no(f"{donde}: tipo {r['tipo']!r} con contenido {claves}")
        if r["secuencia"] != n:
            inf.no(f"{donde}: secuencia {r['secuencia']!r}, se esperaba {n} (falta o sobra un registro)")
        if r["hash_previo"] != previo:
            inf.no(f"{donde}: hash_previo no encadena con el registro anterior")
        if not (isinstance(r["hash"], str) and HEX64.match(r["hash"])) or rf.hash_registro(r) != r["hash"]:
            inf.no(f"{donde}: el hash no corresponde al contenido (registro alterado)")
        if not _es_entero(r["sello_mono_ns"]):
            inf.no(f"{donde}: sello_mono_ns no es entero")
        try:
            datetime.datetime.fromisoformat(r["sello_pared"])
        except (TypeError, ValueError):
            inf.no(f"{donde}: sello_pared no es ISO 8601")
        previo = r["hash"]
        regs.append(r)
    if not regs:
        inf.no("registro vacío o ilegible")
        return inf
    if ancla is not None and regs[-1]["hash"] != ancla:
        inf.no(f"el último hash ({regs[-1]['hash'][:16]}…) no es el anclado ({ancla[:16]}…): cadena reescrita o "
               f"truncada (PH-23)")
    regs_ok = [r for r in regs if r["tipo"] in CONTENIDO and isinstance(r["contenido"], dict)
               and tuple(sorted(r["contenido"])) == CONTENIDO[r["tipo"]]]
    for a, b in zip(regs, regs[1:]):
        ta, tb = a["sello_mono_ns"], b["sello_mono_ns"]
        if _es_entero(ta) and _es_entero(tb) and tb < ta:
            inf.no(f"secuencia {b['secuencia']}: sello monotónico anterior al del registro previo")
            break

    # 2. Marco: cabecera y cierre.
    cab = regs[0]["contenido"] if regs[0]["tipo"] == "cabecera" and regs[0] in regs_ok else None
    if cab is None:
        inf.no("el primer registro no es una cabecera válida")
        return inf
    if sum(r["tipo"] == "cabecera" for r in regs) != 1:
        inf.no("más de una cabecera")
    if cab["esquema"] != rf.ESQUEMA:
        inf.no(f"esquema {cab['esquema']!r}, se esperaba {rf.ESQUEMA!r}")
    cond = cab["condicion"]
    if cond not in rf.CONDICIONES:
        inf.no(f"condición {cond!r} (txt l.10-16)")
    if cab["modo"] not in rf.MODOS:
        inf.no(f"modo de escritura {cab['modo']!r}")
    if modo == "real" and (cab["modo"] != "real" or (isinstance(cab["parametros"], dict)
                                                       and cab["parametros"].get("prueba"))):
        inf.no("el registro se escribió en modo prueba o con parámetros de prueba: no vale en modo real")
    try:
        par_esc = rf.normaliza_parametros(cab["parametros"])
        for puerta in ("PH-15", "PH-21"):
            if par_esc[puerta] != par[puerta]:
                texto = (f"{puerta} con que se escribió ({par_esc[puerta]}) distinto del de validación "
                         f"({par[puerta]})")
                (inf.no if modo == "real" else inf.avisos.append)(texto)
    except ValueError as e:
        inf.no(f"parámetros de la cabecera mal formados: {e}")
    if not _es_texto(cab["release_condicion"]):
        inf.no("release_condicion vacía")
    if not (isinstance(cab["release_versions"], dict) and cab["release_versions"]):
        inf.no("release_versions vacío (§22 l.593)")
    if not _es_texto(cab["episodio_id"]):
        inf.no("episodio_id vacío")
    if regs[-1]["tipo"] != "cierre":
        inf.no("sin registro de cierre al final: fichero truncado o episodio sin cerrar")
    elif regs[-1] in regs_ok and regs[-1]["contenido"]["n_registros"] != len(regs) - 1:
        inf.no(f"el cierre cuenta {regs[-1]['contenido']['n_registros']} registros y hay {len(regs) - 1}")
    if sum(r["tipo"] == "cierre" for r in regs) > 1:
        inf.no("más de un cierre")

    # 3. Recorrido por oportunidad.
    permitidos = rf.terminales_permitidos(par)
    est = collections.defaultdict(lambda: {"llm": 0, "props": [], "fronts": [], "term": None})
    por_hash = {}
    hic = collections.Counter()
    terminales = collections.Counter()
    for r in regs_ok:
        t, c, s = r["tipo"], r["contenido"], r["secuencia"]
        donde = f"secuencia {s} ({t})"
        if t in ("cabecera", "cierre"):
            if s not in (0, len(regs) - 1):
                inf.no(f"{donde}: {t} fuera de su sitio")
            continue
        if t == "hic":
            if c["categoria"] not in rf.HIC:
                inf.no(f"{donde}: categoría {c['categoria']!r}; son {list(rf.HIC)} (l.559-565)")
            else:
                hic[c["categoria"]] += 1
            if not _es_texto(c["descripcion"]):
                inf.no(f"{donde}: descripción vacía")
            if c["boundary_id"] is not None and not _es_texto(c["boundary_id"]):
                inf.no(f"{donde}: boundary_id debe ser cadena o null")
            if c["categoria"] == "HIC_cognitive":
                inf.no(f"{donde}: HIC_cognitive registrado: invalida la release (l.559, l.567)")
            continue
        bid = c["boundary_id"]
        if not _es_texto(bid):
            inf.no(f"{donde}: boundary_id vacío")
            continue
        e = est[bid]
        if e["term"] is not None:
            inf.no(f"{donde}: {bid} tiene registros después de su terminal (§22 l.591)")
        if t == "llm":
            if cond == "C1":
                inf.no(f"{donde}: registro de LLM en C1, que no usa LLM (l.369-371)")
            if not isinstance(c["request"], str) or rf.sha256_texto(c["request"]) != c["sha256_request"]:
                inf.no(f"{donde}: request no es texto o su sha256 no cuadra")
            if c["response"] is None:
                if c["sha256_response"] is not None:
                    inf.no(f"{donde}: sha256_response sin response")
            elif not isinstance(c["response"], str) or rf.sha256_texto(c["response"]) != c["sha256_response"]:
                inf.no(f"{donde}: response no es texto o su sha256 no cuadra")
            if not isinstance(c["api"], dict):
                inf.no(f"{donde}: api no es un objeto")
            e["llm"] += 1
        elif t == "propuesta":
            if not isinstance(c["proposal"], str) or rf.sha256_texto(c["proposal"]) != c["sha256_proposal"]:
                inf.no(f"{donde}: la propuesta cruda no es texto o su sha256 no cuadra (alterada)")
            if c["intento"] != len(e["props"]) + 1:
                inf.no(f"{donde}: intento {c['intento']!r}, se esperaba {len(e['props']) + 1}")
            if cond in ("C2", "C3") and e["llm"] == 0:
                inf.no(f"{donde}: propuesta de {cond} sin petición al LLM registrada antes (l.593)")
            e["llm"] = 0
            e["props"].append(r)
            por_hash[r["hash"]] = r
        elif t == "frontera":
            p = por_hash.get(c["ref_propuesta"])
            if p is None or p["contenido"]["boundary_id"] != bid:
                inf.no(f"{donde}: no remite a una propuesta anterior de {bid}: la propuesta cruda va antes de "
                       f"procesarla (§22 l.593)")
            else:
                if p.get("_usada"):
                    inf.no(f"{donde}: la propuesta {p['secuencia']} ya tenía frontera")
                p["_usada"] = True
                if c["intento"] != p["contenido"]["intento"]:
                    inf.no(f"{donde}: intento distinto del de su propuesta")
            if c["release_condicion"] != cab["release_condicion"]:
                inf.no(f"{donde}: release_condicion distinta de la cabecera (T3.3)")
            rc = c["registro_ccm"]
            _comprueba_sellos(c, p, r, inf, donde)
            e["fronts"].append(r)
            por_hash[r["hash"]] = r
        elif t == "terminal":
            tr = c["terminal_record"]
            if tr not in permitidos:
                inf.no(f"{donde}: {tr!r} no está en el §22 (l.591)"
                       + ("" if par["PH-15"]["terminales_extra"] is not None else " y PH-15 no ha añadido nada"))
            terminales[tr if isinstance(tr, str) else repr(tr)] += 1
            if e["term"] is not None:
                inf.no(f"{donde}: segundo registro terminal para {bid} (§22: uno por oportunidad)")
            esperado = e["fronts"][-1]["hash"] if e["fronts"] else None
            if c["ref_frontera"] != esperado:
                inf.no(f"{donde}: ref_frontera no es la última frontera de {bid}")
            if tr == "VALID_DECISION" and not e["fronts"]:
                inf.no(f"{donde}: VALID_DECISION sin frontera")
            if e["term"] is None:
                e["term"] = r

    # 4. Lo que queda abierto al final.
    for bid, e in est.items():
        if e["term"] is None:
            inf.no(f"{bid}: oportunidad con registros y sin terminal (§22 l.591)")
        huerfanas = [p["secuencia"] for p in e["props"] if not p.get("_usada")]
        if huerfanas:
            inf.avisos.append(f"{bid}: propuestas guardadas sin frontera (secuencias {huerfanas})")
    mr = par["PH-21"]["max_reintentos"]
    for bid, e in est.items():
        if len(e["props"]) > 1 and mr is None:
            inf.avisos.append(f"{bid}: {len(e['props'])} propuestas; sin comprobar contra la política de "
                              f"reintentos (falta PH-21)")
        elif mr is not None and len(e["props"]) - 1 > mr:
            inf.no(f"{bid}: {len(e['props'])} propuestas; la política de reintentos (PH-21) admite {mr} "
                   f"reintento(s) (§22 l.591)")
    # 7. Inventario: el denominador (A5, T3.1).
    con_terminal = {b for b, e in est.items() if e["term"] is not None}
    if inventario is not None:
        episodios = [e for e in inventario["episodes"] if e["episode_id"] == cab["episodio_id"]]
        if len(episodios) != 1:
            inf.no("el episodio del registro no está una sola vez en el inventario")
            ops = []
        else:
            ops = [o["opportunity_id"] for o in episodios[0]["opportunities"]]
        for b in sorted(set(ops) - con_terminal):
            inf.no(f"{b}: oportunidad programada sin registro terminal (A5, T3.1)")
        for b in sorted(set(est) - set(ops)):
            inf.no(f"{b}: registros de una oportunidad que no está en el inventario")
        inf.avisos.append("reconciliación de este episodio; la cobertura global requiere reconcilia_conjunto")
    else:
        inf.avisos.append("sin inventario: no se comprueba que no falte ninguna oportunidad")

    if mapeo is not None:
        for bid, estado in est.items():
            if estado["term"] is None:
                continue
            for f in estado["fronts"]:
                try:
                    contexto = {"condicion": cond, "boundary_id": bid,
                                "release_condicion": cab["release_condicion"],
                                "terminal": estado["term"]["contenido"],
                                "propuesta_cruda": por_hash[f["contenido"]["ref_propuesta"]]["contenido"]["proposal"],
                                "sellos_etapas": f["contenido"]["sellos_etapas"]}
                    for motivo in mapeo.verifica(f["contenido"]["registro_ccm"], contexto):
                        inf.no(f"{bid}: mapeo de release: {motivo}")
                except Exception as ex:
                    inf.faltan.append(f"{bid}: mapeo no evaluable: {type(ex).__name__}: {ex}")

    inf.resumen = {"condicion": cond, "episodio_id": cab["episodio_id"], "registros": len(regs),
                   "oportunidades": len(est), "terminales": dict(terminales), "HIC": {h: hic[h] for h in rf.HIC},
                   "ultimo_hash": regs[-1]["hash"],
                   "alcance": "episodio", "interpretacion": "sin comprobar" if mapeo is None else mapeo.sha256,
                   "inventory_sha256": inventario["inventory_sha256"] if inventario else None}
    return inf


def _comprueba_sellos(c, p, r, inf, donde):
    """§22 l.593: los sellos declarados siguen a la custodia, en el orden de l.425.
    La relación entre resultados internos y sellos la valida el mapeo de la release.
    """
    sellos = c["sellos_etapas"]
    if not isinstance(sellos, dict) or set(sellos) - set(rf.ETAPAS) or not all(_es_entero(v) for v in sellos.values()):
        inf.no(f"{donde}: sellos_etapas mal formado")
        return
    t_prop = p["sello_mono_ns"] if p is not None and _es_entero(p["sello_mono_ns"]) else None
    t_front = r["sello_mono_ns"] if _es_entero(r["sello_mono_ns"]) else None
    t_cust = c["sello_custodia_ns"]
    if not _es_entero(t_cust):
        inf.no(f"{donde}: sello_custodia_ns no es entero")
        return
    if t_prop is not None and t_cust < t_prop:
        inf.no(f"{donde}: sello de custodia anterior a la escritura de la propuesta (§22 l.593)")
    if t_front is not None and t_cust > t_front:
        inf.no(f"{donde}: custodia posterior a la frontera")
    t_prop = t_cust
    previo = None
    for etapa in rf.ETAPAS:
        if etapa not in sellos:
            continue
        if any(e not in sellos for e in rf.ETAPAS[:rf.ETAPAS.index(etapa)]):
            inf.no(f"{donde}: {etapa} sin sellos de las etapas previas (l.425)")
        t = sellos[etapa]
        if t_prop is not None and t < t_prop:
            inf.no(f"{donde}: {etapa} empezó antes de guardar la propuesta (§22 l.593)")
        if previo is not None and t < previo:
            inf.no(f"{donde}: {etapa} empezó antes que la etapa anterior (l.425)")
        if t_front is not None and t > t_front:
            inf.no(f"{donde}: sello de {etapa} posterior a la escritura de la frontera")
        previo = t


def reconcilia_conjunto(inventario, informes, *, modo="real", sha256_inventario_esperado=None):
    """Cobertura global: todos los episodios por cada condición presente, sin duplicados.

    No inventa condiciones programadas; éstas pertenecen al manifiesto del experimento.
    """
    inf = Informe("(inventario completo)")
    try:
        contrato_inventario.verifica(inventario)
        if modo == "real":
            contrato_inventario.exige_ancla(inventario, sha256_inventario_esperado)
    except (contrato_inventario.InventarioInvalido, contrato_inventario.FaltaPuerta) as e:
        inf.faltan.append(str(e))
        return inf
    esperados = {e['episode_id'] for e in inventario['episodes']}
    condiciones = collections.defaultdict(list)
    for i in informes:
        if i.veredicto != 'PASA':
            inf.no(f"registro no válido: {i.ruta}")
        if i.resumen:
            if i.resumen.get('inventory_sha256') != inventario['inventory_sha256']:
                inf.no('registro validado contra otro inventario o sin él')
            condiciones[i.resumen['condicion']].append(i.resumen['episodio_id'])
    if not condiciones:
        inf.no('ningún episodio evaluado')
    for c, episodios in condiciones.items():
        if set(episodios) != esperados or len(episodios) != len(esperados):
            inf.no(f'{c}: episodios ausentes, extra o duplicados respecto del inventario')
    inf.resumen = {'alcance': 'inventario por cada condición presente',
                   'n_opportunities': inventario['n_opportunities'],
                   'condiciones': sorted(condiciones), 'inventory_sha256': inventario['inventory_sha256']}
    return inf


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--modo", choices=rf.MODOS, default="prueba")
    ap.add_argument("--parametros", help="JSON con los valores de PH-15, PH-17 y PH-21")
    ap.add_argument("--inventario", help="JSON con las oportunidades programadas del episodio")
    ap.add_argument("--sha256-inventario", help="digest esperado del anclaje externo PH-23")
    ap.add_argument("--mapeo", help="adaptador de release/PH-17 autocontenido")
    ap.add_argument("--sha256-mapeo")
    ap.add_argument("--procedencia-mapeo")
    ap.add_argument("--ancla", help="último hash anclado fuera (PH-23)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("registros", nargs="+")
    a = ap.parse_args()
    try:
        parametros = json.load(open(a.parametros, encoding="utf-8")) if a.parametros else None
        inventario = lee_inventario(a.inventario) if a.inventario else None
    except (OSError, ValueError) as e:
        print(f"NO EVALUABLE: {e}")
        return 2
    informes = []
    for ruta in a.registros:
        try:
            with open(ruta, encoding="utf-8") as f:
                lineas = f.read().split("\n")
        except OSError as e:
            inf = Informe(ruta)
            inf.faltan.append(str(e))
            informes.append(inf)
            continue
        if lineas and lineas[-1] == "":
            lineas.pop()
        informes.append(valida(lineas, ruta=ruta, modo=a.modo, parametros=parametros, inventario=inventario,
                               ancla=a.ancla, sha256_inventario_esperado=a.sha256_inventario,
                               ruta_mapeo=a.mapeo, sha256_mapeo_esperado=a.sha256_mapeo,
                               procedencia_mapeo=a.procedencia_mapeo))
    if inventario is not None:
        informes.append(reconcilia_conjunto(inventario, informes, modo=a.modo,
                                            sha256_inventario_esperado=a.sha256_inventario))
    if a.json:
        print(json.dumps([i.como_dict() for i in informes], indent=1, ensure_ascii=False))
    else:
        for i in informes:
            print(f"== {i.ruta}\n{i.veredicto}")
            for x in i.faltan:
                print(f"  falta: {x}")
            for x in i.motivos:
                print(f"  motivo: {x}")
            for x in i.avisos:
                print(f"  aviso: {x}")
            if i.resumen:
                print(f"  resumen: {json.dumps(i.resumen, ensure_ascii=False)}")
    vs = {i.veredicto for i in informes}
    return 2 if "NO EVALUABLE" in vs else (1 if "NO PASA" in vs else 0)


if __name__ == "__main__":
    sys.exit(main())
