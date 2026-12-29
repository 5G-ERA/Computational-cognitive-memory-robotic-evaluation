#!/usr/bin/env python3
"""A5 (6-dic): la entrada de suficiencia de S1c con el mínimo de 71 (20 por cada 90 eventos), con el GUION Y EL CÓDIGO
CONGELADOS: comun/suficiencia_v1.py (716c98af…) y comun/suficiencia_validez.py (3de2eb2f…), los del preregistro v1 (§ de la
suficiencia), sin tocar un byte. Sin modelos ni red; con el venv c25 (scipy, para el MILP).

Cómo entra el mínimo sin tocarlos: suficiencia() pone en el JSON la constante de módulo MINIMO y llama a cota() y a
cota_milp() con su valor por defecto de `minimo`, que se fija al definirlas. Aquí se cambian esos, y sólo esos, a 71
(SV.MINIMO y el valor por defecto de `minimo` en SV.cota, SV._exhaustiva y SVV.cota_milp). Nada más.

    verifica   sin cambiar nada (20): tiene que salir, byte a byte, la entrada de S1 (a9bfadc2…): es el mismo guion
    genera S   con 71: compara con la de 20 lo que el mensaje informa (y para si cambia algo) y escribe S (canónico, 0444)
"""
import hashlib, inspect, json, os, sys, time
MAQ = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"
R3 = os.path.dirname(MAQ)
sys.path.insert(0, MAQ)
from comun import condiciones as CC, entradas as E, suficiencia_v1 as SV, suficiencia_validez as SVV   # noqa: E402

CONGELADO = {os.path.join(MAQ, "comun", "suficiencia_v1.py"): "716c98afef26fe5d6e311d907f11bdc0f03dffc85ac9aea4ee6f087533b1a792",
             os.path.join(MAQ, "comun", "suficiencia_validez.py"): "3de2eb2fdf020556d93a323084940e4e7751e01c3c4d0071052e7cc3757bfe1d"}
# COPIA OTROS-LLM (exp2-otros-llm-2026-12-13): la entrada de S1 (mínimo 20), REGENERADA con comun/suficiencia_v1.py sobre
# eventos_S1.jsonl en la carpeta de la adaptación, con la misma huella; no se abre la de maquinaria/tandas/real/ del original.
ENTRADA_S1 = (os.environ["SUFICIENCIA_S1_REGENERADA"],
              "a9bfadc2605a4da95836aa5d2c9a3ffaf360835dc1ce014acff2c643a884e5bd")
EVENTOS_S1 = (os.path.join(R3, "eventos", E.EVENTOS["S1"][0]), E.EVENTOS["S1"][1])
# lo que el mensaje informa de la suficiencia (construye.bloque_suficiencia): no puede cambiar con el mínimo
INFORMADO = ("clase", "bajo", "eventos", "sin_canal", "laser_desconocido", "exitos", "familia", "theta", "rho",
             "mejor_con_auditoria", "mejor_con_auditoria_con_validez", "basta_con_auditoria")


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def comprueba():
    for ruta, h in list(CONGELADO.items()) + [EVENTOS_S1, ENTRADA_S1]:
        if sha(ruta) != h:
            sys.exit("PARA: %s no tiene su sha256 fijado (%s…)" % (ruta, h[:12]))
    for m in (SV, SVV):
        if os.path.realpath(m.__file__) not in {os.path.realpath(r) for r in CONGELADO}:
            sys.exit("PARA: %s no es el fichero congelado" % m.__file__)


def eventos():
    with open(EVENTOS_S1[0], encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def con_minimo(f, minimo, antes):
    nombres = [p.name for p in inspect.signature(f).parameters.values()
               if p.default is not inspect.Parameter.empty and p.kind == p.POSITIONAL_OR_KEYWORD]
    d = list(f.__defaults__)
    i = nombres.index("minimo")
    if d[i] != antes:
        sys.exit("PARA: %s tiene minimo=%r por defecto, no %r" % (f.__name__, d[i], antes))
    d[i] = minimo
    f.__defaults__ = tuple(d)


def main(argv):
    comprueba()
    ev = eventos()
    t0 = time.time()
    if argv[:1] == ["verifica"]:
        o = SV.suficiencia(ev)
        h = CC.huella(o)
        print(json.dumps({"minimo": o["minimo_permitidos"], "huella": h, "igual_a_la_entrada_de_S1": h == ENTRADA_S1[1],
                          "segundos": round(time.time() - t0, 1)}, ensure_ascii=False))
        return 0 if h == ENTRADA_S1[1] else 1
    if len(argv) != 2 or argv[0] != "genera":
        print(__doc__)
        return 2
    destino = argv[1]
    if os.path.exists(destino):
        sys.exit("PARA: %s ya existe" % destino)
    with open(ENTRADA_S1[0], encoding="utf-8") as f:
        o20 = json.load(f)
    nuevo = E.MIN_PERMITIDOS_S1
    SV.MINIMO = nuevo
    for f in (SV.cota, SV._exhaustiva, SVV.cota_milp):
        con_minimo(f, nuevo, 20)
    o71 = SV.suficiencia(ev)
    seg = round(time.time() - t0, 1)
    cambia_informado = [k for k in INFORMADO if o71.get(k) != o20.get(k)]
    cambia_otro = [k for k in sorted(set(o20) | set(o71)) if k not in INFORMADO and o71.get(k) != o20.get(k)]
    print(json.dumps({"minimo": o71["minimo_permitidos"], "segundos": seg, "cambia_lo_informado": cambia_informado,
                      "cambia_lo_no_informado": cambia_otro,
                      "informado_71": {k: o71.get(k) for k in ("mejor_con_auditoria", "mejor_con_auditoria_con_validez",
                                                              "basta_con_auditoria", "laser_desconocido", "eventos")},
                      "no_informado": {k: [o20.get(k), o71.get(k)] for k in cambia_otro if k != "busqueda"}},
                     ensure_ascii=False))
    if cambia_informado or o71["minimo_permitidos"] != nuevo:
        print("PARA: cambia lo que el mensaje informa; no se escribe nada")
        return 3
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    b = CC.canon(o71).encode("utf-8")
    fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    with os.fdopen(fd, "wb") as f:
        f.write(b)
    h = sha(destino)
    if h != CC.huella(o71):
        sys.exit("PARA: el fichero escrito no tiene la huella del objeto")
    print(json.dumps({"escrito": destino, "sha256": h}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
