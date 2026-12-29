#!/usr/bin/env python3
"""Tras una sonda que NO pasó: qué dijo el punto y qué variante toca probar, con su sha. Sin red · 28-nov-2026 (nuevo).

No se sabe qué parámetros acepta cada modelo por el punto bedrock-mantle [H]: la sonda prueba el nivel «pleno»
(max_completion_tokens 65 536, temperature 1.0, top_p 1.0, reasoning_effort high) y, si el punto la rechaza por un
parámetro, se quita SÓLO lo que rechace. Este guion lee sonda.json (el estado, el HTTP y el error del PROVEEDOR que
apuntó la sonda; no hay respuesta del modelo en una sonda rechazada) y VARIANTES.json del alias, y dice:

  PASO           la sonda pasó: seguir con la 2b.
  OTRA_VARIANTE  HTTP 400 que nombra uno o más de reasoning_effort / temperature / top_p → la variante sin ESOS campos;
                 HTTP 400 que habla de parámetros («unsupported parameter», «not supported»…) sin nombrar ninguno de
                 ésos → el nivel «minimo». Da la configuración, su sha256 y dónde están sus órdenes.
  PARAR          todo lo demás: un 400 que ni nombra un campo ni habla de parámetros (así fue el de Terra por
                 bedrock-runtime el 28-nov a las 17:06: «Operation not allowed»); el error nombra max_completion_tokens
                 (el límite de salida no es un nivel: cambiarlo es otra configuración y lo decide Adrián); 401/403/404
                 (credencial, permiso o modelo no disponible: así fue el de Terra por mantle a las 19:08); 429 o 5xx;
                 plazo agotado o conexión caída; HTTP 200 con otro «model», sin «stop» o con una forma que el parser
                 congelado no lee; o ya se estaba en «minimo».
Es una propuesta: CADA intento es otra orden que llama, con OTRO sí de Adrián en el momento y otra reserva (1 llamada).

  que_quitar.py --alias A --sonda …/real/C2/sonda/sonda.json [--dir-alias D]
Sale 0 con PASO u OTRA_VARIANTE; 1 con PARAR; 2 si no se puede leer. La última línea es un JSON con la decisión.
"""
import argparse, json, re, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402


RX_DE_PARAMETROS = re.compile(r"param|unsupported|not supported|unknown field|unrecognized|additional propert|extra field|"
                              r"extra_forbidden|invalid value", re.I)


