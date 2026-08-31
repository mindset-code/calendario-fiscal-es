"""Modelos tributarios, periodos y sus plazos de presentación.

Los plazos salen del calendario del contribuyente de la Agencia Tributaria
(sede.agenciatributaria.gob.es → Calendario del contribuyente). La estructura es
estable año a año; lo que cambia son las campañas —Renta, sobre todo—, que aquí
viven en una tabla fechada aparte y que la biblioteca **se niega a extrapolar**.
"""

from __future__ import annotations

from datetime import date
from enum import Enum

__all__ = [
    "CAMPANAS_RENTA",
    "CON_DOMICILIACION",
    "DIAS_DOMICILIACION",
    "REGLAS",
    "AnioNoVerificado",
    "Modelo",
    "ModeloDesconocido",
    "Periodo",
    "PeriodoNoAplicable",
    "Regla",
]

DIAS_DOMICILIACION = 5
"""El plazo con domiciliación bancaria acaba cinco días naturales antes."""


class ModeloDesconocido(ValueError):
    """El modelo pedido no está en la biblioteca."""


class PeriodoNoAplicable(ValueError):
    """Ese modelo no se presenta con esa periodicidad."""


class AnioNoVerificado(ValueError):
    """No hay dato verificado para ese año y no se va a inventar."""


class Modelo(str, Enum):
    """Modelos cubiertos, por su número oficial."""

    M100 = "100"   # Renta
    M111 = "111"   # Retenciones del trabajo y actividades profesionales
    M115 = "115"   # Retenciones por arrendamiento de inmuebles urbanos
    M123 = "123"   # Retenciones del capital mobiliario
    M130 = "130"   # Pago fraccionado IRPF, estimación directa
    M131 = "131"   # Pago fraccionado IRPF, estimación objetiva
    M180 = "180"   # Resumen anual de retenciones por arrendamientos
    M184 = "184"   # Entidades en régimen de atribución de rentas
    M190 = "190"   # Resumen anual de retenciones del trabajo
    M193 = "193"   # Resumen anual del capital mobiliario
    M200 = "200"   # Impuesto sobre Sociedades
    M202 = "202"   # Pago fraccionado del Impuesto sobre Sociedades
    M232 = "232"   # Operaciones vinculadas y paraísos fiscales
    M303 = "303"   # Autoliquidación del IVA
    M347 = "347"   # Operaciones con terceros
    M349 = "349"   # Operaciones intracomunitarias
    M390 = "390"   # Resumen anual del IVA
    M720 = "720"   # Bienes y derechos en el extranjero
    M721 = "721"   # Monedas virtuales en el extranjero

    def __str__(self) -> str:
        return self.value


class Periodo(str, Enum):
    """Periodo al que se refiere la declaración."""

    T1 = "1T"
    T2 = "2T"
    T3 = "3T"
    T4 = "4T"
    ANUAL = "anual"
    P1 = "1P"   # Pagos fraccionados del 202
    P2 = "2P"
    P3 = "3P"

    def __str__(self) -> str:
        return self.value


class Regla:
    """Cuándo se presenta un modelo para un periodo dado.

    ``desplazamiento`` es cuántos años después del ejercicio cae la
    presentación: 0 para el 1T (se presenta en abril del mismo año) y 1 para
    todo lo que se presenta al año siguiente (el 4T, los resúmenes anuales, el
    347, el Impuesto sobre Sociedades…).
    """

    __slots__ = ("desplazamiento", "dia_fin", "dia_inicio", "mes_fin", "mes_inicio")

    def __init__(
        self,
        mes_inicio: int,
        dia_inicio: int,
        mes_fin: int,
        dia_fin: int,
        desplazamiento: int = 0,
    ) -> None:
        self.mes_inicio = mes_inicio
        self.dia_inicio = dia_inicio
        self.mes_fin = mes_fin
        self.dia_fin = dia_fin
        self.desplazamiento = desplazamiento

    def fechas(self, ejercicio: int) -> tuple[date, date]:
        """Fechas nominales de inicio y fin, sin trasladar a día hábil."""
        anio = ejercicio + self.desplazamiento
        return (
            date(anio, self.mes_inicio, self.dia_inicio),
            date(anio, self.mes_fin, self.dia_fin),
        )


