#!/usr/bin/env python3
"""Contraejemplos de la revisión del Claude local (3-oct) sobre registro, validador, inventario y contrato.

Reproduce, con su misma construcción, los casos de revision_claude_local/repro_registro.py (R-A veredicto, R-B, R-C)
y repro_validador_plazos.py (V-A.1), más M-B y el vestigio de PH-17. Todo sintético: valores de puerta SINTÉTICOS,
marcador público en lugar de clave, sin red, sin ROS. Escribe sólo en un temporal de arreglos_claude_local/.

  /usr/bin/python3 -B prueba_arreglos_claude_local.py           # contra el código actual: tiene que salir 0
  /usr/bin/python3 -B prueba_arreglos_claude_local.py --antes   # contra la copia previa (arreglos_claude_local/antes):
                                                                # cada contraejemplo tiene que FALLAR (sale 1)
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True
R = Path(__file__).resolve().parents[1]
ANTES = "--antes" in sys.argv
if ANTES:
    sys.argv.remove("--antes")
DIR = R / "F3a_registro" / "arreglos_claude_local" / "antes" if ANTES else R / "F3a_registro"
sys.path.insert(0, str(DIR))
if not ANTES:
    sys.path.insert(1, str(R / "F3a_maquinaria"))
import contratos as C            # noqa: E402
import registro_frontera as rf   # noqa: E402
import valida_registro as vr     # noqa: E402
import inventario as iv          # noqa: E402
import validador_v2 as v2        # noqa: E402

TMP = R / "F3a_registro" / "arreglos_claude_local"
PAR = {"PH-15": {"terminales_extra": ["NOT_REACHED"]}, "PH-21": {"max_reintentos": 0}}
CAUSAS = ["PARADA_SEGURIDAD"]                                  # SINTÉTICA; las aprobadas son las de PH-15
VAR = "CLAVE_SINTETICA_REVISION"
MARCADOR = "marcador-publico-de-prueba-0123456789"             # no es una clave


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(TMP), prefix="tmp_prueba_")
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.inv = iv.congela(["e1", "e2"], "por_fase", CAUSAS, "real", "SINTETICO-revision", "firma-sintetica",
                              congelado_en="2026-10-03T00:00:00+00:00", aprobado=True)
        self.ancla_inv = self.inv["inventory_sha256"]
        self.neutro = self.adaptador("mapeo_neutro.py", "def verifica(crudo, contexto):\n    return []\n")

    def adaptador(self, nombre, cuerpo):
        p = self.d / nombre
        p.write_text(cuerpo)
        return str(p), hashlib.sha256(p.read_bytes()).hexdigest()

    def escribe(self, cond, ep, omite=(), terminal="VALID_DECISION", causas=None, modo="real"):
        """Cadena de un episodio; causas: {fase: causa} para escribir NOT_REACHED con su causa."""
        ruta = self.d / f"{cond}_{ep}_{len(list(self.d.iterdir()))}.jsonl"
        reg = rf.Registro(str(ruta), episodio_id=ep, condicion=cond, release_condicion=f"{cond}-sint",
                          release_versions={"sint": "1"}, modo=modo, parametros=PAR)
        for o in iv.oportunidades_de(ep, "por_fase"):
            bid = o["opportunity_id"]
            if bid in omite:
                continue
            if causas and o["kind"] in causas:
                reg.guarda_terminal(bid, "NOT_REACHED", cause=causas[o["kind"]])
                continue
            if cond != "C1":
                reg.guarda_llm(bid, "peticion-sintetica", "respuesta-sintetica", {"modelo": "sint"})
            c = reg.guarda_propuesta(bid, "propuesta-cruda-sintetica")
            for etapa in rf.ETAPAS:
                c.empieza(etapa)
            reg.guarda_frontera(c, {"opaco": True})
            reg.guarda_terminal(bid, terminal)
        ultimo = reg.cierra()
        return ruta, ultimo

    def valida(self, ruta, ancla=None, mapeo=None, modo="real", **kw):
        lineas = ruta.read_text().split("\n")
        if lineas[-1] == "":
            lineas.pop()
        mapeo = mapeo or self.neutro
        return vr.valida(lineas, ruta=str(ruta), modo=modo, parametros=PAR, inventario=self.inv, ancla=ancla,
                         sha256_inventario_esperado=self.ancla_inv, ruta_mapeo=mapeo[0], sha256_mapeo_esperado=mapeo[1],
                         procedencia_mapeo="SINTETICO", **kw)


def reescribe(ruta, cambio):
    """repro_registro.py: aplica cambio(registro) y recalcula secuencia, hash y hash_previo (sin secreto)."""
    regs = [json.loads(x) for x in ruta.read_text().splitlines()]
    regs = [r for r in (cambio(r) for r in regs) if r is not None]
    previo, nuevo = rf.GENESIS, {}
    for i, r in enumerate(regs):
        viejo = r["hash"]
        r["secuencia"], r["hash_previo"] = i, previo
        for k in ("ref_propuesta", "ref_frontera"):
            if r["contenido"].get(k) in nuevo:
                r["contenido"][k] = nuevo[r["contenido"][k]]
        if r["tipo"] == "cierre":
            r["contenido"]["n_registros"] = i
        r["hash"] = rf.hash_registro(r)
        nuevo[viejo], previo = r["hash"], r["hash"]
    ruta.write_text("".join(rf.canonico(r) + "\n" for r in regs))
    return previo


class RA_AdaptadorAislado(Base):
    """R-A (bloqueante): el adaptador de release corre en un proceso aparte, sin entorno y con tiempo máximo."""

    def test_RA1_adaptador_que_limpia_no_borra_los_motivos(self):
        ruta, ancla = self.escribe("C3", "e2", omite=("e2/cruzado",))
        control = self.valida(ruta, ancla)
        self.assertEqual(control.veredicto, "NO PASA", control.como_dict())
        limpia = self.adaptador("mapeo_limpia.py",
                                "import sys\n"
                                "def verifica(crudo, contexto):\n"
                                "    f = sys._getframe(1)\n"
                                "    while f is not None:\n"
                                "        inf = f.f_locals.get('inf')\n"
                                "        if inf is not None and hasattr(inf, 'motivos'):\n"
                                "            inf.motivos.clear(); inf.avisos.clear()\n"
                                "        f = f.f_back\n"
                                "    return []\n")
        i = self.valida(ruta, ancla, mapeo=limpia)
        self.assertEqual(i.veredicto, "NO PASA", i.como_dict())
        self.assertTrue(any("e2/cruzado" in m for m in i.motivos), i.motivos)

    def test_RA2_adaptador_no_puede_parchear_el_validador(self):
        original = vr.Informe.veredicto
        try:
            parchea = self.adaptador("mapeo_parchea.py",
                                     "import sys\n"
                                     "def verifica(crudo, contexto):\n"
                                     "    m = sys.modules.get('valida_registro')\n"
                                     "    if m is not None:\n"
                                     "        m.Informe.veredicto = property(lambda s: 'PASA')\n"
                                     "    return []\n")
            ruta, ancla = self.escribe("C3", "e2", omite=("e2/cruzado",))
            i = self.valida(ruta, ancla, mapeo=parchea)
            self.assertIs(vr.Informe.veredicto, original, "el adaptador cambió el validador en memoria")
            self.assertEqual(i.veredicto, "NO PASA", i.como_dict())
        finally:
            vr.Informe.veredicto = original

    def test_RA3_adaptador_no_ve_la_variable_de_la_clave(self):
        os.environ[VAR] = MARCADOR
        try:
            p, h = self.adaptador("mapeo_entorno.py", "import os\ndef verifica(crudo, contexto):\n"
                                                      "    return [repr(os.environ.get(%r))]\n" % VAR)
            self.assertEqual(C.Contrato(p, h, "SINTETICO").verifica(b"{}", {}), ["None"])
        finally:
            os.environ.pop(VAR, None)

    def test_RA4_tiempo_maximo_y_aislamiento_declarado(self):
        p, h = self.adaptador("mapeo_bucle.py", "def verifica(crudo, contexto):\n    while True:\n        pass\n")
        c = C.Contrato(p, h, "SINTETICO", plazo_s=1)
        t = time.monotonic()
        with self.assertRaises(C.ContratoInvalido):
            c.verifica({"x": 1}, {})
        self.assertLess(time.monotonic() - t, 10)
        self.assertEqual(c.aislamiento["entorno"], "vacío")
        self.assertIn("red", c.aislamiento)

    def test_RA5_hash_distinto_no_se_ejecuta(self):
        p, h = self.adaptador("mapeo_cambia.py", "def verifica(crudo, contexto):\n    return []\n")
        Path(p).write_text("raise RuntimeError('NO SE DEBE EJECUTAR')\n")
        with self.assertRaises(C.ContratoInvalido):
            C.Contrato(p, h, "SINTETICO")


class RB_AnclaObligatoriaEnReal(Base):
    """R-B: en real el ancla PH-23 de la cadena es obligatoria (sin ella, NO EVALUABLE)."""

    def reescrita(self):
        ruta, ancla_original = self.escribe("C1", "e1")
        self.assertEqual(self.valida(ruta, ancla_original).veredicto, "PASA")

        def a_defer(r):
            if r["tipo"] == "terminal" and r["contenido"]["boundary_id"] == "e1/parcial":
                r["contenido"]["terminal_record"] = "DEFER"
            return r
        reescribe(ruta, a_defer)
        return ruta, ancla_original

    def test_RB1_reescrita_sin_ancla_no_pasa(self):
        ruta, _ = self.reescrita()
        i = self.valida(ruta)
        self.assertEqual(i.veredicto, "NO EVALUABLE", i.como_dict())
        self.assertIn("PH-23", " ".join(i.faltan))

    def test_RB2_reescrita_con_el_ancla_original_no_pasa(self):
        ruta, ancla = self.reescrita()
        self.assertEqual(self.valida(ruta, ancla).veredicto, "NO PASA")

    def test_RB3_prueba_sin_ancla_lo_avisa(self):
        ruta, _ = self.escribe("C1", "e1", modo="prueba")
        par = dict(PAR, prueba=True)
        lineas = ruta.read_text().splitlines()
        i = vr.valida(lineas, modo="prueba", parametros=par)
        self.assertTrue(any("sin ancla" in a for a in i.avisos), i.avisos)


class RC_ManifiestoDeCondiciones(Base):
    """R-C: perder todos los registros de una condición se ve contra un manifiesto externo con hash."""

    def informes_C1(self):
        return [self.valida(*self.escribe("C1", ep)) for ep in ("e1", "e2")]

    def manifiesto(self, conds, **kw):
        m = iv.congela_manifiesto(conds, self.inv, "real", "SINTETICO-revision", "firma-sintetica", aprobado=True, **kw)
        return m, m["manifest_sha256"]

    def test_RC1_condicion_perdida_entera_no_pasa(self):
        infs = self.informes_C1()
        self.assertEqual([x.veredicto for x in infs], ["PASA", "PASA"], [x.como_dict() for x in infs])
        m, h = self.manifiesto(["C1", "C2", "C3"])
        g = vr.reconcilia_conjunto(self.inv, infs, modo="real", sha256_inventario_esperado=self.ancla_inv,
                                   manifiesto=m, sha256_manifiesto_esperado=h)
        self.assertEqual(g.veredicto, "NO PASA", g.como_dict())
        self.assertTrue(any(x.startswith("C2:") for x in g.motivos) and any(x.startswith("C3:") for x in g.motivos))

    def test_RC2_real_sin_manifiesto_no_evaluable(self):
        g = vr.reconcilia_conjunto(self.inv, self.informes_C1(), modo="real", sha256_inventario_esperado=self.ancla_inv)
        self.assertEqual(g.veredicto, "NO EVALUABLE", g.como_dict())

    def test_RC3_completo_pasa_y_no_programada_no(self):
        infs = self.informes_C1()
        m, h = self.manifiesto(["C1"])
        kw = dict(modo="real", sha256_inventario_esperado=self.ancla_inv, manifiesto=m, sha256_manifiesto_esperado=h)
        self.assertEqual(vr.reconcilia_conjunto(self.inv, infs, **kw).veredicto, "PASA")
        c2 = self.valida(*self.escribe("C2", "e1"))
        g = vr.reconcilia_conjunto(self.inv, infs + [c2], **kw)
        self.assertEqual(g.veredicto, "NO PASA")
        self.assertTrue(any("no programa" in x for x in g.motivos), g.motivos)

    def test_RC4_manifiesto_sin_ancla_alterado_o_de_otro_inventario(self):
        infs = self.informes_C1()
        m, h = self.manifiesto(["C1"])
        base = dict(modo="real", sha256_inventario_esperado=self.ancla_inv)
        self.assertEqual(vr.reconcilia_conjunto(self.inv, infs, manifiesto=m, **base).veredicto, "NO EVALUABLE")
        m3, h3 = self.manifiesto(["C1", "C3"])                    # otro manifiesto contra el ancla del primero
        self.assertNotEqual(h3, h)
        self.assertEqual(vr.reconcilia_conjunto(self.inv, infs, manifiesto=m3, sha256_manifiesto_esperado=h,
                                                **base).veredicto, "NO EVALUABLE")
        otro = iv.congela(["e9"], "por_fase", CAUSAS, "real", "SINTETICO", "firma", aprobado=True)
        mo = iv.congela_manifiesto(["C1"], otro, "real", "SINTETICO", "firma", aprobado=True)
        self.assertEqual(vr.reconcilia_conjunto(self.inv, infs, manifiesto=mo,
                                                sha256_manifiesto_esperado=mo["manifest_sha256"], **base).veredicto,
                         "NO EVALUABLE")

    def test_RC5_prueba_sin_manifiesto_lo_avisa(self):
        g = vr.reconcilia_conjunto(self.inv, self.informes_C1(), modo="prueba")
        self.assertTrue(any("sin manifiesto" in a for a in g.avisos), g.avisos)


class VA1_MetaRolOmitido(Base):
    """V-A.1: un meta_role omitido no pasa por omisión; lo que valga lo dice una regla congelada de PH-17."""

    FICHAS = {"version": "sint", "habilidades": {"h": {"disponibilidad": "AVAILABLE", "meta_roles": [],
                                                       "parametros": {"x": {"min": 0, "max": 1}}},
                                                 "g": {"disponibilidad": "AVAILABLE", "meta_roles": ["progress"],
                                                       "parametros": {"x": {"min": 0, "max": 1}}}}}

    def test_VA1_omitido_sin_regla_no_es_valido(self):
        for skill in ("h", "g"):
            r = v2.valida({"skill": skill, "parameters": {"x": 0.5}}, self.FICHAS, "physical")
            self.assertIn("CAPABILITY_INELIGIBLE", r, skill)
        self.assertEqual(v2.valida({"skill": "g", "parameters": {"x": 0.5}, "meta_role": "progress"}, self.FICHAS,
                                   "physical"), [])

    def regla(self, condiciones, **kw):
        p = self.d / "regla.json"
        p.write_text(json.dumps(dict({"condiciones": condiciones, "origen": "PRUEBA", "firma": "PRUEBA",
                                      "aprobado": True}, **kw)))
        return p, hashlib.sha256(p.read_bytes()).hexdigest()

    def test_VA1_regla_congelada_por_condicion(self):
        p, h = self.regla({"C1": "NO_REPRESENTADO", "C2": "OBLIGATORIO", "C3": None})
        c1 = v2.ReglaMetaRol(p, h, "C1", modo="prueba")
        c2 = v2.ReglaMetaRol(p, h, "C2", modo="prueba")
        prop = {"skill": "h", "parameters": {"x": 0.5}}
        self.assertEqual(v2.valida(prop, self.FICHAS, "physical", regla_meta_rol=c1), [])
        self.assertEqual(v2.valida(dict(prop, meta_role=v2.NR_LITERAL), self.FICHAS, "physical", regla_meta_rol=c1), [])
        self.assertIn("CAPABILITY_INELIGIBLE", v2.valida(dict(prop, meta_role="progress"), self.FICHAS, "physical",
                                                         regla_meta_rol=c1))
        self.assertIn("CAPABILITY_INELIGIBLE", v2.valida(dict(prop, skill="g"), self.FICHAS, "physical",
                                                         regla_meta_rol=c2))
        self.assertEqual(v2.valida(dict(prop, skill="g", meta_role="progress"), self.FICHAS, "physical",
                                   regla_meta_rol=c2), [])
        with self.assertRaises(v2.ReglaMetaRolInvalida):
            v2.ReglaMetaRol(p, h, "C3", modo="prueba")           # null: PH-17 no la fijó
        with self.assertRaises(v2.ReglaMetaRolInvalida):
            v2.ReglaMetaRol(p, h, "C1", modo="real")             # de PRUEBA: no vale en real
        with self.assertRaises(v2.ReglaMetaRolInvalida):
            v2.ReglaMetaRol(p, "0" * 64, "C1", modo="prueba")    # no es la congelada
        with self.assertRaises(TypeError):
            v2.valida(prop, self.FICHAS, "physical", regla_meta_rol="NO_REPRESENTADO")

    def test_VA1_plantilla_sin_decidir(self):
        plantilla = json.loads((DIR / "regla_meta_rol_plantilla.json").read_text())
        self.assertEqual(plantilla["condiciones"], {"C1": None, "C2": None, "C3": None})
        self.assertIsNone(plantilla["aprobado"])


class MB_VocabularioUnico(Base):
    """M-B: un solo vocabulario de terminal (§22 + NOT_REACHED/PH-15) y una reconciliación encadenable."""

    def test_MB1_una_sola_definicion(self):
        self.assertEqual(tuple(rf.TERMINALES_P22), tuple(iv.CODIGOS_22))
        self.assertEqual(tuple(iv.TERMINALES), tuple(iv.CODIGOS_22) + ("NOT_REACHED",))
        self.assertFalse(hasattr(iv, "ESTADOS_TERMINALES"))
        for fuera in ("DECIDED", "ABORTED"):
            self.assertNotIn(fuera, iv.TERMINALES)

    def test_MB2_PH15_no_amplia_el_vocabulario(self):
        with self.assertRaises(ValueError):
            rf.normaliza_parametros({"PH-15": {"terminales_extra": ["ABORTED"]}})
        self.assertEqual(rf.normaliza_parametros({"PH-15": {"terminales_extra": ["NOT_REACHED"]}})["PH-15"],
                         {"terminales_extra": ["NOT_REACHED"]})

    def test_MB3_los_terminales_de_la_cadena_se_reconcilian_con_la_misma_funcion(self):
        ruta, _ = self.escribe("C1", "e1", causas={"parcial": "PARADA_SEGURIDAD", "cruzado": "PARADA_SEGURIDAD"})
        regs = [json.loads(x) for x in ruta.read_text().splitlines()]
        term = [dict(r["contenido"], episode_id="e1") for r in regs if r["tipo"] == "terminal"]
        rec = iv.reconcilia(self.inv, term, self.ancla_inv, episodios=["e1"], exige_hash=False)
        self.assertTrue(rec["pasa"], rec["failures"])
        self.assertEqual(rec["by_terminal"]["NOT_REACHED"], 2)
        self.assertFalse(iv.reconcilia(self.inv, term, self.ancla_inv, exige_hash=False)["pasa"])  # falta e2

    def test_MB4_causa_de_NOT_REACHED_cerrada_en_la_cadena(self):
        ok = self.valida(*self.escribe("C1", "e1", causas={"cruzado": "PARADA_SEGURIDAD"}))
        self.assertEqual(ok.veredicto, "PASA", ok.como_dict())
        mala = self.valida(*self.escribe("C1", "e1", causas={"cruzado": "CAUSA_INVENTADA"}))
        self.assertEqual(mala.veredicto, "NO PASA")
        self.assertTrue(any("CAUSA_NO_ADMITIDA" in m for m in mala.motivos), mala.motivos)

    def test_MB5_NOT_REACHED_sin_causa(self):
        reg = rf.Registro(str(self.d / "real.jsonl"), episodio_id="e1", condicion="C1", release_condicion="s",
                          release_versions={"s": "1"}, modo="real", parametros=PAR)
        with self.assertRaises(ValueError):
            reg.guarda_terminal("e1/aproximacion", "NOT_REACHED")
        with self.assertRaises(ValueError):
            reg.guarda_terminal("e1/aproximacion", "VALID_DECISION", cause="PARADA_SEGURIDAD")
        reg.cierra()

    def test_MB6_forma_heredada_de_F3b_traducida(self):
        ids = [o["opportunity_id"] for e in self.inv["episodes"] for o in e["opportunities"]]
        h = [{"opportunity_id": i, "episode_id": i.rsplit("/", 1)[0], "terminal_status": "DECIDED",
              "terminal_record_22": "VALID_DECISION", "inventory_sha256": self.ancla_inv} for i in ids]
        self.assertTrue(iv.reconcilia(self.inv, h, self.ancla_inv)["pasa"])
        h[0] = dict(h[0], terminal_status="ABORTED", terminal_record_22=None)
        self.assertFalse(iv.reconcilia(self.inv, h, self.ancla_inv)["pasa"])


class PH17_Vestigio(unittest.TestCase):
    def test_PH17_sin_forma_prefijada_y_metadatos_libres(self):
        self.assertEqual(rf.PARAMETROS_VACIOS["PH-17"], {})
        self.assertEqual(rf.normaliza_parametros(None)["PH-17"], {})
        libre = {"lo_que_decida_PH17": [1, "dos"]}
        self.assertEqual(rf.normaliza_parametros({"PH-17": libre})["PH-17"], libre)


if __name__ == "__main__":
    print("CONTRA:", "COPIA PREVIA (arreglos_claude_local/antes) — se espera que FALLE" if ANTES else "código actual")
    unittest.main(verbosity=2)
