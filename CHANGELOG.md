# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Deadlines are data, not code. A change to a date is noted here with its
official source, because someone downstream may need to know exactly when their
computed dates changed and why.

## [Unreleased]

### Added

- **Command-line interface** (`calendario-fiscal-es`, also `python -m
  calendario_fiscal_es`). Subcommands `plazo`, `ejercicio`, `proximos`,
  `modelos` and `autocomprobar`, with `--json` for machine output and
  `--festivo` for regional holidays. Everything the library computes is now
  reachable without writing Python.
- **`autocomprobar`**: a smoke test that computes a deadline whose answer is
  written into the code by hand, and exits non-zero on mismatch. Meant to gate
  a deployment or a cron job that sends reminders.
- **`examples/agenda_fiscal.py`**: a runnable end-to-end example — a full
  year's agenda, a reminder pass with regional holidays, and an iCalendar
  export written without dependencies. The test suite executes it, so it cannot
  drift from the API.
- **Documentation** in `docs/`: getting started, how deadlines are computed,
  business days and holidays, the CLI reference with real output, integration
  patterns, and an FAQ.
- **`py.typed`**: the package ships its type information, so `mypy` and
  `pyright` see the annotations instead of falling back to `Any`.
- **English README** as the primary one; the Spanish text moves to
  `README.es.md`, complete rather than summarised.
- `CONTRIBUTING.md`, with a deliberately higher bar for changes to dates than
  for changes to code.

### Changed

- The deadline table no longer prints an empty "Días" column when there is no
  reference date to count from.

## [0.1.0]

### Added

- Deadline computation for 19 Spanish tax forms, with the filing window's start
  and end.
- Shifting to the next business day per article 30.5 of Ley 39/2015, with the
  ten national holidays and Good Friday computed via Meeus/Jones/Butcher.
- Direct-debit deadline (five calendar days earlier), `None` for models that
  cannot be debited.
- `AnioNoVerificado` for Personal Income Tax campaigns with no verified dates,
  instead of extrapolating.
- `plazos_del_ejercicio` and `proximos` for whole-year and rolling-window
  queries.
