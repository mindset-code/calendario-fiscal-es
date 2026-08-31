# Business days, holidays and Good Friday

> **The rule.** Article 30.5 of Ley 39/2015 says that when the last day of a
> deadline falls on a non-business day, it is extended to the next business
> day. Saturdays and Sundays are non-business days under paragraph 2 of the
> same article. That is the whole of what this module implements.

## The API

```python
from datetime import date
from calendario_fiscal_es import es_habil, siguiente_habil, festivos_nacionales

es_habil(date(2026, 4, 20))                    # True  — Monday
es_habil(date(2026, 1, 1))                     # False — New Year's Day
siguiente_habil(date(2026, 1, 1))              # the first working day after
festivos_nacionales(2026)                      # {date: name, ...}
```

Every function that computes a deadline takes `festivos_extra`, an iterable of
extra dates to treat as holidays:

```python
plazo("303", 2026, "1T", festivos_extra={date(2026, 4, 20)})
```

## Which holidays the library knows

**Ten national holidays**: nine on fixed dates, plus Good Friday, which moves.

| Date | Holiday |
|---|---|
| 1 January | Año Nuevo |
| 6 January | Epifanía del Señor |
| *moves* | **Viernes Santo** (Good Friday) |
| 1 May | Fiesta del Trabajo |
| 15 August | Asunción de la Virgen |
| 12 October | Fiesta Nacional de España |
| 1 November | Todos los Santos |
| 6 December | Día de la Constitución |
| 8 December | Inmaculada Concepción |
| 25 December | Natividad del Señor |

Of these, only four are reserved by name in law: article 37.2 of the Workers'
Statute fixes New Year's Day, 1 May, 12 October and Christmas Day as national
holidays. The other five recur as national in the labour calendar published in
the BOE each year, and a region may swap one for a holiday of its own. For an
administrative deadline that does not change the result — the replacement comes
in through `festivos_extra`.

## Which holidays it does *not* know

**Regional and municipal ones.** They are set every year, by every region and
every town hall. There is no way to know yours, so the library asks you rather
than returning a wrong date that looks right:

```python
FESTIVOS_MADRID_2026 = {
    date(2026, 5, 2),   # Comunidad de Madrid
    date(2026, 5, 15),  # San Isidro, city of Madrid
}
plazo("303", 2026, "2T", festivos_extra=FESTIVOS_MADRID_2026)
```

Pass them once, from your own configuration, and every function respects them.

## Good Friday is computed, not tabulated

Good Friday is two days before Easter Sunday, and Easter Sunday is computed
with the **Meeus/Jones/Butcher** algorithm, valid across the whole Gregorian
range:

```python
from calendario_fiscal_es import domingo_de_pascua, viernes_santo

domingo_de_pascua(2026)   # date(2026, 4, 5)
viernes_santo(2026)       # date(2026, 4, 3)
```

A lookup table would have to be extended every few years, and the year someone
forgot would be the year a deadline was computed wrong. The algorithm has no
expiry date.

## Why two "end" dates exist

`Plazo` exposes `fin_nominal` and `fin` precisely so the shift is visible:

```python
p = plazo("347", 2026)
p.fin_nominal   # date(2027, 2, 28) — a Sunday
p.fin           # date(2027, 3, 1)  — moved
p.trasladado    # True
```

If you are writing to a user, `fin` is the date they must meet. If you are
explaining *why*, `fin_nominal` and `trasladado` are the explanation.
