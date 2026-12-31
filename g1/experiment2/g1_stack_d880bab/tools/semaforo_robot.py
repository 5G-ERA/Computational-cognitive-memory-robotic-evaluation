#!/usr/bin/env python3
"""Semáforo del G1: quién está conduciendo el robot ahora mismo.

Adrián lo pidió el 10-sep-2026, el día en que dos sesiones de Claude condujeron el mismo robot sin
saberlo. Pasaron las dos cosas que esto viene a evitar:

  · a las 15:03 una sesión lanzó `listo.py` mientras la otra tenía una travesía en vuelo. Dos
    clientes sobre la misma página del iPad cierran el WebSocket y **la run muere a media puerta**.
  · las cuatro piernas de la búsqueda de luz de esa tarde heredaron del shell `G1_DOOR_EXIT_MEAS=1`
    y `G1_DOOR_VIS_GATE=1` de la otra sesión, y su resultado se publicó como limpio antes de que
    nadie mirase el entorno grabado.

Está copiado a propósito del semáforo del vault —`estado`, `toma`, `suelta`, TTL, relevo en voz
alta— para que no haya que aprender nada nuevo. Y **es un semáforo, no un cerrojo**, por el mismo
motivo que allí: una sesión puede quedarse callada media hora y un cerrojo de verdad dejaría al
resto tirado. Lo que se compra es que nadie conduzca **sin saber** que hay otro dentro.

Con dos diferencias, y las dos vienen del daño concreto de ese día:

  1. **La guarda dura no necesita que nadie coopere.** `en_vuelo()` mira si hay un `g1_goto.py`
     corriendo. Una travesía en vuelo es un hecho comprobable, no una declaración, así que las
     herramientas que tocan la página del iPad pueden negarse solas aunque la otra sesión no haya
     tomado el semáforo. Eso es lo que habría salvado la run de las 15:03.
  2. **`toma` enseña el entorno G1_* heredado.** El script es hijo del shell que lo llama, así que
     ve sus variables. Si arrastras la configuración de otra sesión, la ves antes de conducir y no
     tres horas después leyendo `env_g1` en el fichero de la run.

    semaforo_robot.py estado
    semaforo_robot.py toma --quien claude-luz --motivo "buscar el nivel de luz"
    semaforo_robot.py suelta --quien claude-luz
    semaforo_robot.py toma --quien X --motivo "..." --relevo    # tomar uno vencido, y decirlo

Código de salida: 0 libre o tuyo, 3 lo tiene otro, 4 hay una travesía en vuelo.
"""
import argparse, datetime, json, os, subprocess, sys

FICHERO = os.path.expanduser("~/.g1_semaforo.json")
MINUTOS_TTL = 30          # una sesión de robot larga; pasado esto, se dejó tomado
CLAVES_ENV = ("G1_DOOR", "G1_META", "G1_M2", "G1_VOX", "G1_DCC", "G1_LASER", "G1_ARM", "G1_COVREF", "G1_SETUP", "G1_PERC")


def ahora():
    return datetime.datetime.now().replace(microsecond=0)


def en_vuelo():
    """(pid, linea) de la travesía en curso, o None. Es un hecho, no una declaración.

    Se mira /proc y NO `pgrep -f`: éste casa contra la línea entera, así que un `echo`, un `grep`
    o un `ssh` cuyo texto mencione g1_goto.py salían como travesía en vuelo (cazado al probar la
    guarda el 10-sep). Un falso positivo permanente enseñaría a saltarse la guarda con --igual, y
    entonces no guarda nada. Se exige que sea un intérprete de python con el script como argumento
    propio, y que no sea uno mismo.
    """
    yo = os.getpid()
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except Exception:
        return None
    for p in pids:
        if int(p) == yo:
            continue
        try:
            with open("/proc/%s/cmdline" % p, "rb") as f:
                argv = [x.decode("utf-8", "replace") for x in f.read().split(b"\0") if x]
        except Exception:
            continue
        if not argv or "python" not in os.path.basename(argv[0]):
            continue
        if any(a.endswith("g1_goto.py") for a in argv[1:]):
            return p, " ".join(argv)
    return None


def entorno_g1():
    return {k: v for k, v in os.environ.items() if any(k.startswith(p) for p in CLAVES_ENV)}


def lee():
    try:
        with open(FICHERO) as f:
            return json.load(f)
    except Exception:
        return None


