#!/usr/bin/env python3
"""Pruebas de regla_B/herramientas_B/regla_B_camino.py sobre COPIAS y árboles SINTÉTICOS · 28-nov-2026.

Todo lo que se escribe queda bajo regla_B/ensayo_seco/herramientas_prueba/. Del código vivo sólo se LEE llm_comun.py
(para copiarlo) y, en «lanzador», el lanzador de kimi-k2.5 y sus anclas. Ningún modelo, ninguna red, ninguna salida real.
La prueba de «equivalencia-c3» (con una corrida SINTÉTICA de C3) va aparte: prueba_equivalencia_sintetica.sh.

  /usr/bin/python3 -B prueba_herramientas.py
"""
import fcntl, hashlib, json, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
RB = AQUI.parent
H = RB / "herramientas_B" / "regla_B_camino.py"
VIVO = RB.parents[2] / "sesion_2026-11-25_fases_4_a_13" / "llm" / "llm_comun.py"
STAGING = RB / "staging" / "llm" / "llm_comun.py"
SHA_ANTES = "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8"
W = AQUI / "herramientas_prueba"
RES = []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ok(nombre, cond, detalle=None):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": None if cond else str(detalle)[:500]})
    print(("PASA   " if cond else "FALLA  ") + nombre + ("" if cond else "  · %s" % str(detalle)[:400]), flush=True)


