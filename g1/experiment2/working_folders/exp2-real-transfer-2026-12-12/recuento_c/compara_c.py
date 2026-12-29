# Compares my outputs with the independent recount, value by value. Prints counts of values compared and differences.
import json
r = json.load(open("recuento_c/recuento_c.json")); c1 = r["check1_B_inherits_A"]; c2 = r["check2_conflicting_pairs_by_lighting"]
mc = json.load(open("parte0/salida_conflictos_por_luz.json")); mh = json.load(open("parte0/salida_hereda_DRAFT2.json"))
dif = []; n = 0
def eq(nombre, a, b):
    global n; n += 1
    if a != b: dif.append((nombre, a, b))
M = {"events": "events", "safe_successes": "safe_successes", "cells": "cells", "cells_under_5": "cells_fewer_than_5_events",
     "conflicting_pairs": "conflicting_pairs", "conflicting_cells": "conflicting_cells", "events_in_conflicting_cells": "events_in_conflicting_cells"}
for mio, suyo in (("primary_label", "y_primaria"), ("detector_label", "y_sensibilidad")):
    for cm, cs in (("all_136_under_v1.1", "all"), ("lighting_adequate", "luz_adequate"), ("lighting_inadequate", "luz_inadequate")):
        for a, b in M.items(): eq("%s/%s/%s" % (mio, cm, a), mc[mio][cm][a], c2["by_label"][suyo][cs][b])
for k, v in mc["lighting_values"].items(): eq("luz/" + k, v, c2["luz_counts"][k])
for k in ("meta_parametros", "roles", "relaciones", "envolventes"):
    L = c1["lists"][k]
    eq("kept/" + k, mh["kept"][k], "%d of %d" % (L["kept_A_in_B"], L["n_A"])); eq("added/" + k, mh["added"][k], L["added_B_not_in_A"])
eq("keys", mh["keys_v2.0"], c1["top_level_keys_B"]); eq("new key", ["alcance"], c1["keys_B_not_in_A"])
it = c1["added_meta_parametros"]["items"][0]
eq("check2", mh["check_2_added_only_lighting_by_people"], c1["added_meta_parametros"]["count"] == 1 and it["nombre"] == "lighting" and it["puesto_por"] == "people" and it["dominio_distinct_values"] == 2)
eq("check3", mh["check_3_no_rule_uses_lighting"], it["nombre_in_canonical_roles_relaciones_envolventes_substring"] is False)
flat = json.dumps(c1)
print("campos de envolventes y alcance en el recuento:", [k for k in c1 if k not in ("lists", "added_meta_parametros")])
json.dump({"values_compared": n, "differences": dif}, open("recuento_c/comparacion_c.json", "w"), indent=1)
print("valores comparados:", n, "| diferencias:", len(dif), dif[:5])
for k in c1:
    if "envol" in k.lower() or "alcance" in k.lower() or "rule" in k.lower() or "extra" in k.lower(): print(k, json.dumps(c1[k])[:420])
