"""Interfaz de línea de órdenes de ``calendario-fiscal-es``.

Existe para que la biblioteca sirva sin escribir Python: un despacho puede
lanzar ``calendario-fiscal-es proximos --dias 15`` desde cron y recibir lo que
vence esta quincena, y un sistema ajeno puede leer la misma respuesta en JSON.

Se ejecuta como ``calendario-fiscal-es`` (el guion que instala pip) o como
``python -m calendario_fiscal_es``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from typing import Any

from . import (
    CAMPANAS_RENTA,
    REGLAS,
    Modelo,
    Periodo,
    Plazo,
    plazos_del_ejercicio,
    proximos,
)
from . import plazo as calcular_plazo

# Un modelo del que conocemos la respuesta exacta, para `autocomprobar`. El 1T
# de 2026 del 303 abre el 1 de abril y vence el 20; el 20 de abril de 2026 es
# lunes, así que no hay traslado y la fecha nominal y la real coinciden.
CASO_CONOCIDO = {
    "modelo": "303",
    "ejercicio": 2026,
    "periodo": "1T",
    "inicio": "2026-04-01",
    "fin_nominal": "2026-04-20",
    "fin_domiciliacion": "2026-04-15",
}


def _fecha(texto: str) -> date:
    """Convierte ``2026-04-20`` en un ``date``, con un error legible si no lo es."""
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"«{texto}» no es una fecha: se espera AAAA-MM-DD, por ejemplo 2026-04-20"
        ) from None


def _como_dict(p: Plazo) -> dict[str, Any]:
    """Representación estable del plazo, la que se serializa a JSON."""
    return {
        "modelo": str(p.modelo),
        "periodo": str(p.periodo),
        "ejercicio": p.ejercicio,
        "inicio": p.inicio.isoformat(),
        "fin": p.fin.isoformat(),
        "fin_nominal": p.fin_nominal.isoformat(),
        "fin_domiciliacion": (
            p.fin_domiciliacion.isoformat() if p.fin_domiciliacion else None
        ),
        "trasladado": p.trasladado,
    }


def _tabla(plazos: Sequence[Plazo], hoy: date | None = None) -> str:
    """Tabla alineada. Es lo que se lee en un terminal, así que cabe en 80 columnas."""
    if not plazos:
        return "No hay ningún plazo que mostrar."
    # La columna de días restantes solo tiene sentido si hay una fecha de
    # referencia; sin ella no se imprime, en vez de dejar una cabecera vacía
    # con su fila de guiones debajo.
    filas = []
    for p in plazos:
        marca = " *" if p.trasladado else "  "
        domic = p.fin_domiciliacion.isoformat() if p.fin_domiciliacion else "—"
        restantes = f" {p.dias_restantes(hoy):>5}" if hoy else ""
        filas.append(
            f"  {p.modelo!s:>4}  {p.periodo!s:<5} {p.ejercicio}  "
            f"{p.fin.isoformat()}{marca}  {domic:<10}{restantes}"
        )
    cabecera = (
        f"  {'Mod.':>4}  {'Per.':<5} {'Ejer.':<5} {'Vence':<12} "
        f"{'Domicil.':<10}{' ' + format('Días', '>5') if hoy else ''}\n"
        f"  {'-' * 4}  {'-' * 5} {'-' * 5} {'-' * 12} {'-' * 10}"
        f"{' ' + '-' * 5 if hoy else ''}"
    )
    pie = "\n  (*) vencimiento trasladado por caer en sábado, domingo o festivo"
    hay_traslado = any(p.trasladado for p in plazos)
    return cabecera + "\n" + "\n".join(filas) + (pie if hay_traslado else "")


def _emitir(plazos: Sequence[Plazo], como_json: bool, hoy: date | None = None) -> None:
    if como_json:
        print(json.dumps([_como_dict(p) for p in plazos], indent=2, ensure_ascii=False))
    else:
        print(_tabla(plazos, hoy))


# --------------------------------------------------------------------------- #
# Subordenes                                                                    #
# --------------------------------------------------------------------------- #
def _cmd_plazo(args: argparse.Namespace) -> int:
    p = calcular_plazo(
        args.modelo,
        args.ejercicio,
        args.periodo,
        festivos_extra=args.festivo,
    )
    if args.json:
        print(json.dumps(_como_dict(p), indent=2, ensure_ascii=False))
        return 0
    print(f"Modelo {p.modelo} · {p.periodo} · ejercicio {p.ejercicio}")
    print(f"  Se abre         {p.inicio.isoformat()}")
    print(f"  Vence           {p.fin.isoformat()}")
    if p.trasladado:
        print(
            f"  (la fecha nominal era {p.fin_nominal.isoformat()}, trasladada al "
            f"siguiente día hábil por el art. 30.5 de la Ley 39/2015)"
        )
    if p.fin_domiciliacion:
        print(f"  Domiciliando    {p.fin_domiciliacion.isoformat()}")
    else:
        print("  Domiciliando    no aplica: este modelo no domicilia")
    return 0


def _cmd_ejercicio(args: argparse.Namespace) -> int:
    plazos = plazos_del_ejercicio(
        args.anio, modelos=args.modelo or None, festivos_extra=args.festivo
    )
    _emitir(plazos, args.json)
    return 0


def _cmd_proximos(args: argparse.Namespace) -> int:
    desde = args.desde or date.today()
    plazos = proximos(
        desde, args.dias, modelos=args.modelo or None, festivos_extra=args.festivo
    )
    if not args.json:
        print(
            f"Vencimientos entre {desde.isoformat()} y los {args.dias} días siguientes:"
        )
    _emitir(plazos, args.json, hoy=desde)
    return 0


def _cmd_modelos(args: argparse.Namespace) -> int:
    filas: list[dict[str, Any]] = []
    for modelo in Modelo:
        if modelo is Modelo.M100:
            ejercicios = sorted(CAMPANAS_RENTA)
            periodos = ["anual"]
            nota = (
                "campaña verificada: " + ", ".join(str(a) for a in ejercicios)
                if ejercicios
                else "sin campaña verificada"
            )
        else:
            periodos = [str(p) for p in REGLAS.get(modelo, {})]
            nota = ""
        filas.append({"modelo": str(modelo), "periodos": periodos, "nota": nota})

    if args.json:
        print(json.dumps(filas, indent=2, ensure_ascii=False))
        return 0
    print("Modelos cubiertos y periodos que admite cada uno:\n")
    for f in filas:
        extra = "   (" + f["nota"] + ")" if f["nota"] else ""
        print(f"  {f['modelo']:>4}   {', '.join(f['periodos']) or '—'}{extra}")
    return 0


def _cmd_autocomprobar(args: argparse.Namespace) -> int:
    """Comprueba la instalación contra un caso de respuesta conocida.

    Sirve como prueba de humo después de desplegar: sale con 0 si la
    biblioteca calcula lo esperado y con 1 si no, para poder encadenarlo.
    """
    esperado = CASO_CONOCIDO
    p = calcular_plazo(esperado["modelo"], esperado["ejercicio"], esperado["periodo"])
    fallos = [
        f"{campo}: se esperaba {esperado[campo]} y se obtuvo {obtenido}"
        for campo, obtenido in (
            ("inicio", p.inicio.isoformat()),
            ("fin_nominal", p.fin_nominal.isoformat()),
            (
                "fin_domiciliacion",
                p.fin_domiciliacion.isoformat() if p.fin_domiciliacion else None,
            ),
        )
        if esperado[campo] != obtenido
    ]
    if fallos:
        print("AUTOCOMPROBACIÓN FALLIDA", file=sys.stderr)
        for f in fallos:
            print(f"  {f}", file=sys.stderr)
        return 1
    print(
        f"Autocomprobación correcta: modelo {esperado['modelo']} "
        f"{esperado['periodo']} de {esperado['ejercicio']} se abre el "
        f"{esperado['inicio']} y vence el {esperado['fin_nominal']}."
    )
    return 0


# --------------------------------------------------------------------------- #
# Analizador                                                                    #
# --------------------------------------------------------------------------- #
def _anadir_comunes(sub: argparse.ArgumentParser) -> None:
    sub.add_argument(
        "--festivo",
        type=_fecha,
        action="append",
        default=[],
        metavar="AAAA-MM-DD",
        help=(
            "festivo autonómico o local que debe contar para el traslado. "
            "Se puede repetir. La biblioteca solo conoce los nacionales."
        ),
    )


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="calendario-fiscal-es",
        description=(
            "Plazos de presentación de los modelos de la AEAT: cuándo se abren, "
            "cuándo vencen y hasta cuándo se puede domiciliar."
        ),
        epilog=(
            "No es asesoramiento fiscal. Contrasta con el calendario del "
            "contribuyente de la AEAT antes de apoyar en esto una obligación real."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emite JSON en lugar de tabla, para encadenar con otra herramienta",
    )
    subs = parser.add_subparsers(dest="orden", required=True, metavar="ORDEN")

    p = subs.add_parser("plazo", help="el plazo de un modelo concreto")
    p.add_argument("modelo", help="número del modelo, por ejemplo 303")
    p.add_argument(
        "ejercicio",
        type=int,
        help="año DECLARADO, no el de presentación: el 4T de 2026 es ejercicio 2026",
    )
    p.add_argument(
        "--periodo",
        choices=[str(x) for x in Periodo],
        help="obligatorio si el modelo admite varios periodos",
    )
    _anadir_comunes(p)
    p.set_defaults(func=_cmd_plazo)

    p = subs.add_parser("ejercicio", help="todos los plazos de un ejercicio")
    p.add_argument("anio", type=int, help="ejercicio declarado")
    p.add_argument(
        "--modelo",
        action="append",
        default=[],
        help="limita a estos modelos; se puede repetir",
    )
    _anadir_comunes(p)
    p.set_defaults(func=_cmd_ejercicio)

    p = subs.add_parser("proximos", help="lo que vence en los próximos días")
    p.add_argument(
        "--desde",
        type=_fecha,
        metavar="AAAA-MM-DD",
        help="fecha de referencia; por defecto, hoy",
    )
    p.add_argument(
        "--dias", type=int, default=30, help="ventana en días (30 por defecto)"
    )
    p.add_argument(
        "--modelo",
        action="append",
        default=[],
        help="limita a estos modelos; se puede repetir",
    )
    _anadir_comunes(p)
    p.set_defaults(func=_cmd_proximos)

    p = subs.add_parser("modelos", help="qué modelos cubre la biblioteca")
    p.set_defaults(func=_cmd_modelos)

    p = subs.add_parser(
        "autocomprobar",
        help="prueba de humo: sale con 0 si la instalación calcula lo esperado",
    )
    p.set_defaults(func=_cmd_autocomprobar)

    return parser


def main(argv: Iterable[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return args.func(args)
    except ValueError as e:
        # Los errores de dominio de la biblioteca (ModeloDesconocido,
        # PeriodoNoAplicable, AnioNoVerificado) heredan de ValueError y ya
        # traen un mensaje escrito para leerse. No se enmascaran con un
        # rastro de pila que no le dice nada a quien usa la orden.
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