def decide(s, v, nombre):
    """(decision, variante siguiente | None, motivo). s = sonda.json; v = VARIANTES.json; nombre = variante de la sonda."""
    if s.get("pasa") is True:
        return "PASO", None, "la sonda pasó con la variante «%s»" % nombre
    actual = v["variantes"][nombre]["decodificacion"]
    estado, http = s.get("estado"), s.get("estado_http")
    err = s.get("error_proveedor") or {}
    campos = err.get("campos_nombrados") or []
    if estado == "ERROR_HTTP" and http in (400, 422):
        if "max_completion_tokens" in campos:
            return "PARAR", None, ("el error nombra max_completion_tokens: el punto no acepta el límite de salida (%s). No "
                                   "es un nivel: bajarlo cambia TODAS las configuraciones y sus sha (prepara_modelo.py "
                                   "--modelo %s --limite-tokens N) y lo decide Adrián" % (v["limite_tokens"], v["modelo"]))
        quitar = [c for c in MC.CAMPOS_QUITABLES if c in campos and c in actual]
        if quitar:
            ya = [c for c in MC.CAMPOS_QUITABLES if c not in actual]
            return "OTRA_VARIANTE", MC.variante_sin(ya + quitar), "el error nombra %s: se quita sólo eso" % ", ".join(quitar)
        if not actual:
            return "PARAR", None, "HTTP %s ya en el nivel «minimo»: no queda nada que quitar" % http
        texto = " ".join(str(err.get(k) or "") for k in ("codigo", "tipo", "parametro", "mensaje"))
        if RX_DE_PARAMETROS.search(texto):
            return "OTRA_VARIANTE", "minimo", ("HTTP %s que habla de parámetros pero NO nombra ninguno de los que se pueden "
                                               "quitar (%s): toca el nivel «minimo» (sin los tres). Léase el mensaje: si "
                                               "en realidad habla de otra cosa, PARAR" % (http, ", ".join(MC.CAMPOS_QUITABLES)))
        return "PARAR", None, ("HTTP %s que ni nombra un campo de la petición ni habla de parámetros: no es cosa de niveles "
                               "(así fue el 400 de Terra por bedrock-runtime: «Operation not allowed»)" % http)
    if estado == "ERROR_HTTP" and http in (401, 403, 404):
        return "PARAR", None, "HTTP %s: no es de parámetros (credencial, permiso o modelo no disponible para la cuenta)" % http
    if estado == "ERROR_HTTP":
        return "PARAR", None, ("HTTP %s: el punto no atendió la petición (límite de uso o error suyo). Repetir la MISMA "
                               "variante más tarde lo decide Adrián, con otro sí" % http)
    if estado in ("TIMEOUT", "ERROR_CONEXION"):
        extra = (" En el Exp. 1 (ago-2026, otro Qwen3 y otro punto) el razonamiento «high» no respondía en el plazo: "
                 "probar sin reasoning_effort lo decide Adrián") if "reasoning_effort" in actual else ""
        return "PARAR", None, "sin respuesta del punto (%s).%s" % (estado, extra)
    if estado == "OK":
        c = s.get("comprobaciones") or {}
        malas = [k for k, x in c.items() if not x]
        pista = ""
        if "modelo_aceptado" in malas:
            pista = (" El punto devolvió «%s» como «model»: admitirlo es DECLARARLO en la configuración "
                     "(prepara_modelo.py --modelo %s --modelo-devuelto '%s' --evidencia …), que cambia los sha, y lo "
                     "decide Adrián" % (s.get("modelo_devuelto"), v["modelo"], s.get("modelo_devuelto")))
        elif "finish_reason_stop" in malas:
            pista = " finish_reason = %r: la respuesta no acabó con «stop»" % s.get("finish_reason")
        elif "razonamiento_separado" in malas or "parser_congelado_ok" in malas:
            pista = (" La respuesta no tiene la forma que leen la separación del razonamiento y el parser congelado: con "
                     "este modelo, así, las salidas de C2 y C3 serían inválidas")
        return "PARAR", None, "HTTP 200 pero no pasa: %s.%s" % (", ".join(malas), pista)
    return "PARAR", None, "estado %r: no previsto" % estado


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", required=True); ap.add_argument("--sonda", required=True); ap.add_argument("--dir-alias")
    a = ap.parse_args()
    try:
        d = Path(a.dir_alias) if a.dir_alias else MC.dir_alias(a.alias)
        v = MC.lee_variantes(d)
        s = json.loads(Path(a.sonda).read_text(encoding="utf-8"))
        fichero = Path((s.get("config") or {}).get("ruta", "")).name
        nombres = [n for n, x in v["variantes"].items() if x["fichero"] == fichero]
        if len(nombres) != 1:
            raise ValueError("la sonda se hizo con %r, que no es una configuración de %s" % (fichero, a.alias))
        nombre = nombres[0]
        if s.get("modo") == "real" and (s.get("config") or {}).get("sha256") != v["variantes"][nombre]["sha256"]:
            raise ValueError("la sonda (real) se hizo con una configuración de otro sha que la «%s» de hoy" % nombre)
    except (OSError, ValueError, KeyError) as e:
        print("que_quitar: no se puede leer: %s" % e, file=sys.stderr)
        sys.exit(2)
    decision, sig, motivo = decide(s, v, nombre)
    err = s.get("error_proveedor")
    print("sonda de %s (%s) · variante «%s» · estado %s · HTTP %s · pasa: %s" % (
        a.alias, v["modelo"], nombre, s.get("estado"), s.get("estado_http"), s.get("pasa")))
    if err:
        print("error del proveedor: código %s · tipo %s · parámetro %s · campos de la petición que nombra: %s" % (
            err.get("codigo"), err.get("tipo"), err.get("parametro"), ", ".join(err.get("campos_nombrados") or []) or "ninguno"))
        print("  mensaje (primeros %d caracteres): %s" % (MC.MAX_ERROR, err.get("mensaje")))
    print("%s · %s" % (decision, motivo))
    out = {"decision": decision, "alias": a.alias, "variante_actual": nombre, "variante_siguiente": sig, "motivo": motivo}
    if decision == "OTRA_VARIANTE":
        x = v["variantes"][sig]
        out.update(config=str(d / "config" / x["fichero"]), sha256=x["sha256"],
                   ordenes_C2=str(MC.ordenes_de(d, a.alias, sig, "C2")), ordenes_C3=str(MC.ordenes_de(d, a.alias, sig, "C3")))
        print("  variante siguiente: «%s» (%s)" % (sig, MC.descripcion_variante(x["decodificacion"], v["limite_tokens"])))
        print("  configuración: %s" % out["config"])
        print("  sha256: %s" % out["sha256"])
        print("  sus órdenes: %s (y, para C3, %s)" % (out["ordenes_C2"], out["ordenes_C3"]))
        print("  qué hacer, y cada intento con OTRO sí de Adrián en el momento (reserva 1 llamada más): la 2F2 de las "
              "órdenes de ahora (aparta la sonda fallida y su autorización) y luego la 1 y la 2 de las órdenes de «%s»" % sig)
    elif decision == "PARAR":
        print("  PARAR y decírselo a Adrián con lo de arriba. No se prueba otra forma por cuenta propia.")
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(1 if decision == "PARAR" else 0)


if __name__ == "__main__":
    main()
