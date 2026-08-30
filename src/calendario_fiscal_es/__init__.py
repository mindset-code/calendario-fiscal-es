"""calendario-fiscal-es — plazos de presentación de los modelos de la AEAT.

Calcula cuándo se abre y cuándo vence cada modelo tributario español, con el
traslado a día hábil del artículo 30.5 de la Ley 39/2015 y la fecha límite de
domiciliación bancaria. Sin dependencias.
"""

from .calendario import Plazo, plazo, plazos_del_ejercicio, proximos
from .festivos import (
    FESTIVOS_NACIONALES_FIJOS,
    domingo_de_pascua,
    es_habil,
    festivos_nacionales,
    siguiente_habil,
    viernes_santo,
)
from .modelos import (
    CAMPANAS_RENTA,
    CON_DOMICILIACION,
    DIAS_DOMICILIACION,
    REGLAS,
    AnioNoVerificado,
    Modelo,
    ModeloDesconocido,
    Periodo,
    PeriodoNoAplicable,
    Regla,
)

__version__ = "0.1.0"

__all__ = [
    "AnioNoVerificado",
    "CAMPANAS_RENTA",
    "CON_DOMICILIACION",
    "DIAS_DOMICILIACION",
    "FESTIVOS_NACIONALES_FIJOS",
    "Modelo",
    "ModeloDesconocido",
    "Periodo",
    "PeriodoNoAplicable",
    "Plazo",
    "REGLAS",
    "Regla",
    "domingo_de_pascua",
    "es_habil",
    "festivos_nacionales",
    "plazo",
    "plazos_del_ejercicio",
    "proximos",
    "siguiente_habil",
    "viernes_santo",
    "__version__",
]
