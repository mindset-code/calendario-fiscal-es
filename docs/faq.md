# FAQ

### Is this tax advice?

No. It is arithmetic over dates. The deadlines are those of the Spanish Tax
Agency's *calendario del contribuyente* as of writing; check the official
source before resting a real obligation on them, and re-check every year in
case a deadline or the Personal Income Tax campaign has moved.

### Why does `plazo("100", 2019)` raise instead of returning a date?

Because nobody knows what that date was without looking it up. The Personal
Income Tax campaign is set every year by a ministerial order — it is not a rule
you can extrapolate. `AnioNoVerificado` carries the list of years that *are*
verified.

A plausible invented date is the worst possible output here: it looks like an
answer, it gets stored, and somebody files late.

### Why is `fin_domiciliacion` `None` for some models?

Because those models do not accept direct debit. Informational returns — 347,
390, 190, 180, 720 — do not result in a payment, so there is nothing to debit.
`None` is the honest answer; a date would be fiction.

### `ejercicio` — the year I file, or the year I'm declaring?

The year you are **declaring**. Q4 of 2026 is filed in January 2027 and its
`ejercicio` is 2026. This is the mistake that costs people the most time,
because the wrong answer is still a valid date.

### Why doesn't it know my region's holidays?

Because they are set every year, by each region and each town hall, and there
is no single machine-readable source. Rather than return a date that is wrong
in Valencia and right in Madrid, the library asks for them:

```python
plazo("303", 2026, "2T", festivos_extra={date(2026, 5, 2)})
```

### Does it handle the Saturday rule?

Yes. Saturdays and Sundays are non-business days under article 30.5.2 of
Ley 39/2015, and a deadline landing on one moves to the next business day.
`Plazo.trasladado` tells you when that happened, and `fin_nominal` keeps the
original date so you can explain it.

### Good Friday changes every year. Where does it come from?

It is computed, not tabulated — Meeus/Jones/Butcher, valid across the whole
Gregorian range. A table would need extending, and the year somebody forgot
would be a year of wrong deadlines.

### Can I use it for a country other than Spain?

No. The rules, the holidays and the models are Spanish. The business-day
machinery (`es_habil`, `siguiente_habil`) would port, but the rest would not.

### Why no dependencies?

Because it is meant to drop into systems that already exist — an ERP, a billing
app, an n8n node — without a version negotiation. `datetime`, `enum` and
`dataclasses` are enough.

### How do I know my installation is right?

```bash
calendario-fiscal-es autocomprobar
```

It computes a deadline whose answer is written into the code by hand and exits
non-zero if it does not match.

### I found a wrong date. What do I send?

An issue with **the link to the official source** and, ideally, a failing test.
See [CONTRIBUTING.md](../CONTRIBUTING.md). A wrong date here costs somebody a
surcharge, so changes to dates are held to a higher bar than changes to code.
