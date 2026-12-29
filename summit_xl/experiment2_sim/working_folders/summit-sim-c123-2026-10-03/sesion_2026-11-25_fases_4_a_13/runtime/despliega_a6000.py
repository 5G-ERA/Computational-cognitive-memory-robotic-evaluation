#!/usr/bin/env python3
"""EL DESPLIEGUE en la A6000, byte a byte y fijado por el acta · RONDA 21, 28-nov-2026 (D3′; runtime_humo/RONDA21.md).

D3′ pide que la A6000 corra «con el código desplegado byte a byte y fijado por sha en el acta». El acta ya fija CADA fichero que define
el experimento (su lista blanca, «ficheros», y las carpetas enteras, «arboles»), con rutas relativas a su carpeta. Dentro del contenedor
de la A6000 el árbol del anfitrión (~/summit_banco_a6) está en /home/ros/summit_sesiones, la ruta de gpuedge: así que desplegar es
copiar a la A6000, a la misma ruta relativa, TODO lo del acta que en gpuedge cuelga de /home/ros/summit_sesiones, más lo que el acta no
lista y hace falta para correr (el acta misma, el congelado del runtime y el venv del PY_RT, comprobado por sha fichero a fichero); y
lo que cuelga de otro sitio (/opt/ros/…, /home/ros/summit_sim2d_v2/…) tiene que estar DENTRO DE LA IMAGEN con el mismo sha (medido en
la RONDA 21: los dos setup.bash y /usr/bin/python3.10 son los de gpuedge).

  (gpuedge, tras el paso 8: el congelado escrito)
  python3 despliega_a6000.py lista --acta ACTA --acta-sha SHA --salida DESPLIEGUE_A6000.txt
      · una línea por fichero «sha256  ruta relativa a /home/ros/summit_sesiones», ordenadas, y al final las de fuera de ahí como
        «# fuera <sha> <ruta>» (las que tiene que traer la imagen). PARA si algo del acta es de D4 (el tar, cualquier carpeta «D4_…» de un banco,
        rt_D4_sellado, resultados_D4_sellados) o no existe. Imprime cuántos y el sha del fichero.
  (A6000, anfitrión, tras copiar con «rsync -a --files-from» las rutas de la lista a ~/summit_banco_a6/)
  python3 despliega_a6000.py comprueba --lista DESPLIEGUE_A6000.txt --lista-sha SHA [--raiz ~/summit_banco_a6]
      · cada ruta con su sha bajo la raíz; NADA de D4 en la lista; imprime cuántos casan y cuáles no (por su ruta). rc 0 sólo si
        casan todos.
  Lo de dentro de la imagen se comprueba con «docker run --rm <ID> sha256sum …» (paso 9c del procedimiento).

RONDA 22 (28-nov-2026; REVISION_RONDA21 m-1 y m-4; runtime_humo/RONDA22.md):
  · (m-1) una línea «enlace  RUTA -> DESTINO» pasa las mismas reglas que un fichero (el veto de D4, ni ruta absoluta ni «..»), y su
    DESTINO también: uno relativo no puede salir de la raíz ni caer en el veto; uno absoluto sólo puede ser el python del sistema
    (ENLACES_ABSOLUTOS: el venv lo lleva así). «lista» aplica lo mismo y PARA si no.
  · (m-4) «lista» veta también por CONTENIDO: un fichero con el sha de algo que sacó de D4 una apertura (la vista, meta_D4.jsonl, los
    registros; rt/acta.shas_contenido_d4) y cualquier ruta con un componente «vista_D4…» o «meta_D4…», aunque esté suelto.
"""
import argparse, hashlib, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CONTENEDOR = "/home/ros/summit_sesiones"
VETO = re.compile(r"(^|/)(D4_[^/]*|rt_D4_sellado[^/]*|resultados_D4_sellados[^/]*|registro_aperturas_D4\.jsonl|vista_D4[^/]*|meta_D4[^/]*)(/|$)",
                  re.I)   # toda «D4_…»; RONDA 22 (m-4): y una vista_D4/meta_D4 suelta
ENLACES_ABSOLUTOS = ("/usr/bin/python3", "/usr/bin/python3.10")   # RONDA 22 (m-1): los únicos destinos absolutos de un enlace (el venv)


def enlace_malo(r, dst):
    """RONDA 22 (m-1): motivo (texto) si el enlace `r` (ruta relativa a la raíz) → `dst` no puede ir en la lista; None si puede."""
    if VETO.search(r) or r.startswith("/") or ".." in r.split("/"):
        return "%s: no puede ir en la lista" % r
    if os.path.isabs(dst):
        return None if dst in ENLACES_ABSOLUTOS else "%s -> %s: un enlace absoluto sólo al python del sistema %s" % (r, dst, ENLACES_ABSOLUTOS)
    d = os.path.normpath(os.path.join(os.path.dirname(r), dst))
    if d.startswith("..") or os.path.isabs(d) or VETO.search(d):
        return "%s -> %s: el destino sale de la raíz o es de D4" % (r, dst)
    return None


def _sha(r):
    h = hashlib.sha256()
    with open(r, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""):
            h.update(x)
    return h.hexdigest()


