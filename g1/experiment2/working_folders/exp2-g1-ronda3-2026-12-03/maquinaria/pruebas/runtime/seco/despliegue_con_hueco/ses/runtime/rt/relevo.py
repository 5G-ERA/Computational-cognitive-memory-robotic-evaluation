#!/usr/bin/env python3
"""Ronda 3 · el relevo, lado del runtime (CONTRATO_INTERFACES.md §7) · 3-dic-2026.

El runtime deja la petición en <carpeta>/peticion_<id>.json y espera <carpeta>/respuesta_<id>.json, que escribe el relevo del
Mac (o relevo_falso.py en un ensayo en seco). Aquí no hay ningún modelo ni red: sólo ficheros.

  · Las dos se escriben ENTERAS de una vez: un temporal con punto delante en la misma carpeta, fsync y os.replace. Quien lee
    no ve nunca un fichero a medias si el otro lado hace lo mismo; si aun así una respuesta no se puede leer, se reintenta
    hasta el tope.
  · Un id sólo se usa una vez: si ya hay petición o respuesta con ese id, no se pregunta (RuntimeError).
  · La espera tiene un tope declarado (tope_s). Si se acaba, no hay decisión: quien llama hace Abort y lo registra (§7).
    El robot espera parado mientras tanto: este tope es lo ÚNICO que corre entre colocar el robot y decidir.

pregunta(peticion) → (respuesta | None, info), con info = {peticion_id, peticion_sha256, respuesta_sha256, estado, espera_s,
tope_s, detalle}; estado: «respondida» | «tope» | «respuesta_ilegible» | «id_distinto» | «caido».

EL LATIDO (M-A de la recomprobación; coordinación, 3-dic por la noche): el relevo del Mac reescribe <carpeta>/latido_relevo.json
cada LATIDO_CADA_S segundos desde un hilo propio, también mientras espera al modelo. Con latido_max_s, si mientras se espera la
respuesta el latido no CAMBIA en latido_max_s segundos (contados con el reloj de aquí: no se comparan relojes de dos máquinas), el
relevo está CAÍDO: estado «caido», sin esperar al tope. Un relevo vivo con un modelo lento sigue latiendo y llega al tope: eso es
un tope de tiempo, no atribuible. La caída sí es atribuible (I4, comun/atribucion.py).

EL RELOJ (L3 de la recomprobación 3): time.monotonic, para el latido y para el tope. Sólo se miden duraciones, y un reloj de
pared que salta (NTP, cambio de hora) daría un «caído» falso si salta hacia delante más de latido_max_s, o retrasaría la caída
si salta hacia atrás.
"""
import hashlib
import json
import os
import re
import time

PREFIJO_PETICION, PREFIJO_RESPUESTA = "peticion_", "respuesta_"
LATIDO = "latido_relevo.json"                       # lo reescribe el relevo del Mac (relevo_mac.py) cada LATIDO_CADA_S
LATIDO_CADA_S = 20
ID_VALIDO = re.compile(r"^[A-Za-z0-9_.-]{1,160}$")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def ruta_peticion(carpeta, ident):
    return os.path.join(carpeta, "%s%s.json" % (PREFIJO_PETICION, ident))


def ruta_respuesta(carpeta, ident):
    return os.path.join(carpeta, "%s%s.json" % (PREFIJO_RESPUESTA, ident))


def escribe_entero(ruta, obj):
    """El JSON entero de una vez (temporal con punto + fsync + os.replace). Devuelve el sha256 de los bytes escritos."""
    b = (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")
    tmp = os.path.join(os.path.dirname(ruta), ".%s.%d.tmp" % (os.path.basename(ruta), os.getpid()))
    with open(tmp, "wb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)
    return sha256(b)


def huerfanas(carpeta):
    """Ids de las peticiones que no tienen respuesta (p. ej. de una corrida cortada a mano)."""
    if not os.path.isdir(carpeta):
        return []
    out = []
    for n in sorted(os.listdir(carpeta)):
        if n.startswith(PREFIJO_PETICION) and n.endswith(".json"):
            ident = n[len(PREFIJO_PETICION):-len(".json")]
            if not os.path.exists(ruta_respuesta(carpeta, ident)):
                out.append(ident)
    return out


class Relevo:
    def __init__(self, carpeta, tope_s, paso_s=0.5, reloj=time.monotonic, duerme=time.sleep, latido_max_s=None):
        self.carpeta, self.tope_s, self.paso_s = os.path.abspath(carpeta), float(tope_s), float(paso_s)
        self.reloj, self.duerme = reloj, duerme
        self.latido_max_s = None if latido_max_s is None else float(latido_max_s)
        if self.tope_s <= 0 or (self.latido_max_s is not None and self.latido_max_s <= 0):
            raise ValueError("el tope del relevo tiene que ser positivo")
        os.makedirs(self.carpeta, exist_ok=True)

    def latido(self):
        """Los bytes del latido del relevo, o None si no está."""
        try:
            with open(os.path.join(self.carpeta, LATIDO), "rb") as f:
                return f.read()
        except OSError:
            return None

    def pregunta(self, peticion):
        ident = peticion.get("id")
        if not isinstance(ident, str) or not ID_VALIDO.match(ident):
            raise ValueError("id de petición no válido: %r" % (ident,))
        rp, rr = ruta_peticion(self.carpeta, ident), ruta_respuesta(self.carpeta, ident)
        if os.path.exists(rp) or os.path.exists(rr):
            raise RuntimeError("el id %s ya se usó en %s: no se pregunta dos veces" % (ident, self.carpeta))
        info = dict(peticion_id=ident, peticion_sha256=escribe_entero(rp, peticion), respuesta_sha256=None, estado=None,
                    espera_s=None, tope_s=self.tope_s, detalle=None)
        t0 = self.reloj()
        visto, cambio = self.latido(), t0
        while True:
            if os.path.exists(rr):
                try:
                    with open(rr, "rb") as f:
                        b = f.read()
                    r = json.loads(b.decode("utf-8"))
                except (OSError, ValueError) as ex:
                    if self.reloj() - t0 > self.tope_s:
                        info.update(estado="respuesta_ilegible", espera_s=round(self.reloj() - t0, 2),
                                    detalle="%s: %s" % (type(ex).__name__, str(ex)[:160]))
                        return None, info
                    self.duerme(self.paso_s)
                    continue
                info.update(respuesta_sha256=sha256(b), espera_s=round(self.reloj() - t0, 2))
                if not isinstance(r, dict) or r.get("id") != ident:
                    info.update(estado="id_distinto", detalle="la respuesta dice id %r" % (r.get("id") if isinstance(r, dict) else None,))
                    return None, info
                info["estado"] = "respondida"
                return r, info
            ahora = self.reloj()
            if self.latido_max_s is not None:
                lat = self.latido()
                if lat != visto:
                    visto, cambio = lat, ahora
                elif ahora - cambio > self.latido_max_s:
                    info.update(estado="caido", espera_s=round(ahora - t0, 2),
                                detalle="el relevo no late: %s no ha cambiado en %.0f s (%s)" % (
                                    LATIDO, ahora - cambio, "no está" if lat is None else "está, sin cambiar"))
                    return None, info
            if ahora - t0 > self.tope_s:
                info.update(estado="tope", espera_s=round(ahora - t0, 2),
                            detalle="sin respuesta en %.0f s (tope declarado)" % self.tope_s)
                return None, info
            self.duerme(self.paso_s)
