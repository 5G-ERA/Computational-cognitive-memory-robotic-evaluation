#!/usr/bin/env python3
"""Comprobación final, sólo lectura: lo que no se podía tocar tiene los sha medidos al empezar la sesión (19:35–19:50)."""
import hashlib, json, os
from pathlib import Path

V2 = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2")
R = V2.parent
CB = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
M = V2 / "c2c3_mantle"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
ESPERADO = {   # medidos al empezar (antes de crear c2c3_mantle)
    CB / "con_bedrock.sh": "a22636c7ce10c5c95c26187ae57ecb3a49ed1ab7f90b15777f5edaaf3626f09a",
    CB / "tope.json": "c2b948e0a0a31ca50aa80a6b54550d72d3c3fd8e6cc6c2805cd5355e5df5875e",
    CB / "gasto.jsonl": "d7bc6d08952cbb627e022e7fde8ee4c51b3761f1a8ba65075081eabea49da5b6",
    R / "arnes" / "arnes_api.py": "6dcd1efa16d9c8d9ed3b9e8a3b67247eff23ad8e925749020e6d4ab2bdefde2e",
    R / "sesion_2026-11-25_fases_4_a_13" / "llm" / "corre_llm.py": "98bed5d6a5a45e443c3246071fd06e006edc5fb64cdb9474f24dbb64848765d9",
    R / "sesion_2026-11-25_fases_4_a_13" / "llm" / "llm_comun.py": "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8",
    R / "sesion_2026-11-25_fases_4_a_13" / "escalera" / "escalera.py": "10d0eefc5d019a943814744190a44156027040ff57e57eac133931c9912e7d56",
    R / "sesion_2026-11-25_fases_4_a_13" / "llm" / "config" / "config_bedrock_PLANTILLA.json": "ab8bbef0d97e457805f8ddeb5513969919b2105ac51cad9674c511b5b64763ad",
    V2 / "c2_preparado" / "prep_C2_v2" / "mensajes.json": "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1",
    V2 / "c2_preparado" / "prep_C2_v2" / "manifiesto.json": "e94d52bb15b5fbf2e865c46e9e5574201dfaca571181f08402761dc31075f4bb",
    V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte" / "mensajes.json": "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548",
    V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte" / "manifiesto.json": "62738e83f2ba7a6fdacbb8ee900a2386c47aca5717e4e673fca3008057af1350",
    V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json": "fc3cb03bfcfbdf5522e9a79c991be731267e214721c7adfafba99b114612bef1",
    V2 / "c2c3_terra" / "LISTO_TERRA.md": "835e6c42ed316536b3437f0900b219cffdaa876a6bcaecc0741c3bcdeb867002",
    V2 / "c2c3_terra" / "MANTLE_TERRA.md": "1faf63d6ad668d78d0355dcfefbbc9d43e287b67c0ed57a72f3016a0334bc7be",
    V2 / "c2c3_terra" / "DESVIACION_TERRA.md": "bb00bae5ad3f7e32b40fa1feb4c1f897cb59da952d2bc3295cf884951f0cbf04",
    V2 / "c2c3_terra" / "ARREGLOS_TERRA.md": "2ee5d9030a5d0f2efd7d99cdfe25e74f65ed5e9859ec7713d617488b47d4c53b",
    V2 / "c2c3_terra" / "MANIFIESTO_TERRA.json": "3e73592b8af9a0f92b740058abb907fdb1fce8de7680727a998b073a665e3d91",
    V2 / "c2c3_terra" / "ordenes_C2_terra.txt": "2648b2f67200a9bd652f8c66b1cefb8b6d86fa8f42990844e956e7c60b18c1fc",
    V2 / "c2c3_terra" / "ordenes_C3_terra.txt": "733af4c2103ddef25e2fb29801d4518d2e5e7021060031a84e7a81efe1ab6d88",
    V2 / "c2c3_terra" / "config" / "config_bedrock_terra.json": "8862b6a2b3df5a39b7a7c71f9c86db3dfafb8446c748d5f65a33c4a059e93ee4",
    V2 / "c2c3_terra" / "config" / "config_bedrock_terra_base.json": "d7b02479c784c68b3b970adc8f2d25e228c0418c94cbe7280929160c826bb2d4",
    V2 / "c2c3_terra" / "real" / "C2" / "AUTORIZACION_sonda_fallida_1.txt": "e016d11ccb8ff12558e06bef39fc34e77226a75f4f02119f49ce5e0c38351c19",
    V2 / "c2c3_terra" / "real" / "C2" / "AUTORIZACION_sonda.txt": "de7c1644c6a2be534dfeaece5a15a6d85006ce34d27bbd032045f768b657250e",
    V2 / "c2c3_terra" / "real" / "sondas_modelos" / "AUTORIZACION_sondas_modelos.txt": "0689ea521ed54da2495f506393aa6f878ad80edfcc02da6252bb392093f55891",
    V2 / "c2c3_terra" / "real" / "sondas_modelos" / "resultado_1.json": "d6e2e160b6c4378b02cdfcdc6095b88e986b0b0ee0cdcd794621f9e270fa5fde",
    V2 / "c2c3_terra" / "real" / "C2" / "sonda" / "sonda.json": "d3d9989cb5351163603a942ec05c321e2ab78b2bbee236348a8ed7d086184239",
    V2 / "c2c3_terra" / "real" / "C2" / "sonda_fallida_1" / "sonda.json": "f5513829abfefcaac910f880fb7c34eb26f2de3d23e02cd744d88771beafb980",
}
GUIONES_TERRA = {"ajusta_config_terra.py": "be1a17a0", "compara_precio.py": "4d1e2ea6", "comprueba_autorizacion.py": "880f7da2",
                 "comprueba_sonda.py": "d9cfcc62", "corre_terra.py": "dafc617c", "diag_D3.py": "96196bed",
                 "ensayo_seco_terra.py": "069aaae9", "escribe_autorizacion.py": "6a9f57c1", "escribe_manifiesto_terra.py": "7e89fe9d",
                 "escribe_ordenes_terra.py": "626d10be", "presupuesto_terra.py": "a7b6ae37", "servidor_falso_terra.py": "18ba3ad7",
                 "sonda_terra.py": "6d1b476f", "tokens_transporte.py": "5597c1a3"}
