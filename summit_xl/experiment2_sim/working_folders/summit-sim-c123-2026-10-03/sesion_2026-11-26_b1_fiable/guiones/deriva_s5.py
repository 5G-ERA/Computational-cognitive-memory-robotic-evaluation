#!/usr/bin/env python3
"""Candidatos de la tanda S (CRITERIOS_V5.md §4.1, 26-nov-2026): copias de A1.yaml que sólo cambian la línea
«inflation_radius: 0.15» del global_costmap. No corre nada.

  python3 deriva_s5.py A1.yaml DIR_SALIDA
"""
import difflib, hashlib, json, os, shutil, sys

A1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
VIEJA = "        inflation_radius: 0.15\n"
CAND = {"I20": "0.20", "I25": "0.25"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    src, out = sys.argv[1], sys.argv[2]
    raw = open(src, "rb").read()
    assert sha(raw) == A1_SHA, "A1.yaml no es B1"
    t = raw.decode()
    assert t.count(VIEJA) == 1, "la línea de la inflación no es única"
    os.makedirs(out, exist_ok=True)
    shutil.copyfile(src, os.path.join(out, "A1.yaml"))
    man = [dict(id="A1", sha256=A1_SHA, inflation_radius=0.15, cambio="ninguno (B1 congelado)")]
    for k, v in CAND.items():
        n = t.replace(VIEJA, VIEJA.replace("0.15", v))
        dif = [l for l in difflib.unified_diff(t.splitlines(), n.splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        assert len(dif) == 2, dif
        open(os.path.join(out, k + ".yaml"), "w").write(n)
        man.append(dict(id=k, sha256=sha(n.encode()), inflation_radius=float(v), cambio=" / ".join(d.strip() for d in dif)))
    json.dump(man, open(os.path.join(out, "MANIFIESTO.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(man, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
