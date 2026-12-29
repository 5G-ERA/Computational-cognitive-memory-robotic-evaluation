"""Carga mecánica de un adaptador AUTORIZADO de release/PH-17, sin dialecto de salida.

El adaptador Python autocontenido exporta verifica(crudo, contexto) -> lista de
motivos. Esta interfaz de maquinaria no define los campos de C2/C3. Su lógica,
mapeo y cualquier parser pertenecen a la release (P54 l.795), no a esta herramienta.
El digest esperado se recibe aparte, desde el congelado anclado por PH-23.
No es un sandbox para código hostil: sólo se ejecutan ficheros de release de confianza.
"""
import copy
import hashlib
import re
from pathlib import Path

class ContratoInvalido(ValueError):
    pass

class Contrato:
    def __init__(self, ruta, sha256_esperado, procedencia):
        if not isinstance(procedencia, str) or not procedencia.strip():
            raise ContratoInvalido('falta procedencia: release o resolución PH-17')
        if not isinstance(sha256_esperado, str) or not re.fullmatch('[0-9a-f]{64}', sha256_esperado):
            raise ContratoInvalido('PH-23: falta SHA-256 esperado del fichero congelado, pasado aparte')
        datos = Path(ruta).read_bytes()
        self.sha256 = hashlib.sha256(datos).hexdigest()
        if self.sha256 != sha256_esperado:
            raise ContratoInvalido('SHA-256 del contrato distinto del congelado (PH-23)')
        self.ruta, self.procedencia = str(Path(ruta).resolve()), procedencia
        espacio = {'__name__': 'adaptador_release_congelada', '__file__': self.ruta}
        # Se ejecutan los mismos bytes verificados; no se reabre el fichero.
        exec(compile(datos, self.ruta, 'exec'), espacio)
        self._verifica = espacio.get('verifica')
        if not callable(self._verifica):
            raise ContratoInvalido('el adaptador de release no exporta verifica(crudo, contexto)')

    def verifica(self, crudo, contexto):
        motivos = self._verifica(copy.deepcopy(crudo), copy.deepcopy(contexto))
        if not isinstance(motivos, list) or not all(isinstance(m, str) for m in motivos):
            raise ContratoInvalido('el adaptador no devolvió una lista de motivos')
        return motivos
