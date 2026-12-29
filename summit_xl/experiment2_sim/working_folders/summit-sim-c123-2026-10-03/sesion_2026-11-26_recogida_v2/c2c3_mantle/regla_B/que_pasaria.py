#!/usr/bin/env python3
"""Regla B (PROPUESTA) · ¿qué pasaría con una corrida YA HECHA de C2? · 28-nov-2026.

Valida otra vez, EN MEMORIA, las llamada_k.txt de una o más carpetas de corrida con DOS versiones de llm_comun (la de
antes y la de después de la regla B) e imprime SÓLO, por llamada, el CÓDIGO de validación con cada una, y los recuentos.
No imprime ni guarda motivos, textos, variables ni nada de las respuestas; no escribe nada en la carpeta de la corrida ni
en ningún otro sitio (salvo --salida, con lo mismo que imprime); no llama a ningún modelo y no hay red.

  que_pasaria.py --prep PREP_C2 --corrida CORRIDA [--corrida CORRIDA_2 …] [--antes DIR_LLM] [--despues DIR_LLM]
                 [--salida FICHERO.json]

Lee, de cada corrida: corrida.json (condición y número de llamadas), llamada_k.txt (la respuesta, que pasa por el
validador y no se imprime) y, si está, validacion.json (sólo «llm_comun_sha256» y el código de cada llamada, para decir
si los códigos de «antes» son los que quedaron apuntados). De la preparación: entrada.jsonl y caja_probada.json, como
`corre_llm.py valida`.

ESTE PROGRAMA SÓLO SE HA PROBADO CON UNA CORRIDA SINTÉTICA. Sobre las corridas reales lo decide Adrián: las diez salidas
viejas de C2 quedan como registro y NO se usan para la política, diga lo que diga este recuento.
"""
import argparse, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path

RB = Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def carga_copia(nombre, llm_dir):
    """(L, C) = llm_comun y corre_llm de UNA copia, atados entre sí (C.L es ESE llm_comun), cargados por su ruta."""
    llm_dir = Path(llm_dir).resolve()
    quita = ("llm_comun", "corre_llm")
    viejo = {k: sys.modules.pop(k, None) for k in quita}
    ruta0 = list(sys.path)

    def mod(alias, fichero, registra=None):
        spec = importlib.util.spec_from_file_location(alias, str(fichero))
        m = importlib.util.module_from_spec(spec)
        if registra:
            sys.modules[registra] = m
        spec.loader.exec_module(m)
        return m
    try:
        L = mod("llm_comun_" + nombre, llm_dir / "llm_comun.py", registra="llm_comun")
        C = mod("corre_llm_" + nombre, llm_dir / "corre_llm.py")
    finally:
        sys.path[:] = ruta0
        for k in quita:
            sys.modules.pop(k, None)
        for k, v in viejo.items():
            if v is not None:
                sys.modules[k] = v
    if C.L is not L:
        sys.exit("la copia %s no quedó atada a su propio llm_comun" % nombre)
    return L, C


def codigo(C, texto, ctx):
    """SÓLO el código. Una excepción que no sea el Rechazo del validador sale como EXCEPCION (sin su mensaje)."""
    try:
        return C.valida_uno("C2", texto, ctx)[0]["codigo"]
    except Exception:                                            # noqa: BLE001
        return "EXCEPCION"


