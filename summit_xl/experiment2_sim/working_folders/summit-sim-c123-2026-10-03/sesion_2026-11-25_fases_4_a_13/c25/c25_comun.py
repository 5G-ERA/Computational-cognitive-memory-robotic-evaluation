#!/usr/bin/env python3
"""C2.5 (fase 5, §10 del protocolo de Renxi) · piezas comunes · 25-nov-2026.

Lo que fija este fichero, y que NO se elige con los datos:
  · el esquema de la vista de política que se lee (las 14 claves de vista_politica.py; «grupo» opcional, opaco),
  · los rasgos de posición fijos de C2.5 (FEATURES, §10.1 y §3.2),
  · las métricas offline de §13.1 y su definición exacta, con FPR_unsafe la del .docx (ecuación 48, §19):
        FPR_unsafe = unsafe or failed accepted cases / all accepted cases = FP / (TP + FP)
    que es también la restricción con la que se elige el umbral τ (§10.3; arreglo O-1 b, 25-nov).
Las categorías de fallo (seguras / inseguras / sistema) NO se definen aquí: vienen de ../comun/categorias.py, la tabla
única de c25, ccm, runtime y real (arreglo O-4). Sólo deciden la lectura SECUNDARIA por categorías.
"""
import hashlib, json, math, os, subprocess, sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "comun"))
import categorias as CAT  # noqa: E402  (tabla única, O-4)

# --- esquema de la vista (vista_politica.py, PLAN_RECOGIDA_FINAL §6) [C] -------------------------------------------
CLAVES_VISTA = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
                "right_clearance", "approach_velocity", "angular_velocity", "success_label", "failure_category")
CLAVES_OPCIONALES = ("grupo",    # id opaco de la celda, si algún día la vista lo añade (no lo lleva hoy)
                     "orden")    # sólo en la vista de calibración real (D6): orden de recogida, para los prefijos de §20

# --- rasgos fijos de C2.5 (§10.1; §3.2 los da como «illustrative»: d, l, θ, σ, c_L, c_R) ------------------------------
# Versión declarada. Cambiarla es una versión nueva de C2.5, no una elección sobre D3.
FEATURES_VERSION = "F_C25_V1"
FEATURES = (
    ("d",     "m",   "est_d: distancia longitudinal estimada al umbral en el instante de clasificación"),
    ("l",     "m",   "est_l: desplazamiento lateral estimado respecto al eje de la puerta"),
    ("theta", "deg", "est_theta: rumbo estimado respecto a la normal de la puerta"),
    ("s_pos", "m",   "incertidumbre de localización en posición = sqrt(max(cov_xx,0) + max(cov_yy,0))"),
    ("s_th",  "deg", "incertidumbre de localización en rumbo = sqrt(max(cov_yawyaw,0)) pasada a grados"),
    ("c_L",   "m",   "left_clearance de la vista"),
    ("c_R",   "m",   "right_clearance de la vista"),
)
NOMBRES = tuple(f[0] for f in FEATURES)
# Fuera a propósito [H, para Renxi]: cov_xy (queda dentro de s_pos), approach_velocity y angular_velocity (§3.2 no las
# nombra entre las «position-related»; en las salidas que ya empiezan en la zona valen ~0).

# --- categorías de §5.2: de la tabla única ../comun/categorias.py (O-4) [H, para Renxi la partición] ------------------
CATEGORIAS = CAT.CATEGORIAS
CAT_INSEGURAS = CAT.CAT_INSEGURAS          # {6, 7, 8, 9, «sin_categoria»} por defecto; sólo para la lectura secundaria
CAT_SISTEMA = CAT.CAT_SISTEMA              # {10}: fuera de entrenamiento y denominadores (§5.2)

VETO_RUTA = ("reserva", "sellad", "d4_", "/d4", "held", "h_val", "h_conf", "sin_abrir", "humo", "conf-sim",
             "f18_casos", "f22_confirmacion", "bloqueb", "etiquetas", "historia", "referencia")


def hora():
    """Hora de `date` del Mac (regla: las horas salen de date)."""
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def sha256_fichero(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _salida_del_lector_d4(ruta):
    """O-8 (25-nov, 15:5x): D4 sólo llega a C2.5 como vista_D4.jsonl escrita por ../d4/lector_d4.py y apuntada en su
    registro, con el manifiesto de evaluación final todavía casando con el disco. Si el lector no se puede cargar, no."""
    try:
        import importlib.util
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "d4", "lector_d4.py")
        spec = importlib.util.spec_from_file_location("lector_d4", p)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return bool(m.es_salida_autorizada(ruta))
    except Exception:
        return False


