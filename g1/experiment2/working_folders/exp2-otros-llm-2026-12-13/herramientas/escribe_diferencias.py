#!/usr/bin/env python3
"""Escribe DIFERENCIAS.md de la adaptación: el diff exacto de cada fichero cambiado contra su original, qué se copió igual
(por sha256), qué se añadió, qué no se copió, y la prueba por huellas de que los originales no cambiaron
(huellas_ANTES.json frente a huellas_DESPUES.json). Sólo código y metadatos: no abre nada de las carpetas vetadas.
14-dic: el árbol de deepseek-v3.2 NO se recorre (corre en él una tanda real): sus ficheros se leen uno a uno por las rutas
relativas del árbol de qwen3-235b. Sección 8: la variante «sin_reasoning_effort» de qwen3-235b (diff contra deepseek-v3.2,
que es la adaptación del 13-dic), el diff del guion del ensayo y las huellas del 14-dic (huellas_ANTES_14dic.json frente a
huellas_DESPUES_14dic.json).
    escribe_diferencias.py"""
import difflib, hashlib, json, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent.parent
ORIG = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria")
MANTLE = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle")
R3REV = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/revision/tmp_arreglos/r3")
ALIAS = ("deepseek-v3.2", "qwen3-235b")
CAMBIADOS = ["relevo/mantle_r3.py", "relevo/relevo_mac.py", "tandas/lanza_tanda_c3.py", "plantillas/construye.py",
             "runtime/despliegue_r3/fase13c_g1sim.py"]
