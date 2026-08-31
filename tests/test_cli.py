"""Pruebas de la interfaz de línea de órdenes.

La CLI es la cara que ve quien no escribe Python, así que se prueba lo mismo
que se prueba de una API: que acierta, que falla bien y que el código de
salida sirve para encadenar. Hay además dos pruebas por subproceso, porque
que una función devuelva 0 no demuestra que ``python -m`` arranque.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from calendario_fiscal_es.__main__ import CASO_CONOCIDO, main

RAIZ = Path(__file__).resolve().parent.parent


class TestAutocomprobar:
    def test_sale_con_cero_y_lo_dice(self, capsys):
        assert main(["autocomprobar"]) == 0
        assert "correcta" in capsys.readouterr().out.lower()

    def test_el_caso_conocido_no_es_una_tautologia(self):
        """El caso está escrito a mano, no leído de la biblioteca.

        Si alguien cambiara la regla del 303 y de paso el caso conocido, la
        autocomprobación seguiría pasando sin detectar nada. Este test fija
        las fechas por su valor, que es lo que las hace comprobables.
        """
        assert CASO_CONOCIDO["inicio"] == "2026-04-01"
        assert CASO_CONOCIDO["fin_nominal"] == "2026-04-20"
        assert CASO_CONOCIDO["fin_domiciliacion"] == "2026-04-15"


class TestPlazo:
    def test_un_trimestre_normal(self, capsys):
        assert main(["plazo", "303", "2026", "--periodo", "1T"]) == 0
        salida = capsys.readouterr().out
        assert "2026-04-01" in salida
        assert "2026-04-20" in salida
        assert "2026-04-15" in salida  # domiciliación

    def test_el_cuarto_trimestre_del_303_vence_el_30_del_ano_siguiente(self, capsys):
        assert main(["plazo", "303", "2026", "--periodo", "4T"]) == 0
        assert "2027-01-30" in capsys.readouterr().out

    def test_una_informativa_dice_que_no_domicilia(self, capsys):
        assert main(["plazo", "347", "2026"]) == 0
        assert "no domicilia" in capsys.readouterr().out

    def test_avisa_cuando_ha_trasladado_la_fecha(self, capsys):
        # El 347 del ejercicio 2026 vence nominalmente el 28-02-2027, que es
        # domingo, así que se traslada al 1 de marzo.
        assert main(["plazo", "347", "2026"]) == 0
        salida = capsys.readouterr().out
        assert "2027-03-01" in salida
        assert "30.5" in salida  # cita el artículo que obliga al traslado

    def test_json_trae_las_dos_fechas_de_fin(self, capsys):
        assert main(["--json", "plazo", "130", "2026", "--periodo", "2T"]) == 0
        d = json.loads(capsys.readouterr().out)
        assert d["fin"] == "2026-07-20"
        assert d["fin_nominal"] == "2026-07-20"
        assert d["trasladado"] is False

    def test_los_festivos_locales_desplazan_el_vencimiento(self, capsys):
        # Sin festivo extra, el 1T de 2026 vence el lunes 20 de abril.
        assert main(["--json", "plazo", "303", "2026", "--periodo", "1T"]) == 0
        sin_festivo = json.loads(capsys.readouterr().out)
        assert sin_festivo["fin"] == "2026-04-20"

        assert (
            main(
                [
                    "--json", "plazo", "303", "2026",
                    "--periodo", "1T", "--festivo", "2026-04-20",
                ]
            )
            == 0
        )
        con_festivo = json.loads(capsys.readouterr().out)
        assert con_festivo["fin"] == "2026-04-21"
        assert con_festivo["trasladado"] is True


class TestErrores:
    @pytest.mark.parametrize(
        "argumentos, fragmento",
        [
            (["plazo", "999", "2026"], "not a valid"),
            (["plazo", "303", "2026"], "varios periodos"),
            (["plazo", "100", "2019"], "no está verificada"),
        ],
    )
    def test_salen_con_2_y_explican(self, argumentos, fragmento, capsys):
        assert main(argumentos) == 2
        assert fragmento in capsys.readouterr().err

    def test_una_fecha_mal_escrita_no_llega_al_calculo(self):
        # argparse sale con 2 por su cuenta; lo que importa es que no se
        # cuele una cadena vacía hasta la biblioteca.
        with pytest.raises(SystemExit) as e:
            main(["proximos", "--desde", "20 de abril"])
        assert e.value.code == 2


class TestListados:
    def test_proximos_respeta_la_ventana(self, capsys):
        assert main(["--json", "proximos", "--desde", "2026-01-01", "--dias", "30"]) == 0
        plazos = json.loads(capsys.readouterr().out)
        assert plazos, "enero siempre tiene vencimientos"
        for p in plazos:
            assert "2026-01-01" <= p["fin"] <= "2026-01-31"

    def test_proximos_filtra_por_modelo(self, capsys):
        assert (
            main(
                [
                    "--json", "proximos", "--desde", "2026-01-01",
                    "--dias", "60", "--modelo", "303",
                ]
            )
            == 0
        )
        plazos = json.loads(capsys.readouterr().out)
        assert plazos
        assert {p["modelo"] for p in plazos} == {"303"}

    def test_ejercicio_sale_ordenado_por_vencimiento(self, capsys):
        assert main(["--json", "ejercicio", "2026"]) == 0
        plazos = json.loads(capsys.readouterr().out)
        fines = [p["fin"] for p in plazos]
        assert fines == sorted(fines)

    def test_modelos_lista_todos_y_marca_la_renta(self, capsys):
        assert main(["modelos"]) == 0
        salida = capsys.readouterr().out
        assert "303" in salida and "720" in salida
        assert "campaña verificada" in salida

    def test_la_tabla_sin_fecha_de_referencia_no_deja_columna_vacia(self, capsys):
        assert main(["ejercicio", "2026", "--modelo", "111"]) == 0
        lineas = capsys.readouterr().out.splitlines()
        assert "Días" not in lineas[0]
        # La fila de guiones no puede ser más ancha que la cabecera.
        assert len(lineas[1]) <= len(lineas[0])


class TestArranqueReal:
    """Que las funciones devuelvan 0 no prueba que el paquete arranque."""

    def test_python_m_funciona(self):
        r = subprocess.run(
            [sys.executable, "-m", "calendario_fiscal_es", "autocomprobar"],
            capture_output=True,
            text=True,
            cwd=RAIZ,
            env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
        )
        assert r.returncode == 0, r.stderr
        assert "correcta" in r.stdout.lower()

    def test_el_ejemplo_del_repositorio_se_ejecuta(self):
        ejemplo = RAIZ / "examples" / "agenda_fiscal.py"
        assert ejemplo.exists(), "el ejemplo del README tiene que existir"
        r = subprocess.run(
            [sys.executable, str(ejemplo)],
            capture_output=True,
            text=True,
            cwd=RAIZ,
            env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
        )
        assert r.returncode == 0, r.stderr


def test_la_fecha_por_defecto_de_proximos_es_hoy(capsys, monkeypatch):
    """Sin --desde se usa el día actual, no una fecha fija olvidada."""
    assert main(["--json", "proximos", "--dias", "0"]) == 0
    plazos = json.loads(capsys.readouterr().out)
    hoy = date.today().isoformat()
    for p in plazos:
        assert p["fin"] == hoy
