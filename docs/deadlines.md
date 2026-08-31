# Deadlines and how they are computed

Every deadline in this library comes from a `Regla`: a rule that says, for a
given model and period, which month and day the filing window opens and closes,
and how many years after the declared `ejercicio` that happens.

Nothing is guessed at runtime. If a model and period combination has no rule,
you get `PeriodoNoAplicable`, not an approximation.

## The pipeline

```
Regla.fechas(ejercicio)  ->  (inicio, fin_nominal)
                                    |
              siguiente_habil()  <--+   moves weekends and holidays forward
                                    |
                                   fin
                                    |
      fin_nominal - 5 days  <-------+   only for models that accept direct debit
                                    |
                            fin_domiciliacion
```

Two properties follow from that shape, and they are the reason `Plazo` exposes
both dates:

- **`fin_nominal` is the legal date**, before the business-day shift.
- **`fin` is the date you actually have to meet.**

Direct debit is computed from `fin_nominal`, not from `fin`. Filing five days
before a date that itself moved would move the payment window too, which is not
how it works.

## The Q4 trap

The single most repeated error in a firm's spreadsheet:

| Models | Q4 closes on |
|---|---|
| 111, 115, 123 | **20 January** |
| 303, 130, 131, 349 | **30 January** |

The first three are withholdings; the rest are self-assessments. They share Q1
to Q3 (all close on the 20th) and diverge only in Q4. A hardcoded "the 20th"
is right nine times out of twelve.

```python
plazo("111", 2026, "4T").fin_nominal   # date(2027, 1, 20)
plazo("303", 2026, "4T").fin_nominal   # date(2027, 1, 30)
```

## Direct debit shortens the deadline

Paying by direct debit means the bank has to be told in time, so the filing
window closes **five calendar days** earlier. `DIAS_DOMICILIACION` holds that
number.

It only applies to self-assessments — a return that can result in a payment.
Informational returns (347, 390, 190, 180, 720…) do not debit anything, so
their `fin_domiciliacion` is `None`:

```python
plazo("303", 2026, "1T").fin_domiciliacion   # date(2026, 4, 15)
plazo("347", 2026).fin_domiciliacion         # None
```

`None` rather than a date is the point. A fake date here would be filed by
someone and read as a fact.

## Coverage

| Cadence | Models |
| :--- | :--- |
| Quarterly, closes on the 20th | 111, 115, 123 |
| Quarterly, Q4 until the 30th | 303, 130, 131, 349 |
| January annual summaries | 390, 190, 180, 184, 193 |
| Annual, other months | 347 (February), 720 and 721 (March), 232 (November) |
| Corporate Income Tax | 200 (July), 202 (April, October, December) |
| Campaign | 100 — Personal Income Tax, verified years only |

The authoritative list is in the code, and the CLI prints it:

```bash
calendario-fiscal-es modelos
```

## Personal Income Tax is different on purpose

Modelo 100 does not follow a rule. Its dates are set every year by a
ministerial order, so they live in `CAMPANAS_RENTA` as verified data, keyed by
declared year. Ask for a year that is not there and you get `AnioNoVerificado`.

That is a design decision, not a gap: a wrong date here costs somebody a
surcharge, and a plausible invention is worse than a refusal.

## Sources

- [Calendario del contribuyente](https://sede.agenciatributaria.gob.es/Sede/ayuda/calendario-contribuyente.html) — Spanish Tax Agency
- Ley 39/2015, article 30.5 — shifting to the next business day