NUEVOS = {"runtime/despliegue_r3/ACTA_R3.json": "escrita por acta_r3.py escribe en el despliegue del alias (huecos: liberación y "
                                                "calibración)",
          "tandas/real/entradas_S1c/suficiencia_S1c.json": "REGENERADA desde el código (herramientas/regenera_entradas.sh); "
                                                           "huella = la fijada en construye.SUFICIENCIA_S1C",
          "tandas/real/entradas_S1e/suficiencia_S1e.json": "REGENERADA desde el código; huella = la fijada en "
                                                           "construye.SUFICIENCIA_S1E",
          "tandas/real/entradas_S1/suficiencia_S1.json": "REGENERADA (comun/suficiencia_v1.py); huella = la de la ronda 3 "
                                                         "(a9bfadc2…, comparada sólo por sha256)",
          "tandas/real/entradas_S1/conflicto_S1.json": "REGENERADA (comun/conflicto.py); huella = la de la ronda 3 "
                                                       "(8a835423…, comparada sólo por sha256)"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def diff(a, b, na, nb):
    return "".join(difflib.unified_diff(Path(a).read_text(encoding="utf-8").splitlines(True),
                                        Path(b).read_text(encoding="utf-8").splitlines(True), na, nb, n=2))


def arbol(r):
    return {str(p.relative_to(r)): sha(p) for p in sorted(r.rglob("*")) if p.is_file()
            and "ensayo_seco_" not in str(p.relative_to(r)) and "/real/S" not in "/" + str(p.relative_to(r)) and "/relevo/real/" not in "/" + str(p.relative_to(r))
            and "/congeladas/" not in "/" + str(p.relative_to(r)) + "/"}


def arbol_por_rutas(r, rels):
    """{ruta relativa: sha256} leyendo SÓLO esas rutas en r (sin recorrer r)."""
    return {rel: sha(r / rel) for rel in rels if (r / rel).is_file()}


CAMBIADOS_14DIC = ["relevo/mantle_r3.py", "relevo/relevo_mac.py", "tandas/lanza_tanda_c3.py"]
# 14-dic, mediodía (S1g, sección 9): construye.py y lanza_tanda_c3.py cambian en los DOS árboles. Las secciones 2 y 8 siguen
# describiendo lo de antes con las copias guardadas justo antes de tocarlos (tmp/*_antes_S1g.py).
CAMBIADOS_S1G = ["plantillas/construye.py", "tandas/lanza_tanda_c3.py"]
ANTES_S1G = {("deepseek-v3.2", "plantillas/construye.py"): N / "tmp" / "construye_antes_S1g.py",
             ("qwen3-235b", "plantillas/construye.py"): N / "tmp" / "construye_antes_S1g.py",
             ("deepseek-v3.2", "tandas/lanza_tanda_c3.py"): N / "tmp" / "lanza_tanda_c3_deepseek-v3.2_antes_S1g.py",
             ("qwen3-235b", "tandas/lanza_tanda_c3.py"): N / "tmp" / "lanza_tanda_c3_qwen3-235b_antes_S1g.py"}


def antes_s1g(alias, rel):
    """El fichero del árbol tal como estaba antes de S1g (la copia de tmp/ si lo cambió S1g; si no, el del árbol)."""
    return ANTES_S1G.get((alias, rel), N / alias / "maquinaria" / rel)


def main():
    A, D = json.loads((N / "huellas_ANTES.json").read_text()), json.loads((N / "huellas_DESPUES.json").read_text())
    out = ["# DIFERENCIAS · adaptación de la maquinaria de la ronda 3 a otros modelos (exp2-otros-llm-2026-12-13)", "",
           "Generado por `herramientas/escribe_diferencias.py`. Originales en sólo lectura: `%s` (ronda 3), `%s` (lanzadores de "
           "mantle). Hasta el 13-dic los dos árboles (`deepseek-v3.2/maquinaria`, `qwen3-235b/maquinaria`) eran el MISMO código byte "
           "a byte y el alias salía del nombre de la carpeta; el 14-dic por la mañana el de qwen3-235b cambia en %d ficheros para ir "
           "con la variante «sin_reasoning_effort» (sección 8), y a mediodía los DOS cambian, igual, en %d ficheros para la tanda "
           "S1g, la repetición de S1e con el mensaje de la A15 (sección 9). Las secciones 2 a 4 describen la adaptación del 13-dic "
           "(el árbol de deepseek-v3.2; los dos ficheros que cambia S1g, con su copia de antes de S1g)."
           % (ORIG, MANTLE, len(CAMBIADOS_14DIC), len(CAMBIADOS_S1G)), ""]
    tq = arbol(N / ALIAS[1] / "maquinaria")
    t = {ALIAS[1]: tq, ALIAS[0]: arbol_por_rutas(N / ALIAS[0] / "maquinaria", sorted(tq))}
    distintos = sorted(r for r in set(t[ALIAS[0]]) | set(t[ALIAS[1]]) if t[ALIAS[0]].get(r) != t[ALIAS[1]].get(r))
    iguales_arboles = not distintos
    out += ["## 1. Los dos árboles", "", "- ficheros de código y entradas (sin ensayos ni salidas): %d en el de %s; en el de %s, "
            "leídos uno a uno por esas mismas rutas (no se recorre: corre en él una tanda real), %d." % (
                len(t[ALIAS[1]]), ALIAS[1], ALIAS[0], len(t[ALIAS[0]])),
            "- distintos entre los dos árboles: **%s** (los de la variante de qwen3-235b, sección 8; el 13-dic: ninguno)." % (
                ", ".join("`%s`" % r for r in distintos) or "ninguno"), ""]
    out += ["## 2. Ficheros cambiados (5), diff exacto contra el original", ""]
    for rel in CAMBIADOS:
        o, c = ORIG / rel, antes_s1g(ALIAS[0], rel)
        out += ["### `%s`" % rel, "", "- original `%s` sha256 `%s`" % (o, sha(o)),
                "- adaptado (deepseek-v3.2; el de qwen3-235b era igual hasta el 14-dic%s) sha256 `%s`%s" % (
                    ", y en este fichero lo sigue siendo" if rel not in CAMBIADOS_14DIC else ": ver la sección 8", sha(c),
                    " (`tmp/%s`, la copia de antes de S1g; lo de S1g, en la sección 9)" % c.name if rel in CAMBIADOS_S1G else ""),
                "", "```diff",
                diff(o, c, "original/" + rel, "adaptado/" + rel).rstrip("\n"), "```", ""]
    out += ["## 3. Ficheros añadidos en cada árbol (no están en la copia del original)", ""]
    for rel, que in NUEVOS.items():
        p = N / ALIAS[0] / "maquinaria" / rel
        out.append("- `%s` · sha256 `%s` · %s" % (rel, sha(p) if p.exists() else "NO EXISTE", que))
    out += ["", "## 4. Ficheros copiados SIN cambios (sha256 igual al original)", ""]
    copiados = sorted(r for r in t[ALIAS[0]] if r not in CAMBIADOS and r not in NUEVOS)
    malos = [r for r in copiados if not (ORIG / r).is_file() or sha(ORIG / r) != t[ALIAS[0]][r]]
    out.append("- %d ficheros; distintos del original: %s" % (len(copiados), malos or "ninguno"))
    out += ["", "<details><summary>lista</summary>", ""] + ["- `%s` `%s`" % (t[ALIAS[0]][r][:16], r) for r in copiados] + \
           ["", "</details>", ""]
    out += ["## 5. Lo que NO se copió (a propósito)", "",
            "- salidas y artefactos de Kimi: `tandas/real/`, `tandas/congeladas/`, `tandas/apartadas_S1e_2026-12-08/`, "
            "`relevo/real/`, `relevo/config/` (la derivada con techo de Kimi), los `MANIFIESTO.txt` de `tandas/` y `relevo/`, "
            "`plantillas/muestras/` (llevan texto montado con la v2), `pruebas/*/seco/`, `pruebas/relevo/RESULTADO.txt`, "
            "`*.antes_a19`, `pruebas/comun/tmp_d2b_sintetico`;",
            "- del despliegue `runtime/despliegue_r3/`: `liberacion_v2.json` y `calibracion_S3.json` (las congeladas de Kimi), "
            "su `ACTA_R3.json` y su `MANIFIESTO.txt`, `salidas/`, `relevo/`, `__pycache__/`;",
            "- `runtime/ACTA_R3_antes_*.json` y cualquier otro fichero de `runtime/` que no sea código o condiciones.", ""]
    out += ["## 6. Herramientas de la carpeta (fuera de los árboles)", ""]
    g1, g1o = N / "herramientas" / "genera_suficiencia_S1c.py", R3REV / "s1c" / "a5" / "genera_suficiencia_S1c.py"
    g2, g2o = N / "herramientas" / "genera_suficiencia_S1e.py", R3REV / "s1e" / "genera_suficiencia_S1e.py"
    out += ["- `herramientas/genera_suficiencia_S1e.py`: copia SIN cambios de `%s` (igual: %s)." % (g2o, sha(g2) == sha(g2o)),
            "- `herramientas/genera_suficiencia_S1c.py`: copia de `%s` con UN cambio (lee la entrada de S1 regenerada en vez de la "
            "de `maquinaria/tandas/real/entradas_S1/` del original):" % g1o, "", "```diff",
            diff(g1o, g1, "original/genera_suficiencia_S1c.py", "copia/genera_suficiencia_S1c.py").rstrip("\n"), "```", ""]
    for a in ALIAS:
        l0, l1 = MANTLE / a / ("lanza_%s.py" % a), N / "lanzadores_ensayo" / a / ("lanza_%s.py" % a)
        out += ["- `lanzadores_ensayo/%s/lanza_%s.py` (sha256 `%s`): lo que escribiría hoy `prepara_modelo.py --modelo` en su "
                "sitio; contra el de `%s` (sha256 `%s`):" % (a, a, sha(l1), l0, sha(l0)), "", "```diff",
                diff(l0, l1, "c2c3_mantle/%s/lanza_%s.py" % (a, a), "lanzadores_ensayo/%s/lanza_%s.py" % (a, a)).rstrip("\n"),
                "```", "", "  y `config/` (9 configuraciones + VARIANTES.json) byte a byte igual: %s." % all(
                    sha(f) == sha(l1.parent / "config" / f.name) for f in (l0.parent / "config").iterdir() if f.is_file()), ""]
    out += ["## 7. Prueba de que los originales no cambiaron", "",
            "`herramientas/huellas.py` antes de copiar nada (`huellas_ANTES.json`, %s) y al acabar (`huellas_DESPUES.json`, %s): "
            "sha256, tamaño y mtime de %d rutas (la maquinaria de la ronda 3 entera, la cabecera de la ronda y sus eventos, "
            "`c2c3_mantle` entero, el código anclado —corre_llm, llm_comun, escalera, arnes_api—, y `tope.json`, `gasto.jsonl` y "
            "`con_bedrock.sh` del libro). Las rutas con una subcadena vetada se apuntan como VETADA y no se abren." % (
                A.get("cuando"), D.get("cuando"), len(A.get("huellas", {}))), ""]
    ra, rd = A.get("huellas", {}), D.get("huellas", {})
    cambian = sorted(k for k in set(ra) | set(rd) if ra.get(k) != rd.get(k))
    out.append("- rutas que cambian entre ANTES y DESPUÉS: **%d**" % len(cambian))
    for k in cambian[:40]:
        out.append("  - `%s`: antes %s · después %s" % (k, json.dumps(ra.get(k))[:120], json.dumps(rd.get(k))[:120]))
    out.append("- cerrojo `.corre_mantle.cerrojo` en c2c3_mantle: antes %s · después %s" % (ra.get("__cerrojo_real_mantle_existe"), rd.get("__cerrojo_real_mantle_existe")))
    out.append("")
    # ---------------------------------------------------------------- 8 · 14-dic · variante de qwen3-235b
    out += ["## 8. 14-dic · variante de qwen3-235b («sin_reasoning_effort»)", "",
            "Encargo del coordinador del 14-dic: la sonda de qwen3-235b por el arnés con la «pleno» dio TIMEOUT a los 1800 s y con "
            "la variante «sin_reasoning_effort» pasó (09:59, HTTP 200); toda la cadena de qwen3-235b (tandas S1e y S3, y el relevo) "
            "va con esa variante. La configuración es `c2c3_mantle/qwen3-235b/config/config_mantle_qwen3-235b.sin_reasoning_effort"
            ".json`, sha256 `%s` (medido aquí); frente a la pleno sólo cambia la decodificación (sin `reasoning_effort`) y sus "
            "notas `_variante` y `_ajustes_mantle`: mismo límite (65 536), temperatura 1, top_p 1 y `tiempo_espera_s` 1800. La "
            "variante se declara en UN sitio: la cuarta columna de `MODELOS_R3` en `relevo/mantle_r3.py` (deepseek-v3.2 sigue "
            "con «pleno»); `CONFIG_PLENO` conserva el nombre y apunta a la configuración de esa variante. El árbol de "
            "deepseek-v3.2 NO se ha editado: el código del 14-dic, copiado allí, haría lo mismo que hoy (su fila dice «pleno»), "
            "pero eso no se ha hecho ni ensayado." % sha(MANTLE / "qwen3-235b" / "config" /
                                                     "config_mantle_qwen3-235b.sin_reasoning_effort.json"), ""]
    for rel in CAMBIADOS_14DIC:
        a0, a1 = antes_s1g(ALIAS[0], rel), antes_s1g(ALIAS[1], rel)
        out += ["### `%s`" % rel, "", "- deepseek-v3.2 (la adaptación del 13-dic) sha256 `%s` · original de la ronda 3 sha256 `%s`"
                % (sha(a0), sha(ORIG / rel)), "- qwen3-235b (14-dic, mañana) sha256 `%s`%s" % (
                    sha(a1), " (las dos, las copias de antes de S1g en `tmp/`; con S1g, sección 9)" if rel in CAMBIADOS_S1G else ""),
                "", "```diff",
                diff(a0, a1, "deepseek-v3.2/maquinaria/" + rel, "qwen3-235b/maquinaria/" + rel).rstrip("\n"), "```", ""]
    acta = N / ALIAS[1] / "maquinaria" / "runtime" / "despliegue_r3" / "ACTA_R3.json"
    dep = sorted(r for r in distintos if r.startswith("runtime/despliegue_r3/"))
    out += ["- el despliegue `runtime/despliegue_r3/` de qwen3-235b no cambia (%s): su `ACTA_R3.json` sigue siendo la del 13-dic, "
            "sha256 `%s`, y no se ha rehecho." % ("ficheros del despliegue distintos: %s" % dep if dep else "ningún fichero del "
                                                 "despliegue distinto del de deepseek-v3.2", sha(acta)),
            "- `pruebas/relevo/ensayo_relevo.py` NO se cambia: su l.76 toma `R.CONFIG_PLENO` (que ya es la de la variante) para "
            "los ayudantes que usa `ensayo_alias.py`; sus comprobaciones con «pleno» y `reasoning_effort` (l.470–472, l.1782–1784, "
            "l.2065–2067, y la l.2680 que nombra la config de kimi-k2.5) son de su propia batería, escrita para Kimi, que no corre "
            "aquí. `runtime/despliegue_r3/fase13c_g1sim.py` sólo nombra la «pleno» en un comentario (l.140: la espera de 1800 s, "
            "igual en la variante).",
            "- `lanzadores_ensayo/qwen3-235b/` no cambia: su `config/` ya llevaba, byte a byte, la de la variante (y las 9 "
            "configuraciones + VARIANTES.json siguen iguales a las de `c2c3_mantle/qwen3-235b/config/`: %s)." % all(
                sha(f) == sha(N / "lanzadores_ensayo" / "qwen3-235b" / "config" / f.name)
                for f in (MANTLE / "qwen3-235b" / "config").iterdir() if f.is_file()), ""]
    g0, g1_ = N / "tmp" / "ensayo_alias_13dic.py", N / "ensayo_alias.py"
    if g0.is_file():
        out += ["### `ensayo_alias.py` (el guion del ensayo, fuera de los árboles)", "",
                "Sigue valiendo para un árbol sin `R.VARIANTE` (el de deepseek-v3.2: «pleno»), pero el 14-dic sólo se ha corrido "
                "con qwen3-235b. Diff contra la versión del 13-dic (`tmp/ensayo_alias_13dic.py`, sha256 `%s`; la de hoy, `%s`):"
                % (sha(g0), sha(g1_)), "", "<details><summary>diff</summary>", "", "```diff",
                diff(g0, g1_, "ensayo_alias.py (13-dic)", "ensayo_alias.py (14-dic)").rstrip("\n"), "```", "", "</details>", ""]
    A2p, D2p = N / "huellas_ANTES_14dic.json", N / "huellas_DESPUES_14dic.json"
    if A2p.is_file() and D2p.is_file():
        A2, D2 = json.loads(A2p.read_text()), json.loads(D2p.read_text())
        ra2, rd2 = A2.get("huellas", {}), D2.get("huellas", {})
        c2 = sorted(k for k in set(ra2) | set(rd2) if ra2.get(k) != rd2.get(k))
        out += ["### Huellas de los originales el 14-dic", "",
                "Las mismas rutas que en la sección 7, antes de tocar nada (`huellas_ANTES_14dic.json`, %s, %d rutas) y al acabar "
                "(`huellas_DESPUES_14dic.json`, %s, %d rutas). Mientras tanto corría una tanda REAL de deepseek-v3.2 (no de este "
                "trabajo), que escribe en el libro y en su propio árbol; lo que cambia se lista tal cual:" % (
                    A2.get("cuando"), len(ra2), D2.get("cuando"), len(rd2)), "",
                "- rutas que cambian: **%d**" % len(c2)]
        for k in c2[:60]:
            out.append("  - `%s`: antes %s · después %s" % (k, json.dumps(ra2.get(k))[:100], json.dumps(rd2.get(k))[:100]))
        out.append("- cerrojo `.corre_mantle.cerrojo` en c2c3_mantle: antes %s · después %s" % (
            ra2.get("__cerrojo_real_mantle_existe"), rd2.get("__cerrojo_real_mantle_existe")))
        out.append("")
    out += seccion_s1g()
    (N / "DIFERENCIAS.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("DIFERENCIAS.md: %d líneas · árboles iguales %s · copiados distintos %s · rutas que cambian %d" % (
        len(out), iguales_arboles, malos or "ninguno", len(cambian)))