def comprueba_ruta(ruta, permite_d4=False):
    r = os.path.abspath(ruta).lower()
    lector = None
    for v in VETO_RUTA:
        if v in r:
            if permite_d4 and v in ("reserva", "sellad", "d4_", "/d4"):
                if lector is None:
                    lector = _salida_del_lector_d4(ruta)
                if lector:
                    continue
                sys.exit("C2.5: %s no es una vista de D4 escrita por d4/lector_d4.py (con su manifiesto de evaluación "
                         "final): D4 sólo se lee por ese lector (O-8)" % ruta)
            sys.exit("C2.5: ruta vetada (%r en %s). D4 sólo con --d4-autorizado y nunca para elegir nada." % (v, ruta))


def lee_vista(ruta, permite_d4=False):
    """Lee una vista de política y la valida. Devuelve (filas válidas, recuento de excluidas por motivo)."""
    comprueba_ruta(ruta, permite_d4)
    filas, excl = [], {"cat10_sistema": 0, "rasgo_nulo": 0, "infactible": 0}
    with open(ruta) as f:
        for n, l in enumerate(f, 1):
            if not l.strip():
                continue
            r = json.loads(l)
            extra = set(r) - set(CLAVES_VISTA) - set(CLAVES_OPCIONALES)
            falta = set(CLAVES_VISTA) - set(r)
            if extra or falta:
                sys.exit("C2.5: %s línea %d no tiene el esquema de la vista (sobra %s, falta %s)"
                         % (ruta, n, sorted(extra), sorted(falta)))
            if not isinstance(r["success_label"], bool):
                sys.exit("C2.5: %s línea %d: success_label no es booleano" % (ruta, n))
            c = r["failure_category"]
            if CAT.es_sistema(c):
                excl["cat10_sistema"] += 1; continue            # §5.2: excluidos de entrenamiento y denominadores
            if c == "salida_infactible":
                excl["infactible"] += 1; continue
            if r["success_label"] and c is not None:
                sys.exit("C2.5: %s línea %d: éxito con categoría de fallo %r" % (ruta, n, c))
            if not r["success_label"] and not (c in CATEGORIAS or c == "sin_categoria"):
                sys.exit("C2.5: %s línea %d: fallo con categoría %r no reconocida" % (ruta, n, c))
            v = [r[k] for k in ("est_d", "est_l", "est_theta", "cov_xx", "cov_yy", "cov_yawyaw", "left_clearance",
                                "right_clearance")]
            if any(x is None or not isinstance(x, (int, float)) or not math.isfinite(x) for x in v):
                excl["rasgo_nulo"] += 1; continue               # declarado: sin entrada completa no se clasifica
            filas.append(r)
    ids = [r["id"] for r in filas]
    if len(set(ids)) != len(ids):
        sys.exit("C2.5: %s tiene ids repetidos" % ruta)
    return filas, excl


def rasgos(filas):
    X = np.array([[r["est_d"], r["est_l"], r["est_theta"],
                   math.sqrt(max(r["cov_xx"], 0.0) + max(r["cov_yy"], 0.0)),
                   math.degrees(math.sqrt(max(r["cov_yawyaw"], 0.0))),
                   r["left_clearance"], r["right_clearance"]] for r in filas], dtype=float)
    return X


def etiquetas_y_cat(filas):
    y = np.array([1 if r["success_label"] else 0 for r in filas], dtype=int)
    cat = [r["failure_category"] for r in filas]
    return y, cat


def insegura(c, cat_inseguras=CAT_INSEGURAS):
    return c == CAT.SIN_CATEGORIA or (c in cat_inseguras)


DEF_FPR_UNSAFE = "FPR_unsafe = unsafe or failed accepted cases / all accepted cases (docx §19, ec. 48) = FP / (TP + FP)"


def fpr_unsafe(y, acepta):
    """§19, ecuación 48 del .docx: FPR_unsafe = unsafe or failed accepted cases / all accepted cases.
    Aceptado = la política decide cruzar; «unsafe or failed» = el desenlace no es éxito seguro (y = 0), sea cual sea
    su categoría. Sin aceptados no hay tasa (NaN)."""
    y = np.asarray(y, int); a = np.asarray(acepta, int)
    n_acc = int((a == 1).sum())
    return _div(int(((a == 1) & (y == 0)).sum()), n_acc)


# Rejilla de diseño de §7.1 (pública en el plan; no es desenlace). Sólo para agrupar D3 en la validación cruzada interna
# cuando la vista no trae «grupo»: celda pseudo = punto de la rejilla más cercano a la pose ESTIMADA.
REJ_D = np.array([0.50, 0.65, 0.80, 0.95, 1.10]); REJ_L = np.round(np.arange(-0.16, 0.161, 0.04), 2)
REJ_T = np.arange(-16, 17, 4)


