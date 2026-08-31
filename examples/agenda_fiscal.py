#!/usr/bin/env python3
"""Agenda fiscal de un ejercicio, de principio a fin.

Esto es lo que haría un despacho de verdad: preparar el calendario del año,
avisar de lo que vence pronto, tener en cuenta los festivos de su comunidad y
exportarlo a un fichero que se pueda abrir en el calendario del móvil.

Se ejecuta tal cual, sin argumentos y sin dependencias::

    python examples/agenda_fiscal.py

El fichero .ics que genera se abre con cualquier calendario (Google Calendar,
Outlook, el de iOS). El formato iCalendar está en el RFC 5545.
"""

from __future__ import annotations

import tempfile
from datetime import date, timedelta
from pathlib import Path

from calendario_fiscal_es import (
    Modelo,
    Periodo,
    Plazo,
    plazo,
    plazos_del_ejercicio,
    proximos,
)

# Festivos locales de ejemplo: los de la Comunidad de Madrid y el municipio no
# los conoce la biblioteca, porque se fijan cada año y en cada sitio. Si tu
# vencimiento cae en uno de estos, el traslado los tiene en cuenta.
FESTIVOS_LOCALES = {
    date(2026, 5, 2),   # Comunidad de Madrid
    date(2026, 5, 15),  # San Isidro, municipio de Madrid
}

EJERCICIO = 2026


def separador(titulo: str) -> None:
    print()
    print(titulo)
    print("-" * len(titulo))


# --------------------------------------------------------------------------- #
# 1. Un plazo concreto y por qué cae donde cae                                  #
# --------------------------------------------------------------------------- #
separador("1. El 4T del IVA del ejercicio 2026")

p = plazo(Modelo.M303, EJERCICIO, Periodo.T4, festivos_extra=FESTIVOS_LOCALES)
print(f"  Se abre                 {p.inicio}")
print(f"  Vencimiento nominal     {p.fin_nominal}")
print(f"  Vencimiento real        {p.fin}")
print(f"  ¿Se ha trasladado?      {'sí' if p.trasladado else 'no'}")
print(f"  Último día para domiciliar  {p.fin_domiciliacion}")
print()
print("  El ejercicio es 2026 aunque se presente en 2027: el ejercicio es el")
print("  periodo declarado, no el año en que se rellena el modelo.")

# --------------------------------------------------------------------------- #
# 2. Todo el ejercicio, que es lo que se cuelga en la pared                     #
# --------------------------------------------------------------------------- #
separador(f"2. Agenda completa del ejercicio {EJERCICIO}")

agenda = plazos_del_ejercicio(EJERCICIO, festivos_extra=FESTIVOS_LOCALES)
print(f"  {len(agenda)} vencimientos. Los diez primeros:")
for x in agenda[:10]:
    marca = "  (trasladado)" if x.trasladado else ""
    print(f"    {x.fin}  modelo {x.modelo:<4} {x.periodo}{marca}")

trasladados = [x for x in agenda if x.trasladado]
print(f"\n  De los {len(agenda)}, {len(trasladados)} se han movido de su fecha nominal")
print("  por caer en sábado, domingo o festivo. Esa es la diferencia entre")
print("  calcular la fecha y escribirla a mano en una hoja de cálculo.")

# --------------------------------------------------------------------------- #
# 3. El aviso: lo que un cron mandaría por correo cada lunes                     #
# --------------------------------------------------------------------------- #
separador("3. Aviso de vencimientos próximos")

# Se fija la fecha para que el ejemplo dé siempre lo mismo y se pueda probar.
# En producción esto sería date.today().
hoy = date(2027, 1, 5)
pendientes = proximos(hoy, dias=30, festivos_extra=FESTIVOS_LOCALES)

print(f"  Referencia: {hoy}. Vencen en 30 días: {len(pendientes)}")
for x in pendientes:
    dias = x.dias_restantes(hoy)
    urgencia = "URGENTE" if dias <= 7 else "       "
    linea = f"    {urgencia}  {x.fin}  modelo {x.modelo:<4} {x.periodo:<5} ({dias} días)"
    if x.fin_domiciliacion and x.fin_domiciliacion >= hoy:
        linea += f"  · domiciliando, hasta el {x.fin_domiciliacion}"
    print(linea)

# --------------------------------------------------------------------------- #
# 4. Exportar a iCalendar para el calendario del móvil                          #
# --------------------------------------------------------------------------- #
separador("4. Exportación a .ics")


def a_ics(plazos: list[Plazo]) -> str:
    """Convierte los plazos en un calendario iCalendar (RFC 5545).

    Se escribe a mano porque son veinte líneas y evita una dependencia. Las
    fechas van como DATE (evento de día completo) y el DTEND es exclusivo,
    de ahí el +1 día.
    """
    lineas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//calendario-fiscal-es//ES",
        "CALSCALE:GREGORIAN",
    ]
    for x in plazos:
        uid = f"{x.modelo}-{x.periodo}-{x.ejercicio}@calendario-fiscal-es"
        resumen = f"Modelo {x.modelo} {x.periodo} {x.ejercicio}"
        descripcion = f"Vence el {x.fin}."
        if x.fin_domiciliacion:
            descripcion += f" Domiciliando, hasta el {x.fin_domiciliacion}."
        if x.trasladado:
            descripcion += (
                f" Trasladado desde el {x.fin_nominal} por caer en dia inhabil."
            )
        lineas += [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTART;VALUE=DATE:{x.fin.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(x.fin + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{resumen}",
            f"DESCRIPTION:{descripcion}",
            "END:VEVENT",
        ]
    lineas.append("END:VCALENDAR")
    return "\r\n".join(lineas) + "\r\n"


destino = Path(tempfile.gettempdir()) / f"agenda-fiscal-{EJERCICIO}.ics"
destino.write_text(a_ics(agenda), encoding="utf-8")
print(f"  Escrito: {destino}")
print(f"  {len(agenda)} eventos, {destino.stat().st_size} bytes.")
print("  Se abre con Google Calendar, Outlook o el calendario de iOS.")

# --------------------------------------------------------------------------- #
# 5. Lo que la biblioteca se niega a inventar                                   #
# --------------------------------------------------------------------------- #
separador("5. Lo que NO calcula")

from calendario_fiscal_es import AnioNoVerificado  # noqa: E402  (a propósito, aquí)

try:
    plazo(Modelo.M100, 2019)
except AnioNoVerificado as e:
    print("  Renta del ejercicio 2019:")
    print(f"    {e}")
    print()
    print("  Las fechas de la campaña de Renta las fija cada año una orden")
    print("  ministerial. Extrapolarlas daría una fecha con aire de certeza y")
    print("  sin respaldo, así que la biblioteca prefiere levantar un error.")

print()
print("Listo.")
