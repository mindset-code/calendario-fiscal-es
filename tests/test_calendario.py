"""Pruebas del calendario fiscal.

Los anclajes son fechas comprobables fuera de esta biblioteca: el Domingo de
Pascua de 2024 y 2025, y la estructura del calendario del contribuyente de la
AEAT. Si el algoritmo reproduce las dos Pascuas conocidas, el resto de años que
calcula son fiables.
"""

from datetime import date, timedelta

import pytest

from calendario_fiscal_es import (
    AnioNoVerificado,
    Modelo,
    ModeloDesconocido,
    Periodo,
    PeriodoNoAplicable,
    es_habil,
    domingo_de_pascua,
    festivos_nacionales,
    plazo,
    plazos_del_ejercicio,
    proximos,
    siguiente_habil,
    viernes_santo,
)


class TestFestivos:
    @pytest.mark.parametrize(
        "anio, esperado",
        [
            (2024, date(2024, 3, 31)),
            (2025, date(2025, 4, 20)),
        ],
    )
    def test_domingo_de_pascua_conocido(self, anio, esperado):
        assert domingo_de_pascua(anio) == esperado

    def test_viernes_santo_es_dos_dias_antes(self):
        for anio in range(2020, 2036):
            assert viernes_santo(anio) == domingo_de_pascua(anio) - timedelta(days=2)

    def test_los_diez_festivos_nacionales(self):
        f = festivos_nacionales(2026)
        assert len(f) == 10
        assert f[date(2026, 1, 1)] == "Año Nuevo"
        assert f[date(2026, 12, 25)] == "Natividad del Señor"
        assert viernes_santo(2026) in f

    def test_el_fin_de_semana_no_es_habil(self):
        # 2026-08-29 es sábado y 2026-08-30 domingo.
        assert date(2026, 8, 29).weekday() == 5
        assert not es_habil(date(2026, 8, 29))
        assert not es_habil(date(2026, 8, 30))

    def test_un_festivo_nacional_no_es_habil(self):
        assert not es_habil(date(2026, 12, 25))

    def test_siguiente_habil_devuelve_el_mismo_dia_si_ya_lo_es(self):
        dia = siguiente_habil(date(2026, 9, 1))
        assert dia == date(2026, 9, 1)
        assert es_habil(dia)

    def test_siguiente_habil_salta_el_fin_de_semana(self):
        assert siguiente_habil(date(2026, 8, 29)) == date(2026, 8, 31)

    def test_un_festivo_autonomico_se_puede_inyectar(self):
        # La biblioteca no conoce los festivos de cada comunidad: se pasan.
        propio = date(2026, 9, 11)
        assert es_habil(propio)
        assert not es_habil(propio, festivos_extra={propio})

    def test_festivos_extra_absurdo_no_cuelga(self):
        todos = {date(2026, 9, 1) + timedelta(days=n) for n in range(40)}
        with pytest.raises(ValueError, match="15 días siguientes"):
            siguiente_habil(date(2026, 9, 1), todos)


class TestPlazosTrimestrales:
    def test_iva_primer_trimestre(self):
        p = plazo(Modelo.M303, 2026, Periodo.T1)
        assert p.inicio == date(2026, 4, 1)
        assert p.fin_nominal == date(2026, 4, 20)

    def test_el_cuarto_trimestre_se_presenta_al_ano_siguiente(self):
        p = plazo(Modelo.M303, 2026, Periodo.T4)
        assert p.ejercicio == 2026
        assert p.inicio == date(2027, 1, 1)
        assert p.fin_nominal == date(2027, 1, 30)

    def test_la_asimetria_del_cuarto_trimestre(self):
        """El 111 vence el 20 de enero y el 303 el 30. No es una errata."""
        retenciones = plazo(Modelo.M111, 2026, Periodo.T4)
        iva = plazo(Modelo.M303, 2026, Periodo.T4)
        assert retenciones.fin_nominal == date(2027, 1, 20)
        assert iva.fin_nominal == date(2027, 1, 30)

    @pytest.mark.parametrize("modelo", [Modelo.M111, Modelo.M115, Modelo.M123])
    def test_las_retenciones_cierran_el_20(self, modelo):
        assert plazo(modelo, 2026, Periodo.T4).fin_nominal.day == 20

    def test_se_acepta_el_modelo_como_cadena(self):
        assert plazo("303", 2026, "1T") == plazo(Modelo.M303, 2026, Periodo.T1)


class TestTrasladoADiaHabil:
    def test_todo_vencimiento_cae_en_dia_habil(self):
        """Propiedad general: ningún plazo puede vencer en sábado o festivo."""
        for ejercicio in range(2024, 2031):
            for p in plazos_del_ejercicio(ejercicio):
                assert es_habil(p.fin), f"{p} vence en día inhábil"

    def test_cuando_hay_traslado_los_dias_saltados_son_inhabiles(self):
        trasladados = [
            p
            for ejercicio in range(2024, 2031)
            for p in plazos_del_ejercicio(ejercicio)
            if p.trasladado
        ]
        assert trasladados, "en siete ejercicios tiene que haber algún traslado"
        for p in trasladados:
            assert p.fin > p.fin_nominal
            dia = p.fin_nominal
            while dia < p.fin:
                assert not es_habil(dia), f"{dia} era hábil y aun asi se traslado"
                dia += timedelta(days=1)

    def test_sin_traslado_el_fin_coincide_con_el_nominal(self):
        p = plazo(Modelo.M303, 2026, Periodo.T1)
        if es_habil(p.fin_nominal):
            assert not p.trasladado
            assert p.fin == p.fin_nominal