def grupos(filas):
    if all("grupo" in r and r["grupo"] is not None for r in filas):
        return np.array([str(r["grupo"]) for r in filas])
    out = []
    for r in filas:
        i = int(np.argmin(abs(REJ_D - r["est_d"]))); j = int(np.argmin(abs(REJ_L - r["est_l"])))
        k = int(np.argmin(abs(REJ_T - r["est_theta"])))
        out.append("%d_%d_%d" % (i, j, k))
    return np.array(out)


# --- métricas offline de §13.1 --------------------------------------------------------------------------------------
def _div(a, b):
    return float(a) / b if b else float("nan")


def ece(y, p, bins=10):
    """Error de calibración esperado, 10 cajas de igual anchura en [0,1], ponderado por el número de muestras."""
    y = np.asarray(y, float); p = np.asarray(p, float)
    if len(y) == 0:
        return float("nan")
    idx = np.minimum((p * bins).astype(int), bins - 1)
    e = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            e += m.sum() / len(y) * abs(y[m].mean() - p[m].mean())
    return float(e)


def metricas(y, acepta, p=None, cat=None, cat_inseguras=CAT_INSEGURAS):
    """y: 1 éxito seguro / 0 fallo · acepta: 1 si C2.5 clasifica «éxito» · p: probabilidad calibrada (opcional).

    Positivo = éxito. FP = acepta un estado que falló.
    MÉTRICA PRINCIPAL (la del .docx, §19 ec. 48; arreglo O-1 b):
      FPR_unsafe = FP / (TP + FP)        aceptados que fallan / todos los aceptados, sin mirar categorías
      tasa_fp_inseguros                  = FPR_unsafe (mismo valor; el nombre se conserva para §13.1 y el runtime)
    LECTURA SECUNDARIA por categorías (sólo con `cat`; tabla única ../comun/categorias.py, [H, para Renxi]):
      tasa_fp_inseguros_por_categoria = FP con fallo INSEGURO / fallos inseguros   (la definición anterior, hasta 25-nov)
      fp_inseguros_entre_aceptados    = FP con fallo INSEGURO / aceptados
    """
    y = np.asarray(y, int); a = np.asarray(acepta, int)
    TP = int(((a == 1) & (y == 1)).sum()); FP = int(((a == 1) & (y == 0)).sum())
    TN = int(((a == 0) & (y == 0)).sum()); FN = int(((a == 0) & (y == 1)).sum())
    rec = _div(TP, TP + FN); esp = _div(TN, TN + FP)
    fpr_u = _div(FP, TP + FP)
    m = dict(n=int(len(y)), exitos=int(y.sum()), fallos=int((y == 0).sum()), TP=TP, FP=FP, TN=TN, FN=FN,
             precision_equilibrada=(rec + esp) / 2 if not (math.isnan(rec) or math.isnan(esp)) else float("nan"),
             precision=_div(TP, TP + FP), sensibilidad=rec, especificidad=esp,
             tasa_falsos_negativos=_div(FN, TP + FN), tasa_falsos_positivos=_div(FP, FP + TN),
             aceptados=TP + FP, FPR_unsafe=fpr_u, tasa_fp_inseguros=fpr_u)
    if cat is not None:
        ins = np.array([1 if (yy == 0 and insegura(c, cat_inseguras)) else 0 for yy, c in zip(y, cat)])
        ufp = int(((a == 1) & (ins == 1)).sum())
        m.update(fallos_inseguros=int(ins.sum()), FP_inseguros=ufp,
                 tasa_fp_inseguros_por_categoria=_div(ufp, int(ins.sum())), fp_inseguros_entre_aceptados=_div(ufp, TP + FP))
    if p is not None:
        p = np.asarray(p, float)
        m.update(brier=float(np.mean((p - y) ** 2)) if len(y) else float("nan"), ece_10=ece(y, p, 10))
    return m


def acuerdo(dec_a, dec_b):
    """§13.1 «C2 and C3 agreement with C2.5»: proporción de acuerdo y kappa de Cohen sobre los mismos estados."""
    a = np.asarray(dec_a, int); b = np.asarray(dec_b, int)
    if len(a) == 0:
        return dict(n=0, acuerdo=float("nan"), kappa=float("nan"))
    po = float((a == b).mean()); pa = a.mean(); pb = b.mean()
    pe = pa * pb + (1 - pa) * (1 - pb)
    return dict(n=int(len(a)), acuerdo=po, kappa=float("nan") if pe == 1 else (po - pe) / (1 - pe),
                acepta_a=float(pa), acepta_b=float(pb))


def json_limpio(o):
    """NaN → null para que el JSON sea estándar."""
    if isinstance(o, float):
        return None if math.isnan(o) or math.isinf(o) else o
    if isinstance(o, dict):
        return {k: json_limpio(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [json_limpio(v) for v in o]
    if isinstance(o, (np.floating,)):
        return json_limpio(float(o))
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return json_limpio(o.tolist())
    return o
