# Command line

Installing the package puts `calendario-fiscal-es` on your `PATH`. Everything
also works as `python -m calendario_fiscal_es`, which is what you want inside a
virtualenv-less container.

```
calendario-fiscal-es [--json] ORDEN ...
```

`--json` goes **before** the subcommand and swaps the human table for machine
output.

## `autocomprobar` — is the installation sane?

```console
$ calendario-fiscal-es autocomprobar
Autocomprobación correcta: modelo 303 1T de 2026 se abre el 2026-04-01 y vence el 2026-04-20.
$ echo $?
0
```

Exits `1` on mismatch, so it chains:

```bash
calendario-fiscal-es autocomprobar && ./deploy.sh
```

## `plazo` — one deadline

```console
$ calendario-fiscal-es plazo 303 2026 --periodo 1T
Modelo 303 · 1T · ejercicio 2026
  Se abre         2026-04-01
  Vence           2026-04-20
  Domiciliando    2026-04-15
```

When the date had to move, it says so and cites the article that makes it move:

```console
$ calendario-fiscal-es plazo 347 2026
Modelo 347 · anual · ejercicio 2026
  Se abre         2027-02-01
  Vence           2027-03-01
  (la fecha nominal era 2027-02-28, trasladada al siguiente día hábil por el art. 30.5 de la Ley 39/2015)
  Domiciliando    no aplica: este modelo no domicilia
```

`--periodo` is required only when the model accepts more than one.

## `proximos` — what is due soon

```console
$ calendario-fiscal-es proximos --desde 2026-01-01 --dias 30
Vencimientos entre 2026-01-01 y los 30 días siguientes:
  Mod.  Per.  Ejer. Vence        Domicil.    Días
  ----  ----- ----- ------------ ---------- -----
   111  4T    2025  2026-01-20    2026-01-15    19
   115  4T    2025  2026-01-20    2026-01-15    19
   123  4T    2025  2026-01-20    2026-01-15    19
   130  4T    2025  2026-01-30    2026-01-25    29
   131  4T    2025  2026-01-30    2026-01-25    29
   303  4T    2025  2026-01-30    2026-01-25    29
   349  4T    2025  2026-01-30    —             29
   390  anual 2025  2026-01-30    —             29
```

Without `--desde` it uses today, which is the form you put in cron. A `—` in
the *Domicil.* column means that model does not accept direct debit.

## `ejercicio` — the whole year

```console
$ calendario-fiscal-es ejercicio 2026 --modelo 303 --modelo 111
  Mod.  Per.  Ejer. Vence        Domicil.
  ----  ----- ----- ------------ ----------
   111  1T    2026  2026-04-20    2026-04-15
   303  1T    2026  2026-04-20    2026-04-15
   111  2T    2026  2026-07-20    2026-07-15
   303  2T    2026  2026-07-20    2026-07-15
   111  3T    2026  2026-10-20    2026-10-15
   303  3T    2026  2026-10-20    2026-10-15
   111  4T    2026  2027-01-20    2027-01-15
   303  4T    2026  2027-02-01 *  2027-01-25
  (*) vencimiento trasladado por caer en sábado, domingo o festivo
```

The `*` and its footnote only appear when something actually moved.

## `modelos` — what is covered

```console
$ calendario-fiscal-es modelos
Modelos cubiertos y periodos que admite cada uno:

   100   anual   (campaña verificada: 2025)
   111   1T, 2T, 3T, 4T
   ...
```

This is generated from the rules themselves, so it cannot drift from what the
library actually computes.

## Regional holidays

`--festivo` takes an ISO date and repeats:

```bash
calendario-fiscal-es plazo 303 2026 --periodo 2T \
  --festivo 2026-05-02 --festivo 2026-05-15
```

## JSON

```console
$ calendario-fiscal-es --json plazo 130 2026 --periodo 2T
{
  "modelo": "130",
  "periodo": "2T",
  "ejercicio": 2026,
  "inicio": "2026-07-01",
  "fin": "2026-07-20",
  "fin_nominal": "2026-07-20",
  "fin_domiciliacion": "2026-07-15",
  "trasladado": false
}
```

`plazo` emits an object; `proximos`, `ejercicio` and `modelos` emit an array.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | fine |
| `1` | `autocomprobar` found a mismatch |
| `2` | bad arguments, unknown model, non-applicable period, or an unverified Personal Income Tax campaign |

Domain errors print one readable line to stderr, not a traceback:

```console
$ calendario-fiscal-es plazo 303 2026
error: el modelo 303 admite varios periodos (1T, 2T, 3T, 4T): indica cuál
```
