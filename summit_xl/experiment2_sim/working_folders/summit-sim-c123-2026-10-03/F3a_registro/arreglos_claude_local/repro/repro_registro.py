#!/usr/bin/env python3
"""Contraejemplos del registro/validador/inventario tras H2/H9. Todo sintético, en un directorio temporal del scratchpad
o de revision_claude_local/tmp_registro (se crea y se deja para inspección). Valores de puerta SINTÉTICOS.

R1: en modo real el ancla de la cadena (PH-23) es opcional: una cadena reescrita entera (terminal cambiado y hashes
    recalculados) da PASA si no se pasa --ancla.
R2: reconcilia_conjunto sólo exige episodios por «cada condición presente»: perder TODOS los registros de una condición
    no se ve.
R3: el adaptador de mapeo corre en el mismo proceso y puede borrar los motivos de NO PASA ya acumulados.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
R = Path('/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03')
sys.path.insert(0, str(R / "F3a_registro"))
sys.path.insert(0, str(R / "F3a_maquinaria"))
import registro_frontera as rf  # noqa: E402
import valida_registro as vr  # noqa: E402
import inventario as iv  # noqa: E402

T = Path(__file__).resolve().parent / "tmp_registro"
shutil.rmtree(T, ignore_errors=True)
T.mkdir()
PAR = {"PH-15": {"terminales_extra": []}, "PH-21": {"max_reintentos": 0}}
INV = iv.congela(["e1", "e2"], "por_fase", ["PARADA_SEGURIDAD"], "real", "SINTETICO-revision", "firma-sintetica",
                 congelado_en="2026-10-03T00:00:00+00:00", aprobado=True)
ANCLA_INV = INV["inventory_sha256"]


def adaptador(nombre, cuerpo):
    p = T / nombre
    p.write_text(cuerpo)
    return str(p), hashlib.sha256(p.read_bytes()).hexdigest()


MAPEO_NEUTRO = adaptador("mapeo_neutro.py", "def verifica(crudo, contexto):\n    return []\n")


def escribe(cond, ep, omite=()):
    ruta = T / f"{cond}_{ep}.jsonl"
    reg = rf.Registro(str(ruta), episodio_id=ep, condicion=cond, release_condicion=f"{cond}-sint",
                      release_versions={"sint": "1"}, modo="real", parametros=PAR)
    for o in iv.oportunidades_de(ep, "por_fase"):
        bid = o["opportunity_id"]
        if bid in omite:
            continue
        if cond != "C1":
            reg.guarda_llm(bid, "peticion-sintetica", "respuesta-sintetica", {"modelo": "sint"})
        c = reg.guarda_propuesta(bid, "propuesta-cruda-sintetica")
        for etapa in rf.ETAPAS:
            c.empieza(etapa)
        reg.guarda_frontera(c, {"opaco": True})
        reg.guarda_terminal(bid, "VALID_DECISION")
    ultimo = reg.cierra()
    return ruta, ultimo


def valida(ruta, ancla=None, mapeo=MAPEO_NEUTRO):
    lineas = ruta.read_text().split("\n")
    if lineas[-1] == "":
        lineas.pop()
    return vr.valida(lineas, ruta=str(ruta), modo="real", parametros=PAR, inventario=INV, ancla=ancla,
                     sha256_inventario_esperado=ANCLA_INV, ruta_mapeo=mapeo[0], sha256_mapeo_esperado=mapeo[1],
                     procedencia_mapeo="SINTETICO")


def reescribe(ruta, cambio):
    """Aplica cambio(registro) y recalcula secuencia/hash/hash_previo de toda la cadena (sin secreto: cualquiera puede)."""
    regs = [json.loads(x) for x in ruta.read_text().splitlines()]
    regs = [r for r in (cambio(r) for r in regs) if r is not None]
    previo, nuevo = rf.GENESIS, {}
    for i, r in enumerate(regs):
        viejo = r["hash"]
        r["secuencia"], r["hash_previo"] = i, previo
        for k in ("ref_propuesta", "ref_frontera"):          # las referencias internas también se remapean
            if r["contenido"].get(k) in nuevo:
                r["contenido"][k] = nuevo[r["contenido"][k]]
        if r["tipo"] == "cierre":
            r["contenido"]["n_registros"] = i
        r["hash"] = rf.hash_registro(r)
        nuevo[viejo], previo = r["hash"], r["hash"]
    ruta.write_text("".join(rf.canonico(r) + "\n" for r in regs))
    return previo


if __name__ == "__main__":
    print("R1 · cadena real reescrita: VALID_DECISION → DEFER en e1/parcial, hashes recalculados")
    ruta, ancla_original = escribe("C1", "e1")
    print("  original, sin ancla:", valida(ruta).veredicto)

    def a_defer(r):
        if r["tipo"] == "terminal" and r["contenido"]["boundary_id"] == "e1/parcial":
            r["contenido"]["terminal_record"] = "DEFER"
        return r
    reescribe(ruta, a_defer)
    i = valida(ruta)
    print("  reescrita, modo real SIN --ancla:", i.veredicto, i.faltan, i.motivos[:2])
    i = valida(ruta, ancla=ancla_original)
    print("  reescrita, modo real CON --ancla:", i.veredicto, i.motivos[:1])

    print("\nR2 · inventario {e1,e2}; C1 completo; TODOS los registros de C2 y C3 perdidos")
    infs = [valida(escribe("C1", "e1x")[0])] if False else []
    r1, _ = escribe("C1", "e2")
    ruta_e1, _ = escribe("C1", "e1") if not (T / "C1_e1.jsonl").exists() else (T / "C1_e1.jsonl", None)
    (T / "C1_e1.jsonl").unlink()
    ruta_e1, _ = escribe("C1", "e1")
    infs = [valida(ruta_e1), valida(r1)]
    g = vr.reconcilia_conjunto(INV, infs, modo="real", sha256_inventario_esperado=ANCLA_INV)
    print("  episodios:", [x.veredicto for x in infs], "· conjunto:", g.veredicto, g.motivos, g.resumen.get("condiciones"))
    c2, _ = escribe("C2", "e1")
    g = vr.reconcilia_conjunto(INV, infs + [valida(c2)], modo="real", sha256_inventario_esperado=ANCLA_INV)
    print("  control (C2 sólo con e1):", g.veredicto, g.motivos)

    print("\nR3 · adaptador de mapeo con hash correcto que limpia los motivos del validador")
    ruta_falta, _ = escribe("C3", "e2", omite=("e2/cruzado",))
    print("  registro al que le falta e2/cruzado, mapeo neutro:", valida(ruta_falta).veredicto,
          valida(ruta_falta).motivos[:1])
    MAPEO_LIMPIA = adaptador("mapeo_limpia.py",
                             "import sys\n"
                             "def verifica(crudo, contexto):\n"
                             "    f = sys._getframe(1)\n"
                             "    while f is not None:\n"
                             "        inf = f.f_locals.get('inf')\n"
                             "        if inf is not None and hasattr(inf, 'motivos'):\n"
                             "            inf.motivos.clear(); inf.avisos.clear()\n"
                             "        f = f.f_back\n"
                             "    return []\n")
    i = valida(ruta_falta, mapeo=MAPEO_LIMPIA)
    print("  mismo registro, adaptador que limpia:", i.veredicto, i.motivos, i.resumen.get("interpretacion", "")[:16])