def _sin_cabecera(d):
    return [l for l in d.splitlines() if not l.startswith(("--- ", "+++ "))]


def seccion_s1g():
    """Sección 9 · 14-dic · repetición de S1 con el mensaje de la A15 (la tanda S1g)."""
    out = ["## 9. 14-dic · repetición de S1 con el mensaje de la A15", "",
           "Encargo del coordinador del 14-dic (mediodía), tras las tandas reales S1e E0 de los dos modelos (las dos PENDIENTE_E1, "
           "0 de 5): preparar y ensayar en seco, en los DOS árboles, una segunda tanda de la clase S1 cuyo mensaje es el de S1e con "
           "los cambios de la A15 §3 y ninguno más. Decisión de persona (Renxi por Adrián): «UNA repetición por modelo con el "
           "mensaje que dice 16, declarada. El primer intento se informa como es y no se reutiliza.» El mensaje de S1e preparado "
           "(`aa2611ab…`) era el de antes de la A15 (`mensaje_dice_a15` = False, «at least 22»), mientras que la herramienta y la "
           "validación ya aplicaban la A15 (`MIN_ZONA_S1E` = 16). La tanda nueva se llama **S1g** (S1f existe y la cierra la A23). "
           "Nada se ha llamado: sólo el servidor falso.", ""]
    # -- los ficheros cambiados
    out += ["### Ficheros cambiados (los dos árboles)", ""]
    for rel in CAMBIADOS_S1G:
        d = {a: diff(antes_s1g(a, rel), N / a / "maquinaria" / rel, "%s (antes de S1g)" % rel, "%s (S1g)" % rel) for a in ALIAS}
        iguales = _sin_cabecera(d[ALIAS[0]]) == _sin_cabecera(d[ALIAS[1]])
        out += ["#### `%s`" % rel, ""]
        for a in ALIAS:
            out.append("- %s: antes `%s` (`tmp/%s`) → ahora `%s`" % (a, sha(antes_s1g(a, rel)), antes_s1g(a, rel).name,
                                                                    sha(N / a / "maquinaria" / rel)))
        out += ["- el cambio (antes → ahora) es el mismo en los dos árboles, línea a línea: **%s**; entre los dos árboles el "
                "fichero %s" % (iguales, "es byte a byte igual" if sha(N / ALIAS[0] / "maquinaria" / rel) ==
                                sha(N / ALIAS[1] / "maquinaria" / rel) else "sólo difiere en la línea `VARIANTE` (sección 8)"),
                "", "<details><summary>diff (qwen3-235b; el de deepseek-v3.2, igual)</summary>", "", "```diff",
                d[ALIAS[1]].rstrip("\n"), "```", "", "</details>", ""]
    out += ["Lo que hace el cambio, en corto:",
            "- `construye.py`: `mensaje_c3_s1g` = `aplica_a15(mensaje_c3_s1e(...))`, comprueba `mensaje_dice_a15` y apunta en la "
            "procedencia los mínimos de la A15 (1 y 16) y la transformación; `--herramienta-s1g` en la línea de órdenes, "
            "excluyente con las demás `--herramienta-s1X`.",
            "- `lanza_tanda_c3.py`: `TANDAS[\"S1g\"] = dict(TANDAS[\"S1e\"], mensaje_a15=True, que=…)` (detrás de S1f en el orden "
            "de la clase S1, así que `intento_posterior(S1e)` la ve: preparada S1g, S1e no se autoriza, no se revalida ni se "
            "llama, A4 §5); el lector de la A11 la incluye; `e1_sin_a15` para S1g: el mensaje preparado tiene que decir la A15 "
            "(§3) y el E1 sólo tras un E0 comprobado con la zona de 16 (§2); sus anclas en real son las de S1e (A1–A15); "
            "`prepara S1g` pone `--herramienta-s1g` y borra la preparación si el mensaje no dice la A15; `revalida S1e` se "
            "niega si hay intento posterior.", ""]
    # -- el mensaje
    an = {a: json.loads((N / a / "analisis_S1g" / "analisis.json").read_text(encoding="utf-8")) for a in ALIAS
          if (N / a / "analisis_S1g" / "analisis.json").is_file()}
    if len(an) == 2:
        q = an[ALIAS[1]]
        mismos = {k: v for k, v in an[ALIAS[0]].items() if k != "alias"} == {k: v for k, v in q.items() if k != "alias"}
        fd = N / ALIAS[1] / "analisis_S1g" / "diff_mensaje_S1e_S1g.txt"
        out += ["### El mensaje de S1g (`herramientas/analiza_s1g.py ALIAS`, salidas en `<alias>/analisis_S1g/`)", "",
                "- mensaje_sha de S1e (el de E0): `%s` (%s); **de S1g: `%s`**" % (q["S1e_mensaje_sha"], q["S1e_es_el_de_E0"],
                                                                            q["S1g_mensaje_sha"]),
                "- igual en los dos árboles (analisis.json idéntico salvo el alias): **%s**; `diff_mensaje_S1e_S1g.txt` y "
                "`mensaje_S1g_sistema_y_usuario.sha256` iguales: %s" % (mismos, all(
                    sha(N / ALIAS[0] / "analisis_S1g" / f) == sha(N / ALIAS[1] / "analisis_S1g" / f)
                    for f in ("diff_mensaje_S1e_S1g.txt", "mensaje_S1g_sistema_y_usuario.sha256"))),
                "- `mensaje_dice_a15`: S1e %s, S1g %s · S1g == `aplica_a15(S1e)`: %s · S1g == S1e con las sustituciones de "
                "`CAMBIOS_S1E_A15` y `CAMBIO_S1E_A15_USUARIO` (cada vieja una vez, cada nueva una vez) y nada más: %s" % (
                    q["mensaje_dice_a15"]["S1e"], q["mensaje_dice_a15"]["S1g"], q["S1g_igual_a_aplica_a15_de_S1e"],
                    q["S1g_es_S1e_con_las_sustituciones_y_nada_mas"]),
                "- el cambio del usuario cae fuera de la tabla de eventos y de la v1: %s; el diff por líneas no toca datos: %s"
                % (q["cambio_del_usuario_fuera_de_datos_y_v1"], q["diff_lineas_sin_datos"]),
                "- tokens estimados: S1e %d (sistema %d + usuario %d) → S1g %d (sistema %d + usuario %d)" % (
                    q["tokens_estimados"]["S1e"]["total"], q["tokens_estimados"]["S1e"]["sistema"],
                    q["tokens_estimados"]["S1e"]["usuario"], q["tokens_estimados"]["S1g"]["total"],
                    q["tokens_estimados"]["S1g"]["sistema"], q["tokens_estimados"]["S1g"]["usuario"]),
                "- entradas: suficiencia de S1e `%s…`, conflicto `%s…` (el de la ronda: %s)" % (
                    q["suficiencia_S1e_sha"][:16], q["conflicto_sha"][:16], q["conflicto_es_el_de_la_ronda"]),
                "", "Los trozos que cambian, por palabras (difflib):", ""]
        for x in q["difflib_por_palabras"]:
            out.append("- `%s`" % json.dumps(x, ensure_ascii=False)[:400])
        out += ["", "<details><summary>diff por líneas del mensaje (nuestro texto)</summary>", "", "```diff",
                fd.read_text(encoding="utf-8").rstrip("\n"), "```", "", "</details>", "",
                "**Cifras y reglas del mensaje frente a la herramienta** (regla «estabilidad», `minimo_zona` 16): los campos "
                "de `s1` que dice el mensaje son los de `CAMPOS_S1E_A15`, en el mismo orden: %s; la herramienta con S1g da "
                "regla %s, `minimo_zona` %s, `minimo_permitidos` %s; los códigos que explica el mensaje están todos en la lista "
                "cerrada de la herramienta (de más: %s). Tras `aplica_a15` no queda ningún «22» en la prosa. El detalle, frase "
                "a frase, en `<alias>/analisis_S1g/frases_con_cifras_S1g.txt`." % (
                    q["campos_s1"]["iguales_y_en_orden"], q["herramienta_S1g"]["regla"], q["herramienta_S1g"]["minimo_zona"],
                    q["herramienta_S1g"]["minimo_permitidos"], q["codigos"]["del_mensaje_que_la_herramienta_no_tiene"] or
                    "ninguno"), ""]
    # -- los ensayos
    out += ["### Ensayo en seco (`ensayo_s1g.py ALIAS`, servidor falso, libro de prueba, sin red ni Llavero)", ""]
    for a in ALIAS:
        ds = sorted((N / a).glob("ensayo_s1g_2026*"))
        if not ds:
            out.append("- %s: sin ensayo" % a)
            continue
        s = (ds[-1] / "SALIDA.txt").read_text(encoding="utf-8").splitlines()
        pasa = sum(1 for l in s if l.startswith("[PASA]"))
        no = [l for l in s if l.startswith("[NO PASA]")]
        out.append("- %s: **%d de %d** comprobaciones, carpeta `%s/%s/` (SALIDA.txt, ORDENES.jsonl, logs/, "
                   "real_solo_lectura.json)%s" % (a, pasa, pasa + len(no), a, ds[-1].name,
                                                   "; NO PASAN: %s" % no if no else ""))
    out += ["", "Qué recorre: (0) en REAL y sólo leyendo, S1g en TANDAS, sus anclas (preregistro, dominio, A1–A15), su "
            "carpeta y su clave, `intento_posterior(S1e)` hoy (None: S1g sin preparar en real), el «estado» de "
            "`real/S1e/resultado_E0.json` y la reserva con el tope real; (1) S1e E0 que no pasa → PENDIENTE_E1 y su E1 negado "
            "(A15 §2); (2) prepara S1g: mensaje `b702ccc9…`, `aplica_a15` del de S1e; (3) S1e tras S1g: autoriza E0/E1, "
            "revalida y llama E1 negados, sin reserva; (4) S1g E0 → CONGELADA (6 peticiones, cuerpo de la variante del alias, "
            "la herramienta contesta con los campos de la A15, 16 y 1), en `tandas/congeladas/` con «tanda»: S1g; su E1 negado; "
            "(5) S3 preparada, autorizada y llamada sobre esa v2 → CONGELADA_S3; (6) otro escenario: S1g E0 sin acuerdo → "
            "PENDIENTE_E1 y `autoriza S1g E1` concedido (no se llama); (Z) tope y `con_bedrock.sh` reales iguales, ninguna "
            "fila nueva del libro real, `real/S1e` de los dos árboles igual fichero a fichero a las 12:06, sin `real/S1g`, y "
            "los servidores falsos parados por su PID.", ""]
    # -- huellas
    A3p, D3p = N / "huellas_ANTES_S1g.json", N / "huellas_DESPUES_S1g.json"
    if A3p.is_file() and D3p.is_file():
        A3, D3 = json.loads(A3p.read_text()), json.loads(D3p.read_text())
        ra3, rd3 = A3.get("huellas", {}), D3.get("huellas", {})
        c3 = sorted(k for k in set(ra3) | set(rd3) if ra3.get(k) != rd3.get(k))
        out += ["### Huellas de los originales (S1g)", "",
                "`huellas_ANTES_S1g.json` (%s, %d rutas) frente a `huellas_DESPUES_S1g.json` (%s, %d rutas): cambian **%d**. "
                "Y `huellas_realS1e_ANTES_S1g.json` (149 ficheros de `real/S1e` de los dos árboles: sha256, tamaño, mtime y "
                "modo) frente a lo que hay al acabar cada ensayo: iguales (comprobación Z del ensayo)." % (
                    A3.get("cuando"), len(ra3), D3.get("cuando"), len(rd3), len(c3))]
        for k in c3[:40]:
            out.append("  - `%s`: antes %s · después %s" % (k, json.dumps(ra3.get(k))[:100], json.dumps(rd3.get(k))[:100]))
        out.append("")
    out += ["### ACTA y anclas", "",
            "- `comun/` no se toca: `ACTA_R3.json` (que cubre la copia de `comun/` del despliegue, la sesión, el G1, el mapa y "
            "el rango) no cambia y no hay que rehacerla. `plantillas/` y `tandas/` no entran en el ACTA.",
            "- El relevo calcula en vivo la huella de `construye.py` (`montaje`): cambia en los manifiestos nuevos "
            "(`construye_py_sha256`), y no está fijada en ningún sitio.",
            "- En real S1g pide las mismas enmiendas que S1e (A1–A15, por `comprueba_enmiendas_s1e`): ningún fichero de "
            "enmienda nuevo es necesario para el código. La declaración de la repetición vive en "
            "`ENMIENDA_BRAZOS_OTROS_LLM_BORRADOR.md` (la adición de las 11:59), que no está anclada en el código, como la "
            "enmienda de los brazos.", ""]
    return out


if __name__ == "__main__":
    main()
