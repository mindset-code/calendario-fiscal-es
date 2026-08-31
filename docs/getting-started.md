# Getting started

Five minutes from `pip install` to a deadline you can trust.

## Install

```bash
pip install git+https://github.com/mindset-code/calendario-fiscal-es
```

Python 3.9 or newer. **Zero dependencies** — only `datetime`, `enum` and
`dataclasses` from the standard library. It drops into an existing project
without arguing with anyone's version pins.

Check the installation without writing any code:

```bash
calendario-fiscal-es autocomprobar
```

That command computes a deadline whose answer is known in advance and exits
with `0` if it matches, `1` if it does not. It is meant to be chained in a
deployment script.

## One deadline

```python
from calendario_fiscal_es import Modelo, Periodo, plazo

p = plazo(Modelo.M303, ejercicio=2026, periodo=Periodo.T1)

p.inicio             # date(2026, 4, 1)   — the filing window opens
p.fin                # the real due date, already moved to a business day
p.fin_nominal        # date(2026, 4, 20)  — before any shifting
p.fin_domiciliacion  # date(2026, 4, 15)  — last day if paying by direct debit
p.trasladado         # True if the 20th fell on a weekend or a holiday
```

Strings work too, which is what you want when the model number arrives from a
database or a form:

```python
plazo("303", 2026, "1T")
```

## The one thing to get right: what "ejercicio" means

`ejercicio` is **the period being declared, not the year you file it in.**

Q4 of 2026 is filed in January 2027, but its `ejercicio` is 2026:

```python
plazo(Modelo.M303, 2026, Periodo.T4).fin_nominal   # date(2027, 1, 30)
```

Getting this backwards is the most common mistake, and it is silent: you get a
valid date that is a year off.

## A whole year at once

```python
from calendario_fiscal_es import plazos_del_ejercicio

for p in plazos_del_ejercicio(2026):
    print(p)
```

Sorted by due date. Personal Income Tax (modelo 100) only appears if its
campaign has been verified — see [FAQ](faq.md).

## What is due soon

```python
from datetime import date
from calendario_fiscal_es import proximos

proximos(date.today(), dias=30)
proximos(date.today(), dias=30, modelos=["303", "111"])
```

`proximos` scans the current year and the two before it, because Corporate
Income Tax (200) and modelo 232 are filed well into the following year.

## When a date is not a date

Three errors, all subclasses of `ValueError`, all carrying a message written to
be read by a person:

| Exception | When |
|---|---|
| `ModeloDesconocido` | the model is not covered by the library |
| `PeriodoNoAplicable` | that model is not filed with that period, or it accepts several and you gave none |
| `AnioNoVerificado` | the Personal Income Tax campaign for that year has not been verified |

The last one is deliberate. Those dates are set every year by a ministerial
order, so the library refuses to extrapolate them rather than hand you a
confident-looking invention.

## Next

- [Deadlines and how they are computed](deadlines.md)
- [Business days, holidays and Good Friday](business-days.md)
- [Command line](cli.md)
- [Putting it in a real system](integration.md)
- [FAQ](faq.md)
