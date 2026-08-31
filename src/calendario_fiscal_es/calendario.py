"""Cálculo de plazos: cuándo se abre, cuándo vence y cuánto queda."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from .festivos import siguiente_habil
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
)

__all__ = ["Plazo", "plazo", "plazos_del_ejercicio", "proximos"]


@dataclass(frozen=True)
class Plazo:
    """Un plazo de presentación concreto, ya resuelto."""

    modelo: Modelo
    periodo: Periodo
    ejercicio: int
    inicio: date
    fin: date
    fin_nominal: date
    fin_domiciliacion: date | None

    @property
    def trasladado(self) -> bool:
        """Si el vencimiento se movió por caer en sábado, domingo o festivo."""
        return self.fin != self.fin_nominal

    def vigente(self, dia: date) -> bool:
        """Indica si ese día el plazo está abierto."""
        return self.inicio <= dia <= self.fin

    def dias_restantes(self, desde: date) -> int:
        """Días naturales hasta el vencimiento. Negativo si ya pasó."""
        return (self.fin - desde).days

    def __str__(self) -> str:
        etiqueta = f"Modelo {self.modelo} · {self.periodo} {self.ejercicio}"
        return f"{etiqueta}: {self.inicio.isoformat()} a {self.fin.isoformat()}"


def _plazo_renta(ejercicio: int) -> Plazo:
    if ejercicio not in CAMPANAS_RENTA:
        verificados = ", ".join(str(a) for a in sorted(CAMPANAS_RENTA))
        raise AnioNoVerificado(
            f"la campaña de Renta del ejercicio {ejercicio} no está verificada. "
            f"Las fechas las fija cada año una orden ministerial y esta biblioteca "
            f"no las extrapola. Ejercicios disponibles: {verificados or 'ninguno'}"
        )
    inicio, fin, domiciliacion = CAMPANAS_RENTA[ejercicio]
    return Plazo(
        modelo=Modelo.M100,
        periodo=Periodo.ANUAL,
        ejercicio=ejercicio,
        inicio=inicio,
        fin=fin,
        fin_nominal=fin,
        fin_domiciliacion=domiciliacion,
    )


def plazo(
    modelo: Modelo | str,
    ejercicio: int,
    periodo: Periodo | str | None = None,
    *,
    festivos_extra: Iterable[date] = (),
) -> Plazo:
    """Devuelve el plazo de presentación de un modelo para un ejercicio.

    :param modelo: número del modelo (``Modelo.M303`` o ``"303"``).
    :param ejercicio: año al que se refiere la declaración, no el de presentación.
        El 4T de 2026 se presenta en enero de 2027, pero el ejercicio es 2026.
    :param periodo: obligatorio cuando el modelo admite varios; puede omitirse
        si solo tiene uno, como los resúmenes anuales.
    :param festivos_extra: festivos autonómicos o locales que deban contar.

    :raises ModeloDesconocido: el modelo no está en la biblioteca.
    :raises PeriodoNoAplicable: ese modelo no se presenta con ese periodo.
    :raises AnioNoVerificado: campaña sin dato verificado (Renta).
    """
    modelo = Modelo(modelo)
    if modelo is Modelo.M100:
        return _plazo_renta(ejercicio)

    if modelo not in REGLAS:
        raise ModeloDesconocido(f"el modelo {modelo} no está cubierto")
    disponibles = REGLAS[modelo]

    if periodo is None:
        if len(disponibles) != 1:
            opciones = ", ".join(str(p) for p in disponibles)
            raise PeriodoNoAplicable(
                f"el modelo {modelo} admite varios periodos ({opciones}): indica cuál"
            )
        periodo = next(iter(disponibles))
    else:
        periodo = Periodo(periodo)
        if periodo not in disponibles:
            opciones = ", ".join(str(p) for p in disponibles)
            raise PeriodoNoAplicable(
                f"el modelo {modelo} no se presenta con periodo {periodo}; "
                f"admite: {opciones}"
            )

    regla = disponibles[periodo]
    inicio, fin_nominal = regla.fechas(ejercicio)
    fin = siguiente_habil(fin_nominal, festivos_extra)

    domiciliacion: date | None = None
    if modelo in CON_DOMICILIACION:
        domiciliacion = fin_nominal - timedelta(days=DIAS_DOMICILIACION)

    return Plazo(
        modelo=modelo,
        periodo=periodo,
        ejercicio=ejercicio,
        inicio=inicio,
        fin=fin,
        fin_nominal=fin_nominal,
        fin_domiciliacion=domiciliacion,
    )


def plazos_del_ejercicio(
    ejercicio: int,
    *,
    modelos: Sequence[Modelo | str] | None = None,
    festivos_extra: Iterable[date] = (),
) -> list[Plazo]:
    """Todos los plazos de un ejercicio, ordenados por vencimiento.

    La Renta solo aparece si su campaña está verificada; no se inventa.
    """
    elegidos = [Modelo(m) for m in modelos] if modelos is not None else list(Modelo)
    salida: list[Plazo] = []
    for modelo in elegidos:
        if modelo is Modelo.M100:
            if ejercicio in CAMPANAS_RENTA:
                salida.append(_plazo_renta(ejercicio))
            continue
        for periodo in REGLAS.get(modelo, {}):
            salida.append(
                plazo(modelo, ejercicio, periodo, festivos_extra=festivos_extra)
            )
    return sorted(salida, key=lambda p: (p.fin, str(p.modelo), str(p.periodo)))


def proximos(
    desde: date,
    dias: int = 30,
    *,
    modelos: Sequence[Modelo | str] | None = None,
    festivos_extra: Iterable[date] = (),
) -> list[Plazo]:
    """Plazos que vencen entre ``desde`` y ``desde + dias``, ambos incluidos.

    Se recorren los tres ejercicios que pueden tener plazos vivos en esa
    ventana: el corriente y los dos anteriores, porque el Impuesto sobre
    Sociedades y el 232 se presentan bien entrado el año siguiente.
    """
    if dias < 0:
        raise ValueError("dias no puede ser negativo")
    hasta = desde + timedelta(days=dias)
    salida: list[Plazo] = []
    for ejercicio in (desde.year - 2, desde.year - 1, desde.year):
        for p in plazos_del_ejercicio(
            ejercicio, modelos=modelos, festivos_extra=festivos_extra
        ):
            if desde <= p.fin <= hasta:
                salida.append(p)
    return sorted(salida, key=lambda p: (p.fin, str(p.modelo), str(p.periodo)))
