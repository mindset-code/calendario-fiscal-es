# calendario-fiscal-es

**Cuándo vence cada modelo de la AEAT, calculado en Python y sin dependencias.**

[![tests](https://github.com/mindset-code/calendario-fiscal-es/actions/workflows/tests.yml/badge.svg)](https://github.com/mindset-code/calendario-fiscal-es/actions/workflows/tests.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)
[![Dependencias](https://img.shields.io/badge/dependencias-0-brightgreen)](pyproject.toml)

> 🇪🇸 Español · 🇬🇧 [English version](README.md)

![calendario-fiscal-es](docs/portada.png)

Si tu aplicación factura, contabiliza o avisa a clientes en España, en algún
momento alguien escribe a mano que el 303 vence «el 20». Y entonces llega un 20
que cae en sábado, o el cuarto trimestre, que no vence el 20 sino el 30, o el
cliente que domicilia y necesita presentar cinco días antes. Esta biblioteca
calcula esas fechas.

```python
from datetime import date
from calendario_fiscal_es import proximos

for p in proximos(date(2026, 8, 30), dias=45):
    print(p.fin, f"Modelo {p.modelo}", p.periodo, f"({p.dias_restantes(date(2026, 8, 30))} días)")
```

## Instalación

```bash
pip install git+https://github.com/mindset-code/calendario-fiscal-es
```

Python 3.9 o superior. Cero dependencias: solo `datetime`, `enum` y
`dataclasses` de la biblioteca estándar. Entra en un proyecto ya montado sin
discutir con las versiones de nadie.

Para comprobar la instalación sin escribir código:

```bash
calendario-fiscal-es autocomprobar
```

Calcula un plazo cuya respuesta está escrita a mano en el código y sale con 0
si coincide y con 1 si no. Sirve como prueba de humo tras un despliegue.

## Un plazo concreto

```python
from calendario_fiscal_es import Modelo, Periodo, plazo

p = plazo(Modelo.M303, ejercicio=2026, periodo=Periodo.T1)

p.inicio             # date(2026, 4, 1)
p.fin                # vencimiento real, ya trasladado a día hábil
p.fin_nominal        # date(2026, 4, 20) — la fecha antes de trasladar
p.fin_domiciliacion  # date(2026, 4, 15) — cinco días naturales antes
p.trasladado         # True si el 20 cayó en sábado, domingo o festivo
p.dias_restantes(date(2026, 4, 2))
p.vigente(date(2026, 4, 10))
```

El **ejercicio** es el periodo declarado, no el año en que se presenta. El
cuarto trimestre de 2026 se presenta en enero de 2027, pero su ejercicio
es 2026:

```python
plazo(Modelo.M303, 2026, Periodo.T4).fin_nominal   # date(2027, 1, 30)
```

## Desde la línea de órdenes

```console
$ calendario-fiscal-es proximos --dias 15
$ calendario-fiscal-es plazo 303 2026 --periodo 4T
$ calendario-fiscal-es --json ejercicio 2026 --modelo 303
```

Todo lo que calcula la biblioteca se puede pedir sin escribir Python, y con
`--json` se encadena con cualquier otra herramienta. Referencia completa en
[docs/cli.md](docs/cli.md).

## Las trampas que resuelve

Cada una está cubierta por un test:

- **El cuarto trimestre no cierra el mismo día para todos.** El 111 y el 115
  vencen el **20 de enero**; el 303 y el 130, el **30**. Es la confusión más
  repetida en las hojas de cálculo de un despacho.
- **Si el vencimiento cae en sábado, domingo o festivo, se traslada** al
  siguiente hábil (art. 30.5 de la Ley 39/2015). Incluye el Viernes Santo, que
  se calcula con el algoritmo de Meeus/Jones/Butcher.
- **Domiciliar acorta el plazo cinco días naturales**, y solo aplica a las
  autoliquidaciones: una informativa como el 347 o el 390 no domicilia nada, así
  que ahí `fin_domiciliacion` es `None` en lugar de una fecha falsa.
- **La campaña de Renta no se extrapola.** Sus fechas las fija cada año una
  orden ministerial. Pedir un ejercicio no verificado lanza `AnioNoVerificado`
  en vez de devolver una fecha inventada con aire de certeza.

## Modelos cubiertos

| Periodicidad | Modelos |
| :--- | :--- |
| Trimestral, cierre el día 20 | 111, 115, 123 |
| Trimestral, 4T hasta el día 30 | 303, 130, 131, 349 |
| Resúmenes anuales de enero | 390, 190, 180, 184, 193 |
| Anuales, otros meses | 347 (febrero), 720 y 721 (marzo), 232 (noviembre) |
| Impuesto sobre Sociedades | 200 (julio), 202 (abril, octubre, diciembre) |
| Campaña | 100 — Renta, solo ejercicios verificados |

## Todo un ejercicio de una vez

```python
from calendario_fiscal_es import plazos_del_ejercicio

for p in plazos_del_ejercicio(2026):
    print(p)
```

Y para avisar solo de lo tuyo:

```python
proximos(date.today(), dias=30, modelos=["303", "111"])
```

## Festivos autonómicos y locales

La biblioteca conoce los **diez festivos nacionales**: nueve de fecha fija más
el Viernes Santo. De ellos, solo cuatro los reserva la ley por su nombre —el
artículo 37.2 del Estatuto de los Trabajadores fija como fiestas de ámbito
nacional el Año Nuevo, el 1 de mayo, el 12 de octubre y la Natividad del
Señor—; los otros cinco se repiten como nacionales en el calendario laboral que
se publica cada año en el BOE.

No conoce los de tu comunidad ni los de tu municipio, porque se fijan cada año y
en cada sitio. Se inyectan:

```python
plazo(Modelo.M303, 2026, Periodo.T1, festivos_extra={date(2026, 9, 11)})
```

Preferimos pedírtelos a devolverte una fecha equivocada que parezca correcta.

## Documentación

| Página | Qué hay dentro |
|---|---|
| [Getting started](docs/getting-started.md) | instalación, primer plazo, la trampa del ejercicio |
| [Deadlines](docs/deadlines.md) | cómo una regla se convierte en fecha; la divergencia del 4T |
| [Business days](docs/business-days.md) | art. 30.5, los diez festivos, el Viernes Santo |
| [Command line](docs/cli.md) | cada suborden con su salida real |
| [Integration](docs/integration.md) | avisos por cron, un .ics, caché |
| [FAQ](docs/faq.md) | las preguntas que vuelven |

Hay un ejemplo completo y ejecutable en
[`examples/agenda_fiscal.py`](examples/agenda_fiscal.py): agenda de un ejercicio
entero, pasada de avisos, festivos locales y exportación a iCalendar. La suite
de pruebas lo ejecuta, así que no se pudre.

## Alcance

Esto calcula **fechas**. No rellena modelos, no calcula cuotas y no presenta
nada ante la Agencia Tributaria. Para la huella encadenada que VERI\*FACTU
exige a los sistemas de facturación, ver
[pyverifactu-huella](https://github.com/mindset-code/pyverifactu-huella).

**No es asesoramiento fiscal.** Los plazos son los del calendario del
contribuyente vigente al escribir esto; contrasta con la fuente oficial antes de
apoyar en ellos una obligación real, y comprueba cada año si la campaña de Renta
o algún plazo se han movido.

## Fuentes

- [Calendario del contribuyente](https://sede.agenciatributaria.gob.es/Sede/ayuda/calendario-contribuyente.html) — Sede Electrónica de la AEAT
- Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común, artículo 30.5 — traslado al siguiente día hábil
- Real Decreto Legislativo 2/2015 (Estatuto de los Trabajadores), artículo 37.2 — las cuatro fiestas de ámbito nacional que reserva la ley
- Calendario laboral publicado cada año en el BOE — los cinco festivos nacionales restantes

## Contribuir

Los fallos y las propuestas van a [issues](https://github.com/mindset-code/calendario-fiscal-es/issues).
Si envías un cambio de fechas, acompáñalo del enlace a la fuente oficial y de un
test: aquí una fecha mal puesta le cuesta un recargo a alguien. Ver
[CONTRIBUTING.md](CONTRIBUTING.md).

```bash
git clone https://github.com/mindset-code/calendario-fiscal-es
cd calendario-fiscal-es
pip install -e ".[dev]"
pytest -v
```

## Licencia

MIT — ver [LICENSE](LICENSE).

---

<sub>Mantenido por <a href="https://github.com/mindset-code">Mindset &amp; Code</a>. Si necesitas
automatizar avisos de vencimiento, conciliación o facturación en un sistema que
ya está en marcha, escribe a contacto@mindset-code.com.</sub>
