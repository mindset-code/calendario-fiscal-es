# Contributing

Thanks for looking. This is a small library with one job, and the bar for
changes reflects that: **a wrong date here costs somebody a surcharge.**

## Setup

```bash
git clone https://github.com/mindset-code/calendario-fiscal-es
cd calendario-fiscal-es
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Two kinds of change, two different bars

### Changing code

The usual: a test that fails before your change and passes after, `ruff check`
clean, and public behaviour unchanged unless the change *is* the behaviour.

### Changing a date

Higher bar, and it is not negotiable:

1. **A link to the official source.** The AEAT taxpayer calendar, a BOE entry,
   or the ministerial order. Not a blog, not a summary, not "it's well known".
2. **A test that pins the new date by value**, not by recomputing it from the
   rule. A test that derives the expected value from the code under test proves
   nothing.
3. **Say what changed and from when.** A deadline that moved in 2027 does not
   retroactively move for 2025.

If the source is behind a login or only exists as a PDF, quote the relevant
paragraph in the pull request.

### Adding a model

Add its `Regla` to `REGLAS`, add it to `CON_DOMICILIACION` **only if it is a
self-assessment that can result in a payment**, and add tests for every period
it accepts. The CLI's `modelos` subcommand reads from the rules, so it updates
itself.

## What will be turned down

- **Extrapolating the Personal Income Tax campaign.** Those dates come from a
  ministerial order each year. If you have the order, add the year to
  `CAMPANAS_RENTA` with the link. If you do not, `AnioNoVerificado` is the
  correct output.
- **A built-in table of regional or municipal holidays.** They change yearly in
  fifty-plus places, and a stale table is worse than `festivos_extra`, which is
  at least honest about who knows the answer.
- **Runtime dependencies.** Zero is a feature; it is why this drops into
  systems that already exist.

## Style

Spanish for identifiers, docstrings and comments, because the domain is
Spanish and so are the words the law uses (`plazo`, `ejercicio`,
`domiciliación`). English for user-facing documentation. Comments explain
*why*, not *what*.

Line length 90, enforced by ruff.

## Reporting a wrong date

Open an [issue](https://github.com/mindset-code/calendario-fiscal-es/issues)
with:

- the exact call (`plazo("303", 2026, "4T")`)
- what it returned and what you expected
- **the official source** for what you expected

That last one is what turns a report into a fix.