def minutos(desde):
    try:
        t = datetime.datetime.strptime(desde, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return 999.0
    return (ahora() - t).total_seconds() / 60.0


def estado_de():
    """(dato, motivo_de_vencimiento) — None si está libre."""
    d = lee()
    if not d:
        return None, None
    edad = minutos(d.get("desde", ""))
    if edad > MINUTOS_TTL:
        return d, "vencido: tomado hace %.0f min (TTL %d)" % (edad, MINUTOS_TTL)
    return d, None


def pinta_entorno(env):
    if not env:
        print("│  entorno G1_*: ninguno heredado en este shell")
        return
    print("│  entorno G1_* heredado por este shell (%d variables):" % len(env))
    for k in sorted(env):
        print("│      %s=%s" % (k, env[k]))
    if env.get("G1_DOOR_EXIT_MEAS") or env.get("G1_DOOR_VIS_GATE"):
        print("│  OJO: llevas EXIT_MEAS o VIS_GATE puestos. El protocolo del tier los quiere")
        print("│       apagados; si no los pusiste tú, vienen de otra sesión (pasó el 10-sep).")


def cmd_estado(a):
    v = en_vuelo()
    d, vencido = estado_de()
    print("╭─ SEMÁFORO DEL G1")
    if v:
        print("│  ⚠  TRAVESÍA EN VUELO ahora mismo (pid %s)" % v[0])
        print("│      %s" % v[1][:90])
        print("│      NO toques la página del iPad: listo.py, vision_sample.py ni otro goto.")
    if not d:
        print("│  nadie lo tiene tomado")
    else:
        print("│  lo tiene: %s" % d.get("quien"))
        print("│  desde:    %s  (hace %.0f min)" % (d.get("desde"), minutos(d.get("desde", ""))))
        print("│  motivo:   %s" % d.get("motivo"))
        if vencido:
            print("│  %s -> se puede relevar con --relevo" % vencido)
    print("╰" + "─" * 60)
    return 4 if v else (3 if (d and not vencido) else 0)


def cmd_toma(a):
    v = en_vuelo()
    if v and not a.igual:
        print("NO: hay una travesía en vuelo (pid %s). Espera a que acabe." % v[0])
        return 4
    d, vencido = estado_de()
    if d and not vencido and d.get("quien") != a.quien:
        print("NO: lo tiene %s desde hace %.0f min — %s" % (d.get("quien"), minutos(d.get("desde", "")), d.get("motivo")))
        print("    Míralo con `semaforo_robot.py estado`. Vence solo a los %d min." % MINUTOS_TTL)
        return 3
    if d and vencido and d.get("quien") != a.quien and not a.relevo:
        print("Lo tiene %s y está %s." % (d.get("quien"), vencido))
        print("Si de verdad toca, relévalo: --relevo (y queda dicho de quién se relevó).")
        return 3
    relevado = d.get("quien") if (d and d.get("quien") != a.quien) else None
    nuevo = {"quien": a.quien, "desde": ahora().strftime("%Y-%m-%d %H:%M:%S"),
             "motivo": a.motivo, "relevo_de": relevado}
    tmp = FICHERO + ".tmp.%d" % os.getpid()
    with open(tmp, "w") as f:
        json.dump(nuevo, f, ensure_ascii=False, indent=1)
    os.replace(tmp, FICHERO)
    print("╭─ SEMÁFORO DEL G1 EN VERDE para %s" % a.quien)
    print("│  motivo: %s" % a.motivo)
    if relevado:
        print("│  RELEVADO a %s, que lo tenía %s" % (relevado, vencido))
    pinta_entorno(entorno_g1())
    print("│  suéltalo al terminar: semaforo_robot.py suelta --quien %s" % a.quien)
    print("╰" + "─" * 60)
    return 0


def cmd_suelta(a):
    d = lee()
    if not d:
        print("no estaba tomado")
        return 0
    if d.get("quien") != a.quien and not a.igual:
        print("lo tiene %s, no tú. Si de verdad toca, --igual." % d.get("quien"))
        return 3
    os.remove(FICHERO)
    print("semáforo del G1 suelto (lo tenía %s, %.0f min)" % (d.get("quien"), minutos(d.get("desde", ""))))
    return 0


def guarda(quien=None, permitir_en_vuelo=False):
    """Para que la usen otras herramientas. Devuelve (ok, mensaje)."""
    v = en_vuelo()
    if v and not permitir_en_vuelo:
        return False, ("hay una TRAVESIA EN VUELO (pid %s): tocar la pagina del iPad ahora "
                       "cierra su WebSocket y mata la run. Espera a que acabe." % v[0])
    d, vencido = estado_de()
    if d and not vencido and quien and d.get("quien") != quien:
        return False, ("el semaforo del G1 lo tiene %s desde hace %.0f min (%s)."
                       % (d.get("quien"), minutos(d.get("desde", "")), d.get("motivo")))
    return True, ""


def main():
    ap = argparse.ArgumentParser(description="Semáforo del G1")
    sub = ap.add_subparsers(dest="cmd")
    e = sub.add_parser("estado"); e.set_defaults(f=cmd_estado)
    t = sub.add_parser("toma"); t.set_defaults(f=cmd_toma)
    t.add_argument("--quien", required=True); t.add_argument("--motivo", required=True)
    t.add_argument("--relevo", action="store_true"); t.add_argument("--igual", action="store_true")
    s = sub.add_parser("suelta"); s.set_defaults(f=cmd_suelta)
    s.add_argument("--quien", required=True); s.add_argument("--igual", action="store_true")
    a = ap.parse_args()
    if not a.cmd:
        a = ap.parse_args(["estado"])
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
