#!/usr/bin/env python3
"""Regla B · línea base: compara los informes de corre_prueba.py de las dos copias (antes / después) → LINEA_BASE.json.
Mismas comprobaciones (por nombre) y mismo resultado de cada una; y que cada copia importó SU llm_comun (ruta y sha256),
también en los subprocesos (el llm_comun_sha256 de todas las validacion.json que escribió `corre_llm.py valida`).
  compara_linea_base.py DIR_LINEA_BASE"""
import hashlib, json, re, subprocess, sys
from pathlib import Path

RB = Path(__file__).resolve().parents[1]
VIVO_ULTIMO = {"prueba_llm": 109, "prueba_adaptador": 14, "prueba_razonamiento": 76, "prueba_escalera (entera, 6 bloques)": 96}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sin_sello(nombre):
    """El nombre de una comprobación sin lo que cambia de una corrida a otra (rutas con el sello de la hora)."""
    return re.sub(r"\d{8}_\d{6}", "<sello>", nombre).replace("/antes/", "/<copia>/").replace("/despues/", "/<copia>/")


def main():
    LB = Path(sys.argv[1]).resolve()
    esperado = {"antes": sha(RB / "staging_antes" / "llm" / "llm_comun.py"), "despues": sha(RB / "staging" / "llm" / "llm_comun.py")}
    out = {"hecho": subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip(),
           "llm_comun_esperado": esperado, "ultima_corrida_en_vivo_27nov": VIVO_ULTIMO, "pruebas": {}}
    todo = True
    for f in sorted((LB / "antes").glob("*.json")):
        a = json.loads(f.read_text())
        d = json.loads((LB / "despues" / f.name).read_text())
        fila = {}
        for x, r in (("antes", a), ("despues", d)):
            imp = r["importado_en_este_proceso"].get("llm_comun", {})
            sub = r["llm_comun_sha256_en_las_validacion_json_de_los_subprocesos"]
            fila[x] = {"pasan": r["pasan"], "total": r["total"], "rc": r["rc"], "error": r["error"], "segundos": r["segundos"],
                       "script_sha256": r["script_sha256"], "llm_comun_importado": imp.get("fichero"),
                       "llm_comun_sha256": imp.get("sha256"),
                       "importo_el_de_su_copia": imp.get("sha256") == esperado[x] and ("/espejo/%s/" % x) in str(imp.get("fichero")),
                       "validacion_json_de_subprocesos": sub,
                       "subprocesos_con_el_de_su_copia": set(sub) <= {esperado[x]}}
        na = [(sin_sello(n), p) for n, p in (a["pruebas"] or [])]
        nd = [(sin_sello(n), p) for n, p in (d["pruebas"] or [])]
        fila["mismas_comprobaciones_y_mismo_resultado"] = na == nd and bool(na)
        fila["distintas"] = [[x, y] for x, y in zip(na, nd) if x != y][:10]
        fila["mismo_script"] = a["script_sha256"] == d["script_sha256"]
        fila["bloques"] = a.get("bloques")
        bien = (fila["mismas_comprobaciones_y_mismo_resultado"] and fila["mismo_script"]
                and all(fila[x]["pasan"] == fila[x]["total"] and fila[x]["rc"] == 0 and fila[x]["importo_el_de_su_copia"]
                        and fila[x]["subprocesos_con_el_de_su_copia"] for x in ("antes", "despues")))
        fila["bien"] = bien
        todo = todo and bien
        out["pruebas"][f.stem] = fila
        print("%-34s antes %s de %s · después %s de %s · mismas comprobaciones y resultados: %s · cada una con su llm_comun: %s"
              % (f.stem, fila["antes"]["pasan"], fila["antes"]["total"], fila["despues"]["pasan"], fila["despues"]["total"],
                 fila["mismas_comprobaciones_y_mismo_resultado"],
                 all(fila[x]["importo_el_de_su_copia"] and fila[x]["subprocesos_con_el_de_su_copia"] for x in ("antes", "despues"))))
    out["todo_bien"] = todo
    (LB / "LINEA_BASE.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("todo bien:", todo)
    sys.exit(0 if todo else 1)


if __name__ == "__main__":
    main()