def rutas(A, AC):
    """[(ruta absoluta en gpuedge)] de todo lo que hay que llevar: la lista blanca, los árboles, el acta, el congelado del runtime y el
    venv del PY_RT (fichero a fichero, sin seguir enlaces fuera de él)."""
    out = set(AC.blanca(A))
    for c in (A.get("arboles") or {}):
        C = AC.ab(A, c)
        for d, _, fs in os.walk(C):
            out.update(os.path.join(d, f) for f in fs)
    out.add(A["_ruta"]); out.add(os.path.join(AC.ab(A, A["rt"]), "congelado.json"))
    py = AC.valores(A).get("PY_RT") or ""
    venv = os.path.dirname(os.path.dirname(py)) if py.endswith("/bin/python") else None
    enl = {}
    if venv and os.path.isfile(os.path.join(venv, "pyvenv.cfg")):
        for d, ds, fs in os.walk(venv):
            for f in fs + [x for x in ds if os.path.islink(os.path.join(d, x))]:
                r = os.path.join(d, f)
                if os.path.islink(r):
                    enl[r] = os.readlink(r)               # bin/python → /usr/bin/python3.10: el enlace, no su destino
                elif not f.endswith(".pyc"):
                    out.add(r)
            ds[:] = [x for x in ds if x != "__pycache__" and not os.path.islink(os.path.join(d, x))]
    return sorted(out), enl


def lista(A, AC, salida):
    dentro, fuera, malos = [], [], []
    tar = ((A.get("muestra") or {}).get("d4") or {}).get("tar_sha256")
    contenido = AC.shas_contenido_d4(A)                               # RONDA 22 (m-4): lo que sacó de D4 una apertura, por sha
    fs, enl = rutas(A, AC)
    for r, dst in sorted(enl.items()):
        if r.startswith(CONTENEDOR + "/"):
            m = enlace_malo(os.path.relpath(r, CONTENEDOR), dst)       # RONDA 22 (m-1)
            if m:
                malos.append(m); continue
            dentro.append("enlace  %s -> %s" % (os.path.relpath(r, CONTENEDOR), dst))
    for r in fs:
        if VETO.search(r):
            malos.append("%s es de D4: no va a la A6000" % r); continue
        if not os.path.isfile(r):
            malos.append("%s no existe" % r); continue
        s = _sha(r)
        if s == tar:
            malos.append("%s es el tar de D4" % r); continue
        if s in contenido:                                            # RONDA 22 (m-4)
            malos.append("%s tiene el contenido de %s: no va a la A6000" % (r, contenido[s])); continue
        if r.startswith(CONTENEDOR + "/"):
            dentro.append("%s  %s" % (s, os.path.relpath(r, CONTENEDOR)))
        else:
            fuera.append("# fuera %s %s" % (s, r))
    if malos:
        sys.exit("despliega_a6000: PARA · %s" % "; ".join(malos[:6]))
    if os.path.exists(salida):
        sys.exit("despliega_a6000: PARA · %s ya existe: no se pisa" % salida)
    open(salida, "w").write("\n".join(sorted(dentro) + sorted(fuera)) + "\n")
    return len(dentro), len(fuera), _sha(salida)


def comprueba(lst, lst_sha, raiz):
    if len(str(lst_sha)) != 64 or _sha(lst) != lst_sha:
        sys.exit("despliega_a6000: PARA · la lista %s no tiene el sha tecleado" % lst)
    bien, mal = 0, []
    for l in open(lst):
        l = l.rstrip("\n")
        if not l or l.startswith("#"):
            continue
        s, r = l.split("  ", 1)
        if s == "enlace":                                             # «enlace  ruta -> destino»: el enlace, tal cual
            r, dst = r.split(" -> ", 1); f = os.path.join(raiz, r)
            m = enlace_malo(r, dst)                                   # RONDA 22 (m-1): las reglas de un fichero, y su destino
            if m:
                mal.append(m); continue
            if os.path.islink(f) and os.readlink(f) == dst:
                bien += 1
            else:
                mal.append(r)
            continue
        if VETO.search(r) or r.startswith("/") or ".." in r.split("/"):
            mal.append("%s: no puede ir en la lista" % r); continue
        f = os.path.join(raiz, r)
        if os.path.isfile(f) and not os.path.islink(f) and _sha(f) == s:
            bien += 1
        else:
            mal.append(r)
    return bien, mal


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="orden", required=True)
    p = sp.add_parser("lista"); p.add_argument("--acta", required=True); p.add_argument("--acta-sha", required=True); p.add_argument("--salida", required=True)
    p = sp.add_parser("comprueba"); p.add_argument("--lista", required=True); p.add_argument("--lista-sha", required=True)
    p.add_argument("--raiz", default=os.path.expanduser("~/summit_banco_a6"))
    a = ap.parse_args()
    if a.orden == "lista":
        from rt import acta as AC
        try:
            A = AC.lee(a.acta, a.acta_sha)
        except AC.Rechazo as e:
            sys.exit("despliega_a6000: PARA · acta: %s" % e)
        n, m, s = lista(A, AC, a.salida)
        print("lista %s · %d ficheros bajo %s · %d de fuera (en la imagen) · sha %s" % (a.salida, n, CONTENEDOR, m, s))
    else:
        bien, mal = comprueba(a.lista, a.lista_sha, a.raiz)
        print("comprueba: %d casan · %d NO: %s" % (bien, len(mal), mal[:10]))
        sys.exit(0 if not mal else 1)


if __name__ == "__main__":
    main()