malos = [str(p) for p, h in ESPERADO.items() if sha(p) != h]
malos += [g for g, h in GUIONES_TERRA.items() if not sha(V2 / "c2c3_terra" / "guiones" / g).startswith(h)]
print("ficheros que no se podían tocar, con el sha del principio: %d de %d%s" % (
    len(ESPERADO) + len(GUIONES_TERRA) - len(malos), len(ESPERADO) + len(GUIONES_TERRA), "" if not malos else " · CAMBIADOS: %s" % malos))
filas = [json.loads(x) for x in (CB / "gasto.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
print("libro real: %d filas, %d llamadas, %.4f $" % (len(filas), sum(x["llamadas"] for x in filas), sum(x["reserva_usd"] for x in filas)))
# lo más nuevo de c2c3_terra (nombres y fechas, sin abrir): nada posterior a las 19:33 de hoy
nuevo = 0.0
for raiz, dirs, fichs in os.walk(V2 / "c2c3_terra"):
    for x in fichs + dirs:
        nuevo = max(nuevo, os.stat(os.path.join(raiz, x)).st_mtime)
import time
print("lo último modificado dentro de c2c3_terra:", time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(nuevo)))
for d in sorted(M.iterdir()):
    if (d / "config" / "VARIANTES.json").is_file():
        ens = sorted(d.glob("ensayo_seco_*"))
        r = json.loads((ens[-1] / "RESULTADO.json").read_text()) if ens else {}
        man = json.loads((d / ("MANIFIESTO_%s.json" % d.name)).read_text())
        e = man.get("ensayo_en_seco")
        print("%-14s real/: %s · logs/: %s · ensayos: %s · %s de %s · manifiesto: %s" % (
            d.name, (d / "real").exists(), (d / "logs").exists(), [x.name for x in ens], r.get("pasan"), r.get("total"),
            e if isinstance(e, str) else {k: e[k] for k in ("pasan", "total", "mismos_guiones_que_ahora", "mismo_lanzador_que_ahora")}))
print("cerrojo real en c2c3_mantle:", (M / ".corre_mantle.cerrojo").exists(), "· ficheros sueltos:", sorted(p.name for p in M.iterdir() if p.is_file()))
print("__pycache__ en guiones:", (M / "guiones" / "__pycache__").exists())
