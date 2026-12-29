#!/usr/bin/python3
"""Comprueba, SIN escribir ninguna autorización y SIN lanzar ningún relevo, las órdenes de relevo_g1.sh (G1 REAL) · 21-dic-2026.
Es comprueba_ordenes_relevos.py (Summit) con el lanzador del G1 (relevo_g1real_<brazo>.py) y la c_S3 en vez de la c_S1.

Para un brazo: carga su lanzador del G1 real (relevo_g1real_<brazo>.py, con los arreglos de hoy en memoria), sustituye en el
relevo las funciones que ESCRIBEN o LANZAN (autoriza, autoriza_cli, corre_lanza) por una que sólo comprueba, y le pasa la
orden exacta que imprime `IMPRIME=1 bash relevo_g1.sh …`. Así la orden pasa por el parser de verdad, y después por las
comprobaciones de sólo lectura que hace el relevo antes de escribir o lanzar: la configuración por su huella, la v2 y la
c_S3 congeladas por la suya (sin imprimir nada de dentro), las anclas, el preregistro, el dominio, el montaje, la sonda que
exige (Kimi: la que pasó con esa configuración; Opus y Luna: la de menos de 24 h), la carpeta del relevo y, en Kimi, el tope.
NO comprueba: la cuenta de Opus ni el encierro de Luna (eso lo mira el relevo al lanzar), ni nada que necesite Bedrock.
Uso: env -u MANTLE_ENSAYO /usr/bin/python3 -I -B comprueba_ordenes_relevos_g1.py BRAZO autoriza|lanza ORDEN…"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
W = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-real-llm-2026-12-18")
LANZ = {"kimi": "relevo_g1real_kimi.py", "claude-opus-cc": "relevo_g1real_opus.py", "gpt-luna-codex": "relevo_g1real_luna.py"}


def main():
    if os.environ.get("MANTLE_ENSAYO"):
        sys.exit("MANTLE_ENSAYO está puesto: esto comprueba el modo REAL")
    brazo, orden = sys.argv[1], sys.argv[2]
    argv = sys.argv[3:]
    i = next((k for k, x in enumerate(argv) if Path(x).name == LANZ[brazo]), None)
    if i is None or Path(argv[i]).resolve() != (W / LANZ[brazo]).resolve():
        sys.exit("la orden no es la del lanzador de %s" % brazo)
    if argv[:i] != ["/usr/bin/env", "-u", "MANTLE_ENSAYO", "/usr/bin/python3", "-u", "-I", "-B"]:
        sys.exit("la orden no empieza por «env -u MANTLE_ENSAYO /usr/bin/python3 -u -I -B»: %s" % argv[:i])
    argv = argv[i:]
    if argv[1] != orden:
        sys.exit("la orden es «%s», no «%s»" % (argv[1], orden))
    import importlib.util
    sys.path.insert(0, str(W))
    spec = importlib.util.spec_from_file_location("lanzador_comprobado", str(W / LANZ[brazo]))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)                     # importa relevo_g1real y aplica el arreglo de hoy (Opus, Luna) en memoria
    import relevo_g1real
    RM, R = relevo_g1real.carga(brazo)
    hecho = {}

    def comun(a):
        out = {}
        h = R.sha(a.config) if Path(a.config).is_file() else None
        out["config"] = "%s · sha256 %s" % (a.config, (h or "NO EXISTE")[:16])
        if getattr(R, "CLI_T", None):
            ok = Path(a.config).resolve() == Path(R.CONFIG_PLENO[0]).resolve() and h == R.CONFIG_PLENO[1]
            out["config_es_la_fijada"] = ok
            if not ok:
                raise R.Para("la configuración no es la que el relevo fija en memoria (%s…)" % R.CONFIG_PLENO[1][:12])
        else:
            out["config_nombre"] = RM.cual_config(a.config, h or "")[0]
        RM.entradas(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion)
        out["v2_y_c_S3"] = "pasan (huellas %s… y %s…)" % (a.sha_liberacion[:12], a.sha_calibracion[:12])
        for nombre, f in (("anclas", lambda: R.anclas_prueba(None, a.sha_liberacion, a.sha_calibracion)),
                          ("preregistro", lambda: R.comprueba_preregistro(None)),
                          ("dominio", lambda: R.comprueba_dominio(None))):
            mot = f()
            if mot:
                raise R.Para("%s: %s" % (nombre, mot))
            out[nombre] = "pasa"
        out["montaje"] = R.montaje(a.sha_liberacion, a.sha_calibracion)[1]
        out["raiz_del_relevo"] = str(RM.raiz(None))
        return out

    def autoriza(a):
        out = comun(a)
        if not (1 <= a.llamadas <= RM.LLAMADAS_MAX) or not (0.001 <= a.horas <= RM.HORAS_MAX):
            raise R.Para("límites fuera de rango")
        out["limites"] = "%d llamadas · %s h" % (a.llamadas, a.horas)
        out["palabras_de"] = a.palabras_de
        if not getattr(R, "CLI_T", None):
            n_cb = RM.anticipo(a.horas)
            cb = RM.CM.CARPETA_BEDROCK_REAL
            tope, precios = R.tope_de(cb)
            u = R.u_con_bedrock(precios)
            hecho_usd, _ = R.reservado(cb)
            out["kimi_gasto"] = "reservado %.3f $ de %.2f $ · quedan %.3f $ · anticipo de esta autorización %d × %.4f $" % (
                hecho_usd, tope, tope - hecho_usd, n_cb, u)
        hecho.update(out)

    def corre_lanza(a):
        out = comun(a)
        aut = Path(a.autorizacion).resolve()
        out["autorizacion_en_su_sitio"] = aut.parent == RM.raiz(None).resolve() and aut.name.startswith("AUTORIZACION_RELEVO_")
        out["carpeta_relevo"] = str(Path(a.local).resolve())
        carpeta = RM.carpeta_de(a, None)
        carpeta.comprueba()
        out["carpeta_relevo_existe"] = True
        out["PARAR_en_la_raiz"] = (RM.raiz(None) / RM.PARADA_MAC).exists()
        out["PARAR_RELEVO_en_la_carpeta"] = RM.PARADA_CARPETA in carpeta.nombres()
        if getattr(R, "CLI_T", None):
            cfg_d = json.loads(Path(a.config).read_text(encoding="utf-8"))
            ancla = R.sonda_vigente(None, a.sha_config, cfg_d)
            out["sonda"] = "vigente (menos de %d h), pasa, de esta configuración · modelo servido %s" % (
                R.VENTANA_SONDA_H, ancla or "(la CLI no lo dice)")
        else:
            RM.comprueba_config(a.config, a.sha_config, None)          # arnes_api.py comprueba-config: sin red
            RM.CM.comprueba_sonda_previa(R.K / "real", RM.sha_sonda(None), "real", "pleno")
            out["sonda"] = "la de C2 pasó con esta configuración (Kimi no pide edad)"
            cb = RM.CM.CARPETA_BEDROCK_REAL
            out["con_bedrock_sh_existe"] = (cb / "con_bedrock.sh").is_file()
        hecho.update(out)

    RM.autoriza = autoriza
    if hasattr(RM, "autoriza_cli"):
        RM.autoriza_cli = autoriza
    RM.corre_lanza = corre_lanza
    sys.argv = [argv[0]] + argv[1:]
    try:
        RM.main()
    except SystemExit as e:
        if e.code not in (None, 0):
            print(json.dumps({"brazo": brazo, "orden": orden, "PASA": False, "motivo": str(e.code)[:400]}, ensure_ascii=False))
            return 1
    ok = bool(hecho)
    print(json.dumps(dict({"brazo": brazo, "orden": orden, "PASA": ok}, **hecho), ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