def corre(*args):
    r = subprocess.run(["/usr/bin/nice", "-n", "15", "/usr/bin/python3", "-B", str(H)] + [str(x) for x in args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def escenario(nombre, staged_texto=None, huellas=None, vivo_texto=None):
    d = W / nombre
    (d / "vivo").mkdir(parents=True)
    (d / "staging").mkdir()
    v = d / "vivo" / "llm_comun.py"
    if vivo_texto is None:
        shutil.copyfile(VIVO, v)
    else:
        v.write_text(vivo_texto, encoding="utf-8")
    s = d / "staging" / "llm_comun.py"
    if staged_texto is None:
        if STAGING.is_file() and sha(STAGING) != sha(VIVO):
            shutil.copyfile(STAGING, s)                       # el staging de verdad del otro encargo, copiado
        else:
            s.write_text(VIVO.read_text(encoding="utf-8") + "\n# línea de prueba (sintética)\n", encoding="utf-8")
    else:
        s.write_text(staged_texto, encoding="utf-8")
    h = d / "huellas.json"
    if huellas != "NO":
        h.write_text(json.dumps({"llm_comun_despues": sha(s)} if huellas is None else huellas), encoding="utf-8")
    return d, v, s, h


def main():
    if W.exists():
        shutil.rmtree(W)                                      # sólo lo mío
    W.mkdir()
    ok("antes: el llm_comun.py vivo tiene el sha de antes de la regla B (fcd36798…)", sha(VIVO) == SHA_ANTES, sha(VIVO))
    vivo0 = sha(VIVO)

    # ---------------------------------------------------------------- aplica / deshace
    d, v, s, h = escenario("r1")
    S = sha(s)
    copia = v.with_name(v.name + ".antes_20261128r")
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · con el vivo de antes, el staging y su sha en huellas: rc 0, el «vivo» de la copia queda con el sha de "
       "staging, la copia de seguridad con el de antes, y sin fichero temporal",
       rc == 0 and sha(v) == S and copia.is_file() and sha(copia) == SHA_ANTES
       and sorted(p.name for p in v.parent.iterdir()) == ["llm_comun.py", "llm_comun.py.antes_20261128r"]
       and json.loads(o)["sha_despues"] == S, (rc, e[-300:]))
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · otra vez (ya aplicada): PARA (rc 3) y no toca nada", rc == 3 and "NO tiene el sha de antes" in e and sha(v) == S,
       (rc, e[-300:]))
    rc, o, e = corre("deshace", "--vivo", v)
    ok("deshace · vuelve a poner el de antes (rc 0); la copia de seguridad se queda",
       rc == 0 and sha(v) == SHA_ANTES and copia.is_file() and sha(copia) == SHA_ANTES, (rc, e[-300:]))
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · tras deshacer, con la copia de seguridad todavía ahí: PARA (rc 3; la copia no se pisa) y el vivo sigue "
       "como antes", rc == 3 and "ya existe la copia de seguridad" in e and sha(v) == SHA_ANTES, (rc, e[-300:]))

    d, v, s, h = escenario("r2", huellas={"llm_comun_despues": "ab" * 32})
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · el sha de huellas no es el del staging: PARA (rc 3), sin copia de seguridad y sin tocar el vivo",
       rc == 3 and "no tiene el sha «llm_comun_despues»" in e and sha(v) == SHA_ANTES
       and [p.name for p in v.parent.iterdir()] == ["llm_comun.py"], (rc, e[-300:]))
    d, v, s, h = escenario("r3", huellas={"otra_clave": "ab" * 32})
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · huellas sin «llm_comun_despues»: PARA (rc 3) sin tocar nada",
       rc == 3 and "no aparece" in e and sha(v) == SHA_ANTES and len(list(v.parent.iterdir())) == 1, (rc, e[-300:]))
    d, v, s, h = escenario("r4", huellas="NO")
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · sin fichero de huellas: PARA (rc 3) sin tocar nada",
       rc == 3 and "no existe" in e and sha(v) == SHA_ANTES and len(list(v.parent.iterdir())) == 1, (rc, e[-300:]))
    d, v, s, h = escenario("r5", vivo_texto=VIVO.read_text(encoding="utf-8") + "\n# el vivo ya no es el de antes\n")
    antes5 = sha(v)
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · el vivo no es el de antes (otro sha): PARA (rc 3) sin copiar nada",
       rc == 3 and "NO tiene el sha de antes" in e and sha(v) == antes5 and len(list(v.parent.iterdir())) == 1, (rc, e[-300:]))
    d, v, s, h = escenario("r6", staged_texto="def roto(:\n    pass\n")
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · un staging que no compila: PARA (rc 3) sin copiar nada",
       rc == 3 and "no compila" in e and sha(v) == SHA_ANTES and len(list(v.parent.iterdir())) == 1, (rc, e[-300:]))
    d, v, s, h = escenario("r7")
    h.write_text(json.dumps({"hecho": "…", "sha256": {"llm_comun_antes": SHA_ANTES, "llm_comun_despues": sha(s)}}))
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · «llm_comun_despues» más adentro en el JSON de huellas: lo encuentra (rc 0)", rc == 0 and sha(v) == sha(s),
       (rc, e[-300:]))
    d, v, s, h = escenario("r8")
    h.write_text(json.dumps({"llm_comun_despues": sha(s), "otro": {"llm_comun_despues": "cd" * 32}}))
    rc, o, e = corre("aplica", "--vivo", v, "--staging", s, "--huellas", h)
    ok("aplica · «llm_comun_despues» dos veces con valores distintos: PARA (rc 3) sin tocar nada",
       rc == 3 and sha(v) == SHA_ANTES and len(list(v.parent.iterdir())) == 1, (rc, e[-300:]))

    # ---------------------------------------------------------------- aparta-c2 (árbol sintético)
    base = W / "aparta" / "real" / "C2"
    (base / "corridas" / "C2_E0" / "razonamiento").mkdir(parents=True)
    (base / "corridas" / "C2_E1").mkdir(parents=True)
    (base / "corridas" / "C2_E0" / "llamada_1.txt").write_text("SINTÉTICO 1\n")
    (base / "corridas" / "C2_E0" / "razonamiento" / "llamada_1.x.txt").write_text("SINTÉTICO 2\n")
    (base / "corridas" / "C2_E1" / "llamada_1.txt").write_text("SINTÉTICO 3\n")
    antes = {str(p.relative_to(base / "corridas")): sha(p) for p in sorted((base / "corridas").rglob("*")) if p.is_file()}
    reg = W / "aparta" / "REGISTRO.json"
    cerrojo = W / "aparta" / ".cerrojo_de_prueba"
    cerrojo.write_text("")
    with open(cerrojo, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rc, o, e = corre("aparta-c2", "--base", base, "--registro", reg, "--cerrojo", cerrojo)
        ok("aparta-c2 · con el cerrojo del lanzador cogido (una orden en marcha): PARA (rc 3) y no mueve nada",
           rc == 3 and "en marcha" in e and (base / "corridas").is_dir() and not reg.exists(), (rc, e[-300:]))
    rc, o, e = corre("aparta-c2", "--base", base, "--registro", reg, "--cerrojo", cerrojo)
    nuevo = base / "corridas_antes_reglaB"
    despues = {str(p.relative_to(nuevo)): sha(p) for p in sorted(nuevo.rglob("*")) if p.is_file()} if nuevo.is_dir() else {}
    r = json.loads(reg.read_text()) if reg.is_file() else {}
    ok("aparta-c2 · árbol sintético con C2_E0 y C2_E1: rc 0; corridas/ ya no está, corridas_antes_reglaB/ tiene los "
       "mismos ficheros con los mismos sha, y quedan el registro (3 ficheros) y el LEEME",
       rc == 0 and not (base / "corridas").exists() and despues == antes and r.get("n_ficheros") == 3
       and {k: x[0] for k, x in r.get("ficheros", {}).items()} == antes and (base / "LEEME_corridas_antes_reglaB.txt").is_file(),
       (rc, e[-300:]))
    rc, o, e = corre("aparta-c2", "--base", base, "--registro", W / "aparta" / "REGISTRO_2.json", "--cerrojo", cerrojo)
    ok("aparta-c2 · otra vez (ya apartadas): PARA (rc 3)", rc == 3 and "no hay nada que apartar" in e, (rc, e[-300:]))
    base2 = W / "aparta_de_mas" / "real" / "C2"
    for n in ("C2_E0", "C2_E1", "C2_E0_rep1"):
        (base2 / "corridas" / n).mkdir(parents=True)
    rc, o, e = corre("aparta-c2", "--base", base2, "--registro", W / "aparta_de_mas" / "REGISTRO.json", "--sin-cerrojo")
    ok("aparta-c2 · si en corridas/ hay algo más que C2_E0 y C2_E1: PARA (rc 3) y no mueve nada",
       rc == 3 and "se esperaba" in e and (base2 / "corridas").is_dir(), (rc, e[-300:]))

    # ---------------------------------------------------------------- lanzador (sólo lee el de verdad)
    hl = W / "huellas_como_si_no_cambiara.json"
    hl.write_text(json.dumps({"llm_comun_despues": SHA_ANTES}))
    rc, o, e = corre("lanzador", "--huellas", hl)
    j = json.loads(o) if o.strip().startswith("{") else {}
    ok("lanzador · HOY (sin aplicar nada): el lanzador de kimi-k2.5 fija el llm_comun.py vivo (fcd36798…), sus anclas "
       "casan y su configuración «pleno» es la de la sonda (a3b62a18…)",
       rc == 0 and j.get("anclas_casan") is True and j["llm_comun"]["fijado_en_el_lanzador"] == SHA_ANTES
       and j["config_pleno"]["igual"] is True, (rc, e[-300:], o[-300:]))
    hl2 = W / "huellas_con_otro_sha.json"
    hl2.write_text(json.dumps({"llm_comun_despues": "ef" * 32}))
    rc, o, e = corre("lanzador", "--huellas", hl2)
    ok("lanzador · si huellas dice otro sha para llm_comun.py (la regla B sin aplicar o sin preparar otra vez): PARA (rc 3)",
       rc == 3 and "no está listo" in e, (rc, e[-300:]))

    ok("después: el llm_comun.py vivo sigue con el mismo sha que al empezar (estas pruebas no lo tocan)", sha(VIVO) == vivo0, sha(VIVO))
    n = sum(x["pasa"] for x in RES)
    (AQUI / "HERRAMIENTAS_resultado.json").write_text(json.dumps({
        "que": "pruebas de herramientas_B/regla_B_camino.py sobre copias y árboles sintéticos (sin equivalencia-c3)",
        "hecho": subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip(),
        "pasan": n, "total": len(RES), "regla_B_camino.py": sha(H), "pruebas": RES}, indent=1, ensure_ascii=False) + "\n")
    print("%d de %d" % (n, len(RES)))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
