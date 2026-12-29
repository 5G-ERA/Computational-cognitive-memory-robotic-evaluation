#!/usr/bin/env python3
"""Herramientas del CAMINO DE LANZAMIENTO de la regla B (C2 con Kimi K2.5 por mantle) · 28-nov-2026.

Las usan las órdenes de regla_B/ORDENES_REGLA_B.txt. Ninguna llama a un modelo, a Bedrock ni a AWS; ninguna imprime nada
de una salida de un modelo. Cada una PARA (sale 3, con el motivo) si algo no cuadra, y entonces no deja nada a medias.

  regla_B_camino.py aplica           R1 · copia de seguridad de llm_comun.py vivo y, encima, el de staging
  regla_B_camino.py deshace          R1-DESHACER · vuelve a poner el llm_comun.py de antes (la copia de seguridad)
  regla_B_camino.py equivalencia-c3  R2 · C3_E0 copiada y vuelta a validar y consensuar con el validador nuevo: misma política
  regla_B_camino.py lanzador         R2b · el lanzador del alias fija ya el llm_comun.py nuevo y sus anclas casan
  regla_B_camino.py aparta-c2        R2e · huellas (sha256) de las corridas viejas de C2 y renombrado de su carpeta
  regla_B_camino.py compara-config   vía 2 · dos configuraciones del arnés piden lo mismo al modelo (sólo difieren apuntes)

Los sha no van escritos a mano: «llm_comun_despues» se LEE de regla_B/huellas_regla_B.json al ejecutar.
Todas las rutas tienen su valor por defecto (las de verdad) y se pueden dar por argumento: así se probaron, sobre copias
y árboles sintéticos dentro de regla_B/ensayo_seco/ (prueba_herramientas.sh).
"""
import argparse, contextlib, fcntl, hashlib, importlib.util, io, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent                     # regla_B/herramientas_B
RB = AQUI.parent
MANTLE = RB.parent                                         # c2c3_mantle
V2 = MANTLE.parent                                         # sesion_2026-11-26_recogida_v2
RAIZ = V2.parent                                           # summit-sim-c123-2026-10-03
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
LLM_VIVO, CORRE_LLM = F / "llm" / "llm_comun.py", F / "llm" / "corre_llm.py"
STAGING = RB / "staging" / "llm" / "llm_comun.py"
HUELLAS = RB / "huellas_regla_B.json"
SHA_ANTES = "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8"     # llm_comun.py vivo antes de la regla B
SUFIJO_COPIA = ".antes_20261128r"
ALIAS = "kimi-k2.5"
D = MANTLE / ALIAS
C3_E0 = D / "real" / "C3" / "corridas" / "C3_E0"
PREP_C3 = V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte"
SHA_POL_C3 = "a0ad764ab316d7cec30537c01e0a1e07f21c926dd535f7df420ba5672e9cdd04"    # politica_consenso_C3.json de Kimi K2.5
SHA_CFG_PLENO = "a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27"  # la configuración de la sonda y de C3
PY = "/usr/bin/python3"
RX_SHA = re.compile(r"[0-9a-f]{64}")