class TestDomiciliacion:
    def test_termina_cinco_dias_naturales_antes(self):
        p = plazo(Modelo.M303, 2026, Periodo.T1)
        assert p.fin_domiciliacion == p.fin_nominal - timedelta(days=5)
        assert p.fin_domiciliacion == date(2026, 4, 15)

    def test_el_cuarto_trimestre_domicilia_el_25_de_enero(self):
        p = plazo(Modelo.M303, 2026, Periodo.T4)
        assert p.fin_domiciliacion == date(2027, 1, 25)

    @pytest.mark.parametrize(
        "modelo", [Modelo.M347, Modelo.M390, Modelo.M190, Modelo.M720]
    )
    def test_una_informativa_no_domicilia(self, modelo):
        assert plazo(modelo, 2026).fin_domiciliacion is None


class TestAnuales:
    def test_el_347_va_en_febrero_del_ano_siguiente(self):
        p = plazo(Modelo.M347, 2026)
        assert p.inicio == date(2027, 2, 1)
        assert p.fin_nominal == date(2027, 2, 28)

    def test_sociedades_vence_el_25_de_julio(self):
        p = plazo(Modelo.M200, 2026)
        assert p.fin_nominal == date(2027, 7, 25)

    def test_no_hace_falta_indicar_periodo_si_solo_hay_uno(self):
        assert plazo(Modelo.M390, 2026).periodo is Periodo.ANUAL

    def test_los_pagos_fraccionados_del_202(self):
        assert plazo(Modelo.M202, 2026, Periodo.P1).fin_nominal == date(2026, 4, 20)
        assert plazo(Modelo.M202, 2026, Periodo.P2).fin_nominal == date(2026, 10, 20)
        assert plazo(Modelo.M202, 2026, Periodo.P3).fin_nominal == date(2026, 12, 20)


class TestRentaNoSeExtrapola:
    def test_la_campana_verificada_se_devuelve(self):
        p = plazo(Modelo.M100, 2025)
        assert p.inicio == date(2026, 4, 8)
        assert p.fin == date(2026, 6, 30)
        assert p.fin_domiciliacion == date(2026, 6, 25)

    def test_un_ejercicio_sin_verificar_falla_en_vez_de_inventar(self):
        with pytest.raises(AnioNoVerificado, match="no está verificada"):
            plazo(Modelo.M100, 2030)

    def test_no_aparece_en_el_listado_si_no_esta_verificada(self):
        modelos = {p.modelo for p in plazos_del_ejercicio(2030)}
        assert Modelo.M100 not in modelos


class TestErrores:
    def test_periodo_que_no_aplica(self):
        with pytest.raises(PeriodoNoAplicable, match="no se presenta con periodo"):
            plazo(Modelo.M303, 2026, Periodo.P1)

    def test_modelo_con_varios_periodos_exige_elegir(self):
        with pytest.raises(PeriodoNoAplicable, match="indica cuál"):
            plazo(Modelo.M303, 2026)

    def test_un_modelo_inexistente(self):
        with pytest.raises(ValueError):
            plazo("999", 2026)


class TestProximos:
    def test_devuelve_lo_que_vence_en_la_ventana(self):
        desde = date(2026, 4, 1)
        vistos = proximos(desde, dias=30)
        assert vistos, "en abril siempre vence algo"
        for p in vistos:
            assert desde <= p.fin <= desde + timedelta(days=30)

    def test_vienen_ordenados_por_vencimiento(self):
        vistos = proximos(date(2026, 1, 1), dias=90)
        assert [p.fin for p in vistos] == sorted(p.fin for p in vistos)

    def test_una_ventana_de_cero_dias_solo_mira_ese_dia(self):
        for p in proximos(date(2026, 4, 20), dias=0):
            assert p.fin == date(2026, 4, 20)

    def test_se_puede_filtrar_por_modelo(self):
        vistos = proximos(date(2026, 1, 1), dias=365, modelos=[Modelo.M303])
        assert vistos
        assert all(p.modelo is Modelo.M303 for p in vistos)

    def test_dias_negativos_es_un_error(self):
        with pytest.raises(ValueError, match="no puede ser negativo"):
            proximos(date(2026, 1, 1), dias=-1)

    def test_dias_restantes_y_vigencia(self):
        p = plazo(Modelo.M303, 2026, Periodo.T1)
        assert p.vigente(date(2026, 4, 10))
        assert not p.vigente(date(2026, 3, 31))
        assert p.dias_restantes(p.fin) == 0
        assert p.dias_restantes(p.fin + timedelta(days=1)) == -1
