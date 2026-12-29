#!/usr/bin/python3
"""Pruebas de pila/g1_paso.sh EN EL MAC, sin robot, sin gpuedge y sin la pila · 18-dic-2026 (tras la revisión en contra).
Sólo se ejercitan dos trozos que no tocan nada: la orden «decide» (con una terminal de mentira: pty) y el trozo que busca el
registro de la travesía al acabar (sacado tal cual del guion). «arranca» NO se ejecuta: pide la pila, la app y el robot.
El «proceso vivo» que mira el guion es un programa de mentira que sólo duerme, lanzado y parado aquí por su pid.
    /usr/bin/python3 -I -B prueba_paso.py        salida 0 = todo pasa
Ojo: el Mac tiene bash 3.2 y gpuedge otro; lo que aquí pasa hay que verlo allí con SECO=1 y con «decide» sobre una carpeta de prueba."""
import json
import os
import pty
import select
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
GUION = AQUI + "/g1_paso.sh"
ANTES = os.path.dirname(AQUI) + "/versiones/pila_g1_paso.sh_20261218_antes_revision"
TMP = AQUI + "/_tmp_paso"
mal, n = [], 0


def ve(nombre, ok):
    global n
    n += 1
    print("  %-4s %s" % ("ok" if ok else "MAL", nombre))
    if not ok:
        mal.append(nombre)


def monta(guion, espera="40"):
    """Una carpeta de kit de mentira con una parada r#1 esperando y un «proceso vivo» que duerme. → (kit, canal, proceso)"""
    shutil.rmtree(TMP, ignore_errors=True)
    kit, canal = TMP + "/kit", TMP + "/kit/canal/L1"
    os.makedirs(canal); os.makedirs(TMP + "/src_decide")
    shutil.copyfile(guion, kit + "/g1_paso.sh")
    open(kit + "/sesion_llm.env", "w").write("ESPERA_DECISION_S=%s\nVCAP=0.4\nMARCHA=prueba\nSHA_PARCHEADO=prueba\n" % espera)
    json.dump({"id": "r#1"}, open(canal + "/estado.json", "w"))
    json.dump({"id": "r#1", "espera_s": 5.0, "max_s": 40.0}, open(canal + "/latido.json", "w"))
    open(TMP + "/src_decide/g1_goto.py", "w").write("import time\ntime.sleep(120)\n")       # sólo duerme: no es la pila
    vivo = subprocess.Popen([sys.executable, "-I", "-B", TMP + "/src_decide/g1_goto.py"])
    time.sleep(0.3)
    return kit, canal, vivo


def con_terminal(kit, accion, antes=b"", durante=None, enter=True, espera_s=2.0):
    """Lanza «decide L1 r#1 ACCION» con una pty. `antes`: lo que se teclea ANTES de que salga la pregunta. Cuando la pregunta
    está en pantalla espera `espera_s`, apunta si ya había decision.json, llama a `durante()` y, si `enter`, teclea ENTER.
    → (código, salida, había decisión antes del ENTER, salió la pregunta)"""
    pid, fd = pty.fork()
    if pid == 0:
        os.execv("/bin/bash", ["/bin/bash", kit + "/g1_paso.sh", "decide", "L1", "r#1", accion])
    if antes:
        os.write(fd, antes)
    out, t0, pregunta, previa, hecho = b"", time.time(), None, None, False
    while time.time() - t0 < 25:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try:
                b = os.read(fd, 65536)
            except OSError:
                b = b""
            if not b:
                break
            out += b
        if pregunta is None and b"Press ENTER" in out:
            pregunta = time.time()
        if pregunta is not None and not hecho and time.time() - pregunta >= espera_s:
            previa = os.path.exists(kit + "/canal/L1/decision.json")
            if durante:
                durante()
            if enter:
                os.write(fd, b"\n")
            hecho = True
        if hecho and not enter and time.time() - pregunta > espera_s + 1.5:
            break
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    _, st = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(st), out.decode("utf-8", "replace").replace("\r", ""), previa, pregunta is not None


def para(vivo):
    if vivo.poll() is None:
        vivo.terminate()
    vivo.wait()


def decision(canal):
    try:
        return json.load(open(canal + "/decision.json"))
    except (OSError, ValueError):
        return None


def trozo_registro(guion):
    """El programa que busca el registro de la travesía, tal cual está en el guion (entre su «<<'PY'» y su «PY»)."""
    lin = open(guion, encoding="utf-8").read().split("\n")
    i = next(k for k, l in enumerate(lin) if l.startswith('python3 - "$PILA/dataset"'))
    j = next(k for k in range(i + 1, len(lin)) if lin[k] == "PY")
    return "\n".join(lin[i + 1:j]), lin[i].count('"$T0E"')


def busca_registro(guion, nombres, etiqueta="L9"):
    ds, canal = TMP + "/dataset", TMP + "/canal_fin"
    shutil.rmtree(ds, ignore_errors=True); shutil.rmtree(canal, ignore_errors=True)
    os.makedirs(ds); os.makedirs(canal)
    t0e = time.time() - 30
    for nombre, arm, viejo in nombres:
        json.dump({"arm": arm}, open(ds + "/" + nombre, "w"))
        if viejo:
            os.utime(ds + "/" + nombre, (t0e - 3600, t0e - 3600))
    cod, con_t0e = trozo_registro(guion)
    arg = ["-", ds, etiqueta, canal, "0", "sha", "bat"] + (["%d" % t0e] if con_t0e else [])
    subprocess.run([sys.executable, "-I", "-B"] + arg, input=cod, capture_output=True, text=True)
    return json.load(open(canal + "/fin.json")).get("run_file")


