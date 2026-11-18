"""Ejecuta las pruebas automáticas y devuelve sus resultados (evidencia de las Tablas 17 y 18).

Cada prueba se ejecuta por separado: si una falla o lanza un error, las demás siguen.
"""
import time
import unittest
from dataclasses import dataclass

from polleria.dominio.entidades import Usuario
from .permisos import Permiso, exigir

# PU: tests/test_casos_uso.py (memoria)  ·  PS: tests/test_sistema.py (PostgreSQL de prueba)
MODULOS_PRUEBAS = ["tests.test_casos_uso", "tests.test_sistema"]

APROBADA, FALLO, OMITIDA = "Aprobada", "Falló", "Omitida"


@dataclass
class ResultadoPrueba:
    tipo: str          # PU o PS
    codigo: str        # PU-01, PS-04...
    referencia: str    # CP-01, HU-02, RNF-04...
    caso: str
    entrada: str
    esperado: str
    obtenido: str
    estado: str        # Aprobada, Falló u Omitida
    segundos: float

    @property
    def aprobada(self) -> bool:
        return self.estado == APROBADA


def _aplanar(suite):
    for elemento in suite:
        if isinstance(elemento, unittest.TestSuite):
            yield from _aplanar(elemento)
        else:
            yield elemento


def _describir(prueba):
    """Docstring (una línea): CÓDIGO | referencia | caso | entrada | resultado esperado."""
    doc = (prueba._testMethodDoc or "").strip().splitlines()
    partes = [p.strip() for p in (doc[0] if doc else "").split("|")]
    if len(partes) == 5:
        return partes
    nombre = prueba.id().rsplit(".", 1)[-1]
    return [nombre, "—", nombre, "—", "—"]


def _ultima_linea(texto: str) -> str:
    lineas = [l for l in texto.strip().splitlines() if l.strip()]
    return lineas[-1].strip() if lineas else texto


class EjecutarPruebas:
    def ejecutar(self, usuario: Usuario) -> list:
        exigir(usuario, Permiso.EJECUTAR_PRUEBAS)
        resultados = []
        for modulo in MODULOS_PRUEBAS:
            suite = unittest.defaultTestLoader.loadTestsFromName(modulo)
            for prueba in _aplanar(suite):
                resultados.append(self._ejecutar_una(prueba))
        return sorted(resultados, key=lambda r: (r.tipo != "PU", r.codigo))

    @staticmethod
    def _ejecutar_una(prueba) -> ResultadoPrueba:
        codigo, referencia, caso, entrada, esperado = _describir(prueba)
        resultado = unittest.TestResult()
        inicio = time.perf_counter()
        prueba.run(resultado)
        segundos = time.perf_counter() - inicio
        fallos = resultado.failures + resultado.errors
        if fallos:
            obtenido, estado = "FALLÓ: " + _ultima_linea(fallos[0][1]), FALLO
        elif resultado.skipped:
            obtenido, estado = "No se ejecutó: " + resultado.skipped[0][1], OMITIDA
        else:
            obtenido = getattr(prueba, "obtenido", None) or "Se cumplió lo esperado"
            estado = APROBADA
        tipo = codigo[:2] if codigo[:3] in ("PU-", "PS-") else "—"
        return ResultadoPrueba(tipo, codigo, referencia, caso, entrada, esperado,
                               obtenido, estado, segundos)
