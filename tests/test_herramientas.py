import pytest

from tramitador.herramientas import buscar_poliza, comprobar_carencia


def test_buscar_poliza_normaliza_el_numero_y_oculta_la_nota():
    poliza = buscar_poliza.invoke({"numero_poliza": " h-0907 "})
    assert poliza["numero_poliza"] == "H-0907"
    assert "nota" not in poliza


def test_buscar_poliza_inexistente_devuelve_el_error_como_dato():
    assert "error" in buscar_poliza.invoke({"numero_poliza": "X-1"})


@pytest.mark.parametrize(
    ("siniestro", "en_carencia"),
    [("2026-11-20", True), ("2026-11-26", True), ("2026-11-27", False)],
)
def test_carencia_de_siete_dias(siniestro, en_carencia):
    r = comprobar_carencia.invoke({"fecha_emision": "2026-11-20", "fecha_siniestro": siniestro})
    assert r["en_carencia"] is en_carencia


def test_siniestro_anterior_a_la_emision():
    fechas = {"fecha_emision": "2026-11-20", "fecha_siniestro": "2026-11-19"}
    assert "error" in comprobar_carencia.invoke(fechas)