# Trimestres del grupo que cierra el día 20 de enero: retenciones.
_RETENCIONES_T = {
    Periodo.T1: Regla(4, 1, 4, 20),
    Periodo.T2: Regla(7, 1, 7, 20),
    Periodo.T3: Regla(10, 1, 10, 20),
    Periodo.T4: Regla(1, 1, 1, 20, desplazamiento=1),
}

# Trimestres del grupo que cierra el día 30 de enero: IVA y pagos de IRPF.
# La asimetría del 4T es real y se cuela en muchas hojas de cálculo: el 111 y
# el 115 vencen el 20 de enero, mientras el 303 y el 130 llegan al 30.
_IVA_IRPF_T = {
    Periodo.T1: Regla(4, 1, 4, 20),
    Periodo.T2: Regla(7, 1, 7, 20),
    Periodo.T3: Regla(10, 1, 10, 20),
    Periodo.T4: Regla(1, 1, 1, 30, desplazamiento=1),
}

REGLAS: dict[Modelo, dict[Periodo, Regla]] = {
    Modelo.M111: dict(_RETENCIONES_T),
    Modelo.M115: dict(_RETENCIONES_T),
    Modelo.M123: dict(_RETENCIONES_T),
    Modelo.M303: dict(_IVA_IRPF_T),
    Modelo.M130: dict(_IVA_IRPF_T),
    Modelo.M131: dict(_IVA_IRPF_T),
    Modelo.M349: dict(_IVA_IRPF_T),
    # Resúmenes y declaraciones anuales, todas del ejercicio anterior.
    Modelo.M390: {Periodo.ANUAL: Regla(1, 1, 1, 30, desplazamiento=1)},
    Modelo.M190: {Periodo.ANUAL: Regla(1, 1, 1, 31, desplazamiento=1)},
    Modelo.M180: {Periodo.ANUAL: Regla(1, 1, 1, 31, desplazamiento=1)},
    Modelo.M184: {Periodo.ANUAL: Regla(1, 1, 1, 31, desplazamiento=1)},
    Modelo.M193: {Periodo.ANUAL: Regla(1, 1, 1, 31, desplazamiento=1)},
    Modelo.M347: {Periodo.ANUAL: Regla(2, 1, 2, 28, desplazamiento=1)},
    Modelo.M720: {Periodo.ANUAL: Regla(3, 1, 3, 31, desplazamiento=1)},
    Modelo.M721: {Periodo.ANUAL: Regla(3, 1, 3, 31, desplazamiento=1)},
    Modelo.M232: {Periodo.ANUAL: Regla(11, 1, 11, 30, desplazamiento=1)},
    # Impuesto sobre Sociedades con ejercicio coincidente con el año natural.
    Modelo.M200: {Periodo.ANUAL: Regla(7, 1, 7, 25, desplazamiento=1)},
    Modelo.M202: {
        Periodo.P1: Regla(4, 1, 4, 20),
        Periodo.P2: Regla(10, 1, 10, 20),
        Periodo.P3: Regla(12, 1, 12, 20),
    },
}

#: Campaña de Renta: cambia cada año por orden ministerial, así que no se
#: extrapola. Un año que no esté aquí levanta ``AnioNoVerificado`` en lugar de
#: devolver una fecha inventada. Clave = ejercicio declarado.
CAMPANAS_RENTA: dict[int, tuple[date, date, date]] = {
    # ejercicio: (inicio, fin, fin con domiciliación)
    2025: (date(2026, 4, 8), date(2026, 6, 30), date(2026, 6, 25)),
}

#: Modelos con posibilidad de domiciliación bancaria: son autoliquidaciones que
#: pueden salir a ingresar. Las declaraciones informativas —347, 390, 190, 180,
#: 720…— no domicilian nada, así que para ellas no se calcula esa fecha.
CON_DOMICILIACION: frozenset[Modelo] = frozenset(
    {
        Modelo.M100,
        Modelo.M111,
        Modelo.M115,
        Modelo.M123,
        Modelo.M130,
        Modelo.M131,
        Modelo.M200,
        Modelo.M202,
        Modelo.M303,
    }
)
