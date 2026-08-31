# Putting it in a real system

Three shapes cover almost every use: a nightly reminder, a calendar feed, and a
field in your own application.

## 1. A nightly reminder from cron

The whole point of `--json` and the exit codes is that no glue script is
needed:

```bash
#!/usr/bin/env bash
# /etc/cron.daily/avisos-fiscales
set -euo pipefail

calendario-fiscal-es autocomprobar >/dev/null || {
  echo "calendario-fiscal-es no calcula lo esperado; no se envían avisos" >&2
  exit 1
}

pendientes=$(calendario-fiscal-es --json proximos --dias 7 \
  --festivo 2026-05-02 --festivo 2026-05-15)

if [ "$pendientes" != "[]" ]; then
  echo "$pendientes" | mail -s "Vencimientos de esta semana" despacho@ejemplo.es
fi
```

Note the shape: **the smoke test gates the send.** A reminder that goes out
with wrong dates is worse than one that does not go out.

## 2. A calendar your clients can subscribe to

`examples/agenda_fiscal.py` in this repository writes a valid iCalendar file
with no dependencies — about twenty lines. Serve it over HTTP and any calendar
app will follow it:

```python
from calendario_fiscal_es import plazos_del_ejercicio

eventos = plazos_del_ejercicio(2026, festivos_extra=MIS_FESTIVOS)
```

Use `fin` for the event date and put `fin_domiciliacion` in the description —
that is the date the client actually needs when they pay by direct debit.

## 3. A due date inside your application

The `Plazo` object is a frozen dataclass, so it is safe to cache and to pass
around:

```python
from datetime import date
from calendario_fiscal_es import Modelo, Periodo, plazo, AnioNoVerificado

def fecha_limite(modelo: str, ejercicio: int, periodo: str | None) -> date | None:
    """Due date, or None if the library will not vouch for one."""
    try:
        return plazo(modelo, ejercicio, periodo, festivos_extra=MIS_FESTIVOS).fin
    except AnioNoVerificado:
        # Personal Income Tax for a year not yet published. Show "pending"
        # rather than a made-up date.
        return None
```

Catch `AnioNoVerificado` specifically. Catching bare `ValueError` would also
swallow `ModeloDesconocido`, which is a bug in your code, not a missing date.

## Caching

Everything is a pure function of its arguments; there is no I/O and no clock
except where you pass one. `plazos_del_ejercicio` for a whole year is a handful
of microseconds, so caching is usually not worth the invalidation problem. If
you do cache, key on `(modelo, ejercicio, periodo, frozenset(festivos_extra))`.

## Upgrading

Deadlines change. Pin the version, and when you upgrade, run your own tests —
the ones that assert the dates *your* business depends on. This library pins
its own in `tests/`, but only you know which ones matter to you.

```bash
calendario-fiscal-es autocomprobar   # after every upgrade
```

## What this does not do

It computes **dates**. It does not fill in forms, compute tax due, or file
anything with the Spanish Tax Agency. For the chained hash that VERI\*FACTU
requires of billing systems, see
[pyverifactu-huella](https://github.com/mindset-code/pyverifactu-huella).

**This is not tax advice.** Check against the official calendar before resting
a real obligation on it.