def cuenta(xs):
    out = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prep", required=True)
    ap.add_argument("--corrida", action="append", required=True)
    ap.add_argument("--antes", default=str(RB / "staging_antes" / "llm"))
    ap.add_argument("--despues", default=str(RB / "staging" / "llm"))
    ap.add_argument("--salida")
    a = ap.parse_args()
    if a.salida and Path(a.salida).exists():
        sys.exit("%s ya existe: no se pisa" % a.salida)
    La, Ca = carga_copia("antes", a.antes)
    Ld, Cd = carga_copia("despues", a.despues)
    sa, sd = sha(La.__file__), sha(Ld.__file__)
    prep = Path(a.prep)
    man = json.loads((prep / "manifiesto.json").read_text(encoding="utf-8"))
    if man.get("cond") != "C2":
        sys.exit("la preparación es de %r: la regla B sólo toca C2" % man.get("cond"))
    ctx_a, ctx_d = Ca.contexto_c2(prep), Cd.contexto_c2(prep)
    out = {"que": "regla B (PROPUESTA): códigos de validación de C2 con el llm_comun de antes y con el de después; sólo códigos",
           "hecho": hora(), "llm_comun": {"antes": {"fichero": str(Path(La.__file__).resolve()), "sha256": sa},
                                          "despues": {"fichero": str(Path(Ld.__file__).resolve()), "sha256": sd}},
           "prep": {"ruta": str(prep.resolve()), "mensajes_sha256": man["ficheros"].get("mensajes.json")}, "corridas": []}
    print("que_pasaria · C2 · llm_comun antes %s… · después %s…" % (sa[:16], sd[:16]))
    tot_a, tot_d, tot_n = [], [], 0
    for c in a.corrida:
        corr = Path(c)
        info = json.loads((corr / "corrida.json").read_text(encoding="utf-8"))
        if info.get("cond") != "C2":
            sys.exit("%s: la corrida es de %r, no de C2" % (corr, info.get("cond")))
        if info.get("mensajes_sha256") != man["ficheros"].get("mensajes.json"):
            sys.exit("%s: la corrida no se hizo con los mensajes de esta preparación" % corr)
        n = int(info.get("n_llamadas", 5))
        filas = []
        for k in range(1, n + 1):
            f = corr / ("llamada_%d.txt" % k)
            if not f.exists():
                filas.append([k, "SIN_SALIDA", "SIN_SALIDA"])
                continue
            t = f.read_text(encoding="utf-8")
            filas.append([k, codigo(Ca, t, ctx_a), codigo(Cd, t, ctx_d)])
        apuntado = None
        vj = corr / "validacion.json"
        if vj.exists():
            v = json.loads(vj.read_text(encoding="utf-8"))
            cods = {int(r["k"]): r.get("codigo") for r in v.get("resultados") or []}
            apuntado = {"llm_comun_sha256": v.get("llm_comun_sha256"),
                        "es_el_de_antes": v.get("llm_comun_sha256") == sa, "es_el_de_despues": v.get("llm_comun_sha256") == sd,
                        "codigos_iguales_a_antes": [cods.get(k) for k, _, _ in filas] == [x for _, x, _ in filas],
                        "codigos_iguales_a_despues": [cods.get(k) for k, _, _ in filas] == [x for _, _, x in filas]}
        va, vd = [x for _, x, _ in filas], [x for _, _, x in filas]
        res = {"corrida": str(corr.resolve()), "modo": info.get("modo"), "llamadas": n,
               "por_llamada": [{"k": k, "antes": x, "despues": y} for k, x, y in filas],
               "validas_antes": va.count("OK"), "validas_despues": vd.count("OK"),
               "codigos_antes": cuenta(va), "codigos_despues": cuenta(vd), "validacion_json_de_la_corrida": apuntado}
        out["corridas"].append(res)
        print("\ncorrida: %s (modo %s)" % (corr, info.get("modo")))
        print("  k   %-22s %s" % ("antes", "después"))
        for k, x, y in filas:
            print("  %-3d %-22s %s" % (k, x, y))
        print("  válidas: antes %d de %d · después %d de %d" % (va.count("OK"), n, vd.count("OK"), n))
        print("  códigos antes: %s" % json.dumps(cuenta(va), ensure_ascii=False))
        print("  códigos después: %s" % json.dumps(cuenta(vd), ensure_ascii=False))
        if apuntado is not None:
            print("  validacion.json de la corrida: hecha con llm_comun %s… (%s); sus códigos %s los de «antes» y %s los de «después»"
                  % (str(apuntado["llm_comun_sha256"])[:16],
                     "el de antes" if apuntado["es_el_de_antes"] else ("el de después" if apuntado["es_el_de_despues"] else "OTRO"),
                     "SON" if apuntado["codigos_iguales_a_antes"] else "NO son",
                     "SON" if apuntado["codigos_iguales_a_despues"] else "NO son"))
        tot_a += va
        tot_d += vd
        tot_n += n
    out["total"] = {"llamadas": tot_n, "validas_antes": tot_a.count("OK"), "validas_despues": tot_d.count("OK"),
                    "codigos_antes": cuenta(tot_a), "codigos_despues": cuenta(tot_d)}
    print("\nTOTAL (%d corrida(s), %d llamadas): válidas antes %d · después %d" % (len(a.corrida), tot_n, tot_a.count("OK"),
                                                                                  tot_d.count("OK")))
    print("  códigos antes: %s" % json.dumps(cuenta(tot_a), ensure_ascii=False))
    print("  códigos después: %s" % json.dumps(cuenta(tot_d), ensure_ascii=False))
    print("(sólo recuentos: con las salidas viejas no se construye ninguna política; un consenso pide además lo que dice "
          "la escalera)")
    if a.salida:
        Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(a.salida).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