def main():
    # ---- 1. un ENTER de más, tecleado ANTES de la pregunta
    kit, canal, vivo = monta(ANTES)
    rc, sal, previa, preg = con_terminal(kit, "cross", antes=b"\n", enter=False)
    para(vivo)
    ve("CONTROL, guion de antes de la revisión: un ENTER tecleado antes de la pregunta CRUZA sin que nadie conteste",
       decision(canal) is not None and decision(canal)["accion"] == "cross")
    kit, canal, vivo = monta(GUION)
    rc, sal, previa, preg = con_terminal(kit, "cross", antes=b"\n\n", enter=False)
    para(vivo)
    ve("guion nuevo: dos ENTER tecleados antes de la pregunta NO cruzan (la pregunta sale y se queda esperando)",
       preg and previa is False and decision(canal) is None)
    kit, canal, vivo = monta(GUION)
    rc, sal, previa, preg = con_terminal(kit, "cross", antes=b"\n")
    para(vivo)
    d = decision(canal)
    ve("guion nuevo: tras ese ENTER de más, el ENTER dado CON la pregunta en pantalla sí escribe «cross» para r#1",
       rc == 0 and previa is False and d is not None and d["id"] == "r#1" and d["accion"] == "cross")
    # ---- 2. lo que cambia MIENTRAS la pregunta está en pantalla se vuelve a mirar antes de escribir
    kit, canal, vivo = monta(GUION)
    rc, sal, previa, preg = con_terminal(kit, "cross", durante=lambda: para(vivo))
    ve("la travesía muere con la pregunta en pantalla → tras el ENTER no se escribe nada (código 3)",
       rc == 3 and decision(canal) is None and "Nothing sent" in sal)
    kit, canal, vivo = monta(GUION)
    rc, sal, previa, preg = con_terminal(kit, "cross", durante=lambda: json.dump({"id": "r#1", "accion": "abort", "origen": "tiempo"},
                                                                                open(canal + "/acuse.json", "w")))
    para(vivo)
    ve("el robot contesta (acuse.json) con la pregunta en pantalla → tras el ENTER no se escribe nada (código 3)",
       rc == 3 and decision(canal) is None and "Nothing sent" in sal)
    kit, canal, vivo = monta(GUION)
    rc, sal, previa, preg = con_terminal(kit, "cross", durante=lambda: json.dump({"id": "r#1", "espera_s": 40.0, "max_s": 40.0},
                                                                                open(canal + "/latido.json", "w")))
    para(vivo)
    ve("el latido dice que la espera se acabó (espera_s = max_s) → tras el ENTER no se escribe nada (código 3)",
       rc == 3 and decision(canal) is None and "Nothing sent" in sal)
    kit, canal, vivo = monta(GUION)
    json.dump({"id": "r#2"}, open(canal + "/estado.json", "w"))
    r = subprocess.run(["/bin/bash", kit + "/g1_paso.sh", "decide", "L1", "r#1", "abort"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    para(vivo)
    ve("la parada que espera es OTRA → nada (código 3)", r.returncode == 3 and decision(canal) is None)
    # ---- 3. sin terminal
    kit, canal, vivo = monta(GUION)
    r = subprocess.run(["/bin/bash", kit + "/g1_paso.sh", "decide", "L1", "r#1", "cross"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    ve("«cross» sin terminal (sin persona) → nada (código 3)", r.returncode == 3 and decision(canal) is None and "needs a person" in r.stdout)
    r = subprocess.run(["/bin/bash", kit + "/g1_paso.sh", "decide", "L1", "r#1", "abort"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    para(vivo)
    d = decision(canal)
    ve("«abort» no pide ENTER y se escribe con su id", r.returncode == 0 and d is not None and d["id"] == "r#1" and d["accion"] == "abort")
    # ---- 4. la espera declarada
    for malo in ("nan", "inf", "0", "-3", "mucho"):
        kit, canal, vivo = monta(GUION, espera=malo)
        r = subprocess.run(["/bin/bash", kit + "/g1_paso.sh", "decide", "L1", "r#1", "abort"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        para(vivo)
        ve("ESPERA_DECISION_S=%s en sesion_llm.env → el guion no hace nada (código 3)" % malo,
           r.returncode == 3 and decision(canal) is None and "finite number" in r.stdout)
    # ---- 5. el registro de la travesía se busca por la etiqueta, no por la fecha de hoy
    ayer = "20200101_235950_ours_B.json"                              # un nombre con una fecha que no es la de hoy
    hoy = time.strftime("%Y%m%d") + "_000500_ours_B.json"
    ve("CONTROL, guion de antes: una travesía que empezó ayer (su nombre lleva otra fecha) → no encuentra su registro",
       busca_registro(ANTES, [(ayer, "L9", False), (hoy, "OTRA", False)]) is None)
    ve("guion nuevo: la encuentra por su etiqueta", busca_registro(GUION, [(ayer, "L9", False), (hoy, "OTRA", False)]) == ayer)
    ve("guion nuevo: un registro de OTRA etiqueta escrito hoy no se coge", busca_registro(GUION, [(hoy, "OTRA", False)]) is None)
    ve("guion nuevo: un registro de esa etiqueta de ANTES de arrancar no se coge",
       busca_registro(GUION, [(ayer, "L9", True)]) is None)
    shutil.rmtree(TMP, ignore_errors=True)
    print("%d comprobaciones · %s" % (n, "TODAS PASAN" if not mal else "FALLAN %d" % len(mal)))
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
