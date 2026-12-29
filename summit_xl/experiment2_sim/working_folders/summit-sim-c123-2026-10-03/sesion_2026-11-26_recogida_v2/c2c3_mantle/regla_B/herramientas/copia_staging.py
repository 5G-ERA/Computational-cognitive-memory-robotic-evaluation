#!/usr/bin/env python3
"""Regla B · paso 1: copia de trabajo del validador (staging_antes y staging) desde el código vivo, SIN tocarlo.
Copia sólo lo necesario para ejecutar: no copia __pycache__, ficheros *.antes_*, retirado_gptoss_a6000 ni las carpetas de
corridas viejas de las pruebas (llm/pruebas/{adaptador,corrida,razonamiento}_* y escalera/prueba_sintetica/<sello>/: 2,2 GB
de salidas de pruebas anteriores, que no hacen falta para ejecutar nada). Comprueba por sha256 cada fichero copiado.
  /usr/bin/python3 -B copia_staging.py            (se niega si staging_antes o staging ya existen)
"""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

RB = Path(__file__).resolve().parents[1]
VIVO = RB.parents[2] / "sesion_2026-11-25_fases_4_a_13"
SUELTOS = {"llm": ["llm_comun.py", "corre_llm.py", "adapta_ccm.py"], "escalera": ["escalera.py", "prueba_escalera.py"]}
CARPETAS = {"llm": ["config", "esquemas", "prompts", "pruebas"], "escalera": ["prueba_sintetica"]}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lista():
    """[(relativo, origen)] de lo que se copia."""
    out = []
    for sub, fs in SUELTOS.items():
        out += [("%s/%s" % (sub, f), VIVO / sub / f) for f in fs]
    for sub, ds in CARPETAS.items():
        for d in ds:
            base = VIVO / sub / d
            for p in sorted(base.iterdir()):          # SÓLO el primer nivel: las subcarpetas son corridas viejas de pruebas
                if p.is_file() and ".antes_" not in p.name and not p.name.endswith(".pyc") and p.name != ".DS_Store":
                    out.append(("%s/%s/%s" % (sub, d, p.name), p))
    return out


def main():
    hora = subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()
    ficheros = lista()
    tabla = {}
    for destino in ("staging_antes", "staging"):
        D = RB / destino
        if D.exists():
            sys.exit("%s ya existe: no se pisa" % D)
    for destino in ("staging_antes", "staging"):
        D = RB / destino
        for sub, ds in CARPETAS.items():
            for d in ds:
                (D / sub / d).mkdir(parents=True, exist_ok=True)
        for rel, src in ficheros:
            dst = D / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)                 # sólo contenido: no arrastra atributos extendidos
            a, b = sha(src), sha(dst)
            if a != b:
                sys.exit("sha distinto al copiar %s" % rel)
            tabla.setdefault(rel, {"vivo": a})[destino] = b
    iguales = all(v["vivo"] == v["staging_antes"] == v["staging"] for v in tabla.values())
    out = {"hecho": hora, "vivo": str(VIVO), "n_ficheros": len(tabla), "todos_identicos_al_vivo": iguales,
           "no_copiado": ["__pycache__", "*.antes_*", "llm/retirado_gptoss_a6000", "llm/LLM_LISTO.md",
                          "llm/pruebas/{adaptador,corrida,razonamiento}_<sello>/ (corridas viejas de pruebas)",
                          "escalera/prueba_sintetica/<sello>/ (corridas viejas de pruebas)"],
           "sha256_al_copiar": tabla}
    (RB / "copia_staging.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("hecho", "n_ficheros", "todos_identicos_al_vivo")}, ensure_ascii=False))
    for rel in ("llm/llm_comun.py", "llm/corre_llm.py", "escalera/escalera.py"):
        print(rel, tabla[rel]["vivo"])


if __name__ == "__main__":
    main()
