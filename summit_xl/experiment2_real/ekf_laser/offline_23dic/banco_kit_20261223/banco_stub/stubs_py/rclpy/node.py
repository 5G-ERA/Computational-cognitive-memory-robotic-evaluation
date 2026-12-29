from . import _apunta, _nodos


class _Sub(object):
    def __init__(self, tipo, tema, cb):
        self.tipo = tipo; self.tema = tema; self.cb = cb; self.ultimo = None; self.t = 0.0; self.n = 0


class Node(object):
    """Sólo suscripciones. Sin create_publisher, create_client ni nada que mande algo."""
    def __init__(self, nombre, **k):
        self.nombre = nombre; self._subs = []; _nodos.append(self); _apunta('Node %s' % nombre)

    def create_subscription(self, tipo, tema, cb, qos, **k):
        s = _Sub(tipo, tema, cb); self._subs.append(s); _apunta('create_subscription %s %s' % (getattr(tipo, '__name__', tipo), tema)); return s

    def destroy_subscription(self, s):
        if s in self._subs:
            self._subs.remove(s)
        _apunta('destroy_subscription %s' % s.tema); return True

    def destroy_node(self):
        self._subs = []; _apunta('destroy_node %s' % self.nombre)