def para(motivo):
    print("PARAR · %s" % motivo, file=sys.stderr)
    sys.exit(3)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def huella(fichero, clave):
    """El valor de `clave` en huellas_regla_B.json, esté en el primer nivel o más adentro. Tiene que aparecer, ser un
    sha256 (64 hex) y, si aparece varias veces, ser siempre el mismo. Si no, PARA."""
    f = Path(fichero)
    if not f.is_file():
        para("no existe %s (lo escribe el otro encargo): sin él no se sabe qué sha tiene que quedar" % f)
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        para("%s no es JSON: %s" % (f, e))
    vistos = []

    def busca(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == clave:
                    vistos.append(v)
                busca(v)
        elif isinstance(x, list):
            for v in x:
                busca(v)
    busca(d)
    buenos = {v for v in vistos if isinstance(v, str) and RX_SHA.fullmatch(v)}
    if len(buenos) != 1 or len(buenos) != len({json.dumps(v) for v in vistos}):
        para("%s: «%s» no aparece, no es un sha256 o aparece con valores distintos (%d apariciones)" % (f, clave, len(vistos)))
    return buenos.pop()


def _pone(origen, destino):
    """Copia `origen` sobre `destino` de una vez (fichero temporal al lado + os.replace)."""
    tmp = destino.with_name(destino.name + ".tmp_reglaB")
    shutil.copyfile(origen, tmp)
    os.replace(tmp, destino)


# ------------------------------------------------------------------------------------------------ R1
def aplica(a):
    vivo, stg, hue = Path(a.vivo), Path(a.staging), Path(a.huellas)
    copia = Path(a.copia) if a.copia else vivo.with_name(vivo.name + SUFIJO_COPIA)
    for p in (vivo, stg):
        if not p.is_file():
            para("no existe %s" % p)
    antes = sha(vivo)
    if antes != a.sha_antes:
        para("el llm_comun.py vivo NO tiene el sha de antes de la regla B (%s…): tiene %s. No se copia nada"
             % (a.sha_antes[:8], antes))
    despues = huella(hue, "llm_comun_despues")
    if despues == antes:
        para("«llm_comun_despues» de %s es el sha de ANTES: no hay nada que aplicar" % hue)
    s = sha(stg)
    if s != despues:
        para("el llm_comun.py de staging (%s) no tiene el sha «llm_comun_despues» de %s (%s). No se copia nada" % (s, hue, despues))
    try:
        compile(stg.read_text(encoding="utf-8"), str(stg), "exec")           # en memoria: no escribe ningún .pyc
    except (SyntaxError, ValueError) as e:
        para("el llm_comun.py de staging no compila (%s). No se copia nada" % e)
    if copia.exists():
        para("ya existe la copia de seguridad %s: no se pisa. No se copia nada" % copia)
    shutil.copy2(vivo, copia)
    if sha(copia) != antes:
        para("la copia de seguridad %s no salió con el sha del vivo; el vivo NO se ha tocado" % copia)
    _pone(stg, vivo)
    fin = sha(vivo)
    if fin != despues:
        _pone(copia, vivo)
        para("tras copiar, el vivo tenía %s y no %s: se ha vuelto a poner el de antes (ahora %s)" % (fin, despues, sha(vivo)))
    print(json.dumps({"orden": "R1 aplica", "hecho": hora(), "vivo": str(vivo), "sha_antes": antes, "sha_despues": fin,
                      "copia_de_seguridad": str(copia), "copia_sha256": sha(copia), "staging": str(stg),
                      "huellas": str(hue)}, indent=1, ensure_ascii=False))


def deshace(a):
    vivo = Path(a.vivo)
    copia = Path(a.copia) if a.copia else vivo.with_name(vivo.name + SUFIJO_COPIA)
    if not copia.is_file():
        para("no existe la copia de seguridad %s: no hay con qué deshacer" % copia)
    if sha(copia) != a.sha_antes:
        para("la copia de seguridad %s no tiene el sha de antes de la regla B (%s…). No se toca nada" % (copia, a.sha_antes[:8]))
    era = sha(vivo) if vivo.is_file() else None
    _pone(copia, vivo)
    if sha(vivo) != a.sha_antes:
        para("tras deshacer, el vivo no tiene el sha de antes: MIRAR A MANO %s" % vivo)
    print(json.dumps({"orden": "R1 deshace", "hecho": hora(), "vivo": str(vivo), "tenia": era, "tiene": sha(vivo),
                      "copia_de_seguridad_que_se_queda": str(copia)}, indent=1, ensure_ascii=False))


# ------------------------------------------------------------------------------------------------ R2
def equivalencia_c3(a):
    """Sobre una COPIA de la corrida de C3 (la original no se toca): valida y consenso con el corre_llm.py vivo (que
    importa el llm_comun.py vivo). En pantalla, sólo los códigos y los sha256 de la política. Lo demás va a ficheros que
    no se abren."""
    origen, destino, prep, corre = Path(a.origen), Path(a.destino), Path(a.prep), Path(a.corre_llm)
    vivo = corre.with_name("llm_comun.py")
    if not a.sin_huellas:
        despues = huella(a.huellas, "llm_comun_despues")
        if sha(vivo) != despues:
            para("el llm_comun.py vivo (%s) no es el de la regla B (%s): R1 no está aplicada y esta comprobación no diría "
                 "nada" % (sha(vivo), despues))
    pol0 = origen / "politica_consenso_C3.json"
    if not pol0.is_file():
        para("no está %s" % pol0)
    h0 = sha(pol0)                                         # del original, sólo el sha
    if destino.exists():
        para("%s ya existe: la equivalencia se hace sobre una copia nueva (apártala o da otra --destino)" % destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(origen, destino)
    # G1 (revisión de proceso, 28-nov): la política, el consenso y la validación tienen que REHACERSE en la copia;
    # si se quedan los copiados, un consenso que no escribe política dejaría pasar el sha del fichero copiado.
    for nombre in ("politica_consenso_C3.json", "consenso.json", "validacion.json"):
        if (destino / nombre).exists():
            (destino / nombre).unlink()
    salidas = destino.parent
    base = ["/usr/bin/nice", "-n", "15", PY, "-B", str(corre)]
    resto = ["--cond", "C3", "--prep", str(prep), "--corrida", str(destino)]
    r = subprocess.run(base + ["valida"] + resto, capture_output=True, text=True)
    (salidas / "valida_salida.txt").write_text("rc=%d\n--- stdout ---\n%s\n--- stderr ---\n%s" % (r.returncode, r.stdout, r.stderr))
    if r.returncode != 0:
        para("corre_llm.py valida salió con rc %d sobre la copia (su salida, sin abrir, en %s)" % (r.returncode, salidas / "valida_salida.txt"))
    try:
        ult = json.loads([x for x in r.stdout.splitlines() if x.strip()][-1])
        validas, codigos = ult["validas"], ult["codigos"]
    except (ValueError, KeyError, IndexError):
        para("no se entiende lo que imprimió valida (en %s, sin abrir)" % (salidas / "valida_salida.txt"))
    r2 = subprocess.run(base + ["consenso"] + resto, capture_output=True, text=True)
    (salidas / "consenso_salida.txt").write_text("rc=%d\n--- stdout ---\n%s\n--- stderr ---\n%s" % (r2.returncode, r2.stdout, r2.stderr))
    pol1 = destino / "politica_consenso_C3.json"
    h1 = sha(pol1) if (r2.returncode == 0 and pol1.is_file()) else None
    igual = h1 == h0 == a.sha_politica
    print(json.dumps({"orden": "R2 equivalencia de C3", "hecho": hora(), "llm_comun_vivo_sha256": sha(vivo),
                      "validas": validas, "codigos": codigos, "rc_consenso": r2.returncode,
                      "politica_consenso_C3_sha256": {"copia_revalidada": h1, "original": h0, "esperado": a.sha_politica},
                      "MISMA_POLITICA": igual, "politica_rehecha_en_la_copia": pol1.is_file(), "copia": str(destino),
                      "no_se_abren": [str(salidas / "valida_salida.txt"), str(salidas / "consenso_salida.txt")]},
                     indent=1, ensure_ascii=False))
    if not igual:
        para("con el validador nuevo la política de C3 NO sale con el sha esperado: la regla B habría cambiado C3. "
             "Deshacer R1 (orden R1-DESHACER) y decírselo a Adrián")


# ------------------------------------------------------------------------------------------------ R2b
def lanzador(a):
    """¿El lanzador del alias fija ya el llm_comun.py vivo, y es el de la regla B? Y sus anclas, ¿casan? Sólo lee."""
    sys.path.insert(0, str(MANTLE / "guiones"))
    import mantle_comun as MC          # noqa: E402
    import corre_mantle as CM          # noqa: E402
    d = MC.dir_alias(a.alias)
    lanza = d / ("lanza_%s.py" % a.alias)
    spec = importlib.util.spec_from_file_location("lanzador_regla_B", str(lanza))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)                             # no lanza nada: main() sólo corre con __main__
    ancla = m.ANCLA
    vivo, anclado = sha(MC.LLM_COMUN), ancla["codigo"].get("llm_comun.py")
    despues = huella(a.huellas, "llm_comun_despues")
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            CM.comprueba_anclas(ancla, d, None)
        anclas = True
    except SystemExit:
        anclas = False
    pleno = ancla["configs"]["pleno"][1]
    if a.sha_config == "no-comparar":                      # vía 2 (alias nuevo): su «pleno» tiene otro sha (compara-config)
        a.sha_config = pleno
    todo = anclas and vivo == anclado == despues and pleno == a.sha_config
    print(json.dumps({"orden": "R2b lanzador", "hecho": hora(), "lanzador": str(lanza), "lanzador_sha256": sha(lanza),
                      "llm_comun": {"vivo": vivo, "fijado_en_el_lanzador": anclado, "llm_comun_despues_de_huellas": despues},
                      "anclas_casan": anclas, "si_no_casan_dice": err.getvalue().strip()[:400] or None,
                      "config_pleno": {"fijada_en_el_lanzador": pleno, "la_de_la_sonda_y_de_C3": a.sha_config,
                                       "igual": pleno == a.sha_config},
                      "LISTO": todo}, indent=1, ensure_ascii=False))
    if not todo:
        para("el lanzador de %s no está listo para la regla B (ver arriba): falta R1, falta preparar otra vez, o la "
             "configuración «pleno» ya no es la de la sonda" % a.alias)


# ------------------------------------------------------------------------------------------------ vía 2
def compara_config(a):
    """¿Dos configuraciones del arnés piden LO MISMO al modelo? Las claves que no empiezan por «_» (lo que el arnés usa:
    modelo, url, límite, decodificación, reintentos, plazos, cabeceras…) tienen que ser idénticas; las que empiezan por
    «_» son apuntes y pueden diferir (se dice cuáles). Sólo lee dos configuraciones; no son salidas de ningún modelo."""
    ca, cb = (json.loads(Path(x).read_text(encoding="utf-8")) for x in (a.a, a.b))
    distintas = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    de_peticion = [k for k in distintas if not k.startswith("_")]
    dentro = {}
    for k in distintas:
        if isinstance(ca.get(k), dict) and isinstance(cb.get(k), dict):
            dentro[k] = sorted(j for j in set(ca[k]) | set(cb[k]) if ca[k].get(j) != cb[k].get(j))
    print(json.dumps({"orden": "compara-config", "a": {"ruta": str(a.a), "sha256": sha(a.a)},
                      "b": {"ruta": str(a.b), "sha256": sha(a.b)}, "claves_distintas": distintas,
                      "distintas_dentro_de": dentro, "claves_de_la_peticion_distintas": de_peticion,
                      "MISMA_PETICION": not de_peticion}, indent=1, ensure_ascii=False))
    if de_peticion:
        para("las dos configuraciones NO piden lo mismo al modelo: difieren en %s" % de_peticion)


# ------------------------------------------------------------------------------------------------ R2e
def _huellas_arbol(raiz):
    out = {}
    for d, dirs, fichs in os.walk(raiz):
        dirs.sort()
        for x in sorted(fichs):
            p = Path(d) / x
            out[str(p.relative_to(raiz))] = [sha(p), p.stat().st_size]        # sólo el sha y el tamaño: no se abre nada más
    return out


def aparta_c2(a):
    """Las corridas viejas de C2 (base/corridas) pasan, ENTERAS y sin abrir, a base/<nombre>: un solo renombrado. Antes
    y después se calcula el sha256 de cada fichero; si no son los mismos, se deshace el renombrado."""
    base, registro = Path(a.base), Path(a.registro)
    origen, destino = base / "corridas", base / a.nombre
    if not origen.is_dir():
        para("no está %s: no hay nada que apartar (¿ya se apartó?)" % origen)
    if destino.exists():
        para("%s ya existe: no se pisa" % destino)
    if registro.exists():
        para("%s ya existe: no se pisa" % registro)
    hay = sorted(p.name for p in origen.iterdir())
    if hay != sorted(a.esperadas.split(",")):
        para("en %s hay %s y se esperaba %s: no se toca nada" % (origen, hay, sorted(a.esperadas.split(","))))
    if not a.sin_cerrojo:
        c = Path(a.cerrojo)
        if c.exists():
            with open(c, "r") as f:                         # sólo lectura: no cambia el fichero
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(f, fcntl.LOCK_UN)
                except OSError:
                    para("hay una orden de un lanzador de mantle en marcha (cerrojo %s): no se aparta nada ahora" % c)
    antes = _huellas_arbol(origen)
    listado = hashlib.sha256(json.dumps(antes, sort_keys=True).encode()).hexdigest()
    registro.parent.mkdir(parents=True, exist_ok=True)
    reg = {"que": "sha256 y tamaño de cada fichero de las corridas viejas de C2 (antes de la regla B), calculados ANTES "
                  "de renombrar su carpeta y comprobados DESPUÉS. Ninguno se abrió para otra cosa.",
           "hecho": hora(), "estaban_en": str(origen), "quedan_en": str(destino), "n_ficheros": len(antes),
           "sha256_del_listado": listado, "ficheros": antes}
    registro.write_text(json.dumps(reg, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.rename(origen, destino)
    despues = _huellas_arbol(destino)
    if despues != antes:
        os.rename(destino, origen)
        para("tras renombrar, los sha no son los mismos: se ha deshecho el renombrado (queda %s para mirar)" % registro)
    leeme = base / ("LEEME_%s.txt" % a.nombre)
    if not leeme.exists():
        leeme.write_text(
            "%s · regla B de C2 (DESVIACION_REGLA_B.md en c2c3_mantle/regla_B/)\n"
            "La carpeta %s/ es la carpeta corridas/ de C2 tal como quedó con el validador de antes de la regla B\n"
            "(las diez salidas de E0 y E1: 3 válidas de 10, escalera FALLIDA). Se renombró ENTERA, sin abrir ni cambiar\n"
            "ningún fichero: %d ficheros, con el mismo sha256 antes y después (%s, sha256 del listado %s).\n"
            "QUEDAN COMO REGISTRO y no se usan para la política.\n"
            "OJO: los ficheros de antes que citan rutas …/real/C2/corridas/C2_E0 o C2_E1 (escalera_C2/, escalera_C2_E1/,\n"
            "controles_22.json, INFORME_K25.md, los registros de logs/) hablan de ESTAS corridas, que ahora están en\n"
            "%s/. La carpeta corridas/ que hay ahora es de las llamadas NUEVAS de la regla B.\n"
            "Por qué se renombró: el lanzador de mantle sólo admite E0 en …/real/C2/corridas/C2_E0 y no pisa una corrida.\n"
            % (hora(), a.nombre, len(antes), registro, listado, a.nombre), encoding="utf-8")
    print(json.dumps({"orden": "R2e aparta las corridas viejas de C2", "hecho": hora(), "estaban_en": str(origen),
                      "quedan_en": str(destino), "carpetas": hay, "n_ficheros": len(antes), "mismos_sha_despues": True,
                      "sha256_del_listado": listado, "registro": str(registro), "leeme": str(leeme)},
                     indent=1, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="orden", required=True)
    for n in ("aplica", "deshace"):
        p = sp.add_parser(n)
        p.add_argument("--vivo", default=str(LLM_VIVO)); p.add_argument("--copia")
        p.add_argument("--sha-antes", default=SHA_ANTES, help="sólo para las pruebas")
        if n == "aplica":
            p.add_argument("--staging", default=str(STAGING)); p.add_argument("--huellas", default=str(HUELLAS))
    p = sp.add_parser("equivalencia-c3")
    p.add_argument("--origen", default=str(C3_E0)); p.add_argument("--destino", default=str(RB / "equivalencia_C3" / "C3_E0"))
    p.add_argument("--prep", default=str(PREP_C3)); p.add_argument("--corre-llm", default=str(CORRE_LLM))
    p.add_argument("--sha-politica", default=SHA_POL_C3); p.add_argument("--huellas", default=str(HUELLAS))
    p.add_argument("--sin-huellas", action="store_true", help="sólo para las pruebas: no exige que el vivo sea el de la regla B")
    p = sp.add_parser("lanzador")
    p.add_argument("--alias", default=ALIAS); p.add_argument("--huellas", default=str(HUELLAS))
    p.add_argument("--sha-config", default=SHA_CFG_PLENO, help="o «no-comparar» (vía 2: alias nuevo)")
    p = sp.add_parser("compara-config")
    p.add_argument("--a", required=True); p.add_argument("--b", required=True)
    p = sp.add_parser("aparta-c2")
    p.add_argument("--base", default=str(D / "real" / "C2")); p.add_argument("--nombre", default="corridas_antes_reglaB")
    p.add_argument("--registro", default=str(RB / "REGISTRO_corridas_C2_antes_reglaB.json"))
    p.add_argument("--esperadas", default="C2_E0,C2_E1"); p.add_argument("--cerrojo", default=str(MANTLE / ".corre_mantle.cerrojo"))
    p.add_argument("--sin-cerrojo", action="store_true", help="sólo para las pruebas")
    a = ap.parse_args()
    {"aplica": aplica, "deshace": deshace, "equivalencia-c3": equivalencia_c3, "lanzador": lanzador,
     "compara-config": compara_config, "aparta-c2": aparta_c2}[a.orden](a)


if __name__ == "__main__":
    main()
