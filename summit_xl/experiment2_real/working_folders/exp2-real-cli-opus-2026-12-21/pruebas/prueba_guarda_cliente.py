#!/usr/bin/python3
"""La guarda del ejecutable del brazo Opus en modo REAL, con y sin cliente_opus.py · 21-dic-2026.
Sólo cli_r3.guarda() (cadenas, rutas y huellas): NO llama a la CLI, NO lee la carpeta de la cuenta (cuenta() no se llama), NO
escribe nada. Cada caso en un proceso nuevo, para que el cambio en memoria de uno no contamine al siguiente.
    /usr/bin/python3 -I -B prueba_guarda_cliente.py"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
D = Path(__file__).resolve().parent.parent
MAQ = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria")
OK = []

CASO = r'''
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, %(relevo)r)
import mantle_r3 as R
CLI = R.CLI
caso = %(caso)r
if caso != "sin_instalar":
    sys.path.insert(1, %(d)r)
    import cliente_opus as C
    if caso == "config_cambiada":
        C.CONFIG_SHA = "0" * 64
    if caso == "cliente_cambiado":
        C.EXE_SHA = "0" * 64
    try:
        C.instala(R)
    except SystemExit as e:
        print(json.dumps({"instala": "NIEGA", "motivo": str(e)})); sys.exit(0)
cfg = json.loads(open(str(R.CONFIG_PLENO[0]), encoding="utf-8").read())
if caso == "huella_mal":
    cfg["ejecutable_sha256"] = "0" * 64
if caso == "enlace_de_casa":
    cfg["ejecutable"] = "/Users/adrianlendinezibanez/.local/bin/claude"
if caso == "otra_ruta":
    cfg["ejecutable"] = cfg["ejecutable_real"] = "/Users/adrianlendinezibanez/.local/share/claude/versions/2.1.348"
try:
    r = CLI.guarda(cfg, None)
    print(json.dumps({"guarda": "PASA", "ejecuta": r, "config": str(R.CONFIG_PLENO[0]), "sha": R.CONFIG_PLENO[1]}))
except CLI.ErrorCLI as e:
    print(json.dumps({"guarda": "NIEGA", "motivo": str(e)}))
'''


def corre(caso):
    p = subprocess.run(["/usr/bin/nice", "-n", "15", "/usr/bin/python3", "-I", "-B", "-c",
                        CASO % {"relevo": str(MAQ / "relevo"), "d": str(D), "caso": caso}],
                       capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": "/Users/adrianlendinezibanez"})
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (p.stdout + p.stderr)[-400:]}


def ok(nombre, cond, detalle=""):
    OK.append(bool(cond))
    print("%-5s %s %s" % ("PASA" if cond else "FALLA", nombre, detalle), flush=True)


print("guarda del ejecutable del brazo claude-opus-cc, modo REAL, sin llamar a nada · %s" % time.strftime("%Y-%m-%d %H:%M:%S %Z"))
r = corre("sin_instalar")
ok("1 · SIN cliente_opus (la configuración del 14-dic): la guarda NIEGA, porque el 2.1.346 ya no está",
   r.get("guarda") == "NIEGA" and "2.1.346" in r.get("motivo", ""), "· %s" % r.get("motivo", r)[:230])
r = corre("instalado")
ok("2 · CON cliente_opus: la guarda PASA y ejecuta la copia guardada, con la configuración guardada",
   r.get("guarda") == "PASA" and r.get("ejecuta") == str(D / "cliente/claude-2.1.353/claude.app/Contents/MacOS/claude")
   and r.get("config") == str(D / "config/config_cli_claude-opus-cc.json"), "· %s" % r)
r = corre("huella_mal")
ok("3 · con la huella del cliente cambiada en la configuración: NIEGA", r.get("guarda") == "NIEGA", "· %s" % r.get("motivo", r)[:160])
r = corre("enlace_de_casa")
ok("4 · con «ejecutable» = ~/.local/bin/claude (el enlace que mueve el actualizador): NIEGA", r.get("guarda") == "NIEGA",
   "· %s" % r.get("motivo", r)[:160])
r = corre("otra_ruta")
ok("5 · con otro cliente de la instalación de casa (2.1.348): NIEGA", r.get("guarda") == "NIEGA", "· %s" % r.get("motivo", r)[:160])
r = corre("config_cambiada")
ok("6 · si la configuración guardada no es la fijada en cliente_opus: instala NIEGA y no cambia nada",
   r.get("instala") == "NIEGA", "· %s" % r.get("motivo", r)[:160])
r = corre("cliente_cambiado")
ok("7 · si la copia del cliente no es la fijada: instala NIEGA", r.get("instala") == "NIEGA", "· %s" % r.get("motivo", r)[:160])
print("RESULTADO: %d de %d · %s" % (sum(OK), len(OK), time.strftime("%H:%M:%S %Z")))
sys.exit(0 if all(OK) else 1)
