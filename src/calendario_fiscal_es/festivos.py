"""Días hábiles y festivos nacionales de España.

El artículo 30.5 de la Ley 39/2015, de 1 de octubre, del Procedimiento
Administrativo Común, dispone que «cuando el último día del plazo sea inhábil,
se entenderá prorrogado al primer día hábil siguiente». Los sábados y los
domingos son inhábiles por el apartado 2 del mismo artículo. Este módulo
implementa esa regla.

ALCANCE: solo festivos NACIONALES. **No incluye festivos autonómicos ni
locales**, que se fijan cada año por cada comunidad y ayuntamiento. Si tu caso
depende de uno, pásalo en ``festivos_extra``: la biblioteca no puede saberlo y
prefiere que lo digas tú antes que devolverte una fecha equivocada con aire de
certeza.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

__all__ = [
    "FESTIVOS_NACIONALES_FIJOS",
    "domingo_de_pascua",
    "es_habil",
    "festivos_nacionales",
    "siguiente_habil",
    "viernes_santo",
]

#: Festivos nacionales de fecha fija (mes, día). El Viernes Santo es móvil y se
#: calcula aparte.
#:
#: De estos, solo cuatro los reserva la ley por su nombre: el artículo 37.2 del
#: Estatuto de los Trabajadores fija como fiestas de ámbito nacional el Año
#: Nuevo, el 1 de mayo, el 12 de octubre y la Natividad del Señor. Los otros
#: cinco se repiten como nacionales en el calendario laboral que se publica cada
#: año en el BOE, y una comunidad autónoma puede sustituir alguno por una fiesta
#: propia. Para un plazo administrativo eso no cambia el resultado: si una
#: comunidad sustituye uno, su reemplazo entra por ``festivos_extra``.
FESTIVOS_NACIONALES_FIJOS: tuple[tuple[int, int, str], ...] = (
    (1, 1, "Año Nuevo"),
    (1, 6, "Epifanía del Señor"),
    (5, 1, "Fiesta del Trabajo"),
    (8, 15, "Asunción de la Virgen"),
    (10, 12, "Fiesta Nacional de España"),
    (11, 1, "Todos los Santos"),
    (12, 6, "Día de la Constitución"),
    (12, 8, "Inmaculada Concepción"),
    (12, 25, "Natividad del Señor"),
)


def domingo_de_pascua(anio: int) -> date:
    """Domingo de Resurrección del año dado, en el calendario gregoriano.

    Algoritmo de Meeus/Jones/Butcher. Válido para todo el rango gregoriano.
    """
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    mes, dia = divmod(h + ll - 7 * m + 114, 31)
    return date(anio, mes, dia + 1)


def viernes_santo(anio: int) -> date:
    """Viernes Santo: dos días antes del Domingo de Pascua."""
    return domingo_de_pascua(anio) - timedelta(days=2)


def festivos_nacionales(anio: int) -> dict[date, str]:
    """Festivos nacionales del año, con su nombre.

    Se devuelven todos los del artículo 37.2 caigan en el día de la semana que
    caigan. La sustitución de los que caen en domingo la decide cada año el Real
    Decreto de calendario laboral y cada comunidad autónoma, así que no se
    presupone aquí: para un plazo administrativo lo que importa es que el día
    sea inhábil, y un domingo ya lo es.
    """
    dias = {
        date(anio, mes, dia): nombre
        for mes, dia, nombre in FESTIVOS_NACIONALES_FIJOS
    }
    dias[viernes_santo(anio)] = "Viernes Santo"
    return dias


def es_habil(dia: date, festivos_extra: Iterable[date] = ()) -> bool:
    """Indica si el día es hábil a efectos de plazos administrativos.

    Son inhábiles los sábados, los domingos y los festivos nacionales, más los
    que se añadan en ``festivos_extra`` (autonómicos o locales).
    """
    if dia.weekday() >= 5:  # 5 = sábado, 6 = domingo
        return False
    if dia in festivos_nacionales(dia.year):
        return False
    return dia not in set(festivos_extra)


def siguiente_habil(dia: date, festivos_extra: Iterable[date] = ()) -> date:
    """Devuelve el propio día si es hábil; si no, el primer hábil posterior.

    Es la regla del artículo 30.5 de la Ley 39/2015.
    """
    extra = set(festivos_extra)
    actual = dia
    # El tope de 15 vueltas es holgado: no existe en España una racha de más de
    # unos pocos inhábiles seguidos, pero evita un bucle infinito si alguien
    # pasa un festivos_extra absurdo.
    for _ in range(15):
        if es_habil(actual, extra):
            return actual
        actual += timedelta(days=1)
    raise ValueError(
        f"no se encontró un día hábil en los 15 días siguientes a {dia.isoformat()}: "
        "revisa el conjunto festivos_extra"
    )
