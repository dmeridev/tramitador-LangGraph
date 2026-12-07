"""La búsqueda y el LLM se sustituyen por respuestas preparadas."""

import pytest
from langchain_core.runnables import RunnableLambda

from tramitador import valorar
from tramitador.valorar import Valoracion, valorar_evento


@pytest.fixture(autouse=True)
def normativa_falsa(monkeypatch):
    encontrados = [{"texto": "A", "cita": "art. 1"}, {"texto": "B", "cita": "art. 2"}]
    monkeypatch.setattr(valorar, "buscar_normativa", lambda pregunta: encontrados)


def responde(fragmentos):
    v = Valoracion(motivo="m", fragmentos=fragmentos, clasificacion="extraordinario")
    return RunnableLambda(lambda _: v)


def test_traduce_los_numeros_a_citas_sin_repetir():
    r = valorar_evento("terremoto", "x", responde([2, 2, 9]))
    assert r == {"clasificacion": "extraordinario", "motivo": "m", "citas": ["art. 2"]}


@pytest.mark.parametrize("fragmentos", [[], [0], [9]])
def test_sin_cita_valida_es_dudoso(fragmentos):
    assert valorar_evento("terremoto", "x", responde(fragmentos))["clasificacion"] == "dudoso"


def test_el_viento_siempre_se_revisa_sin_llamar_al_llm():
    def no_llamar(_):
        raise AssertionError("el viento no debe llegar al LLM")

    r = valorar_evento("viento", "Rachas de 200 km/h", RunnableLambda(no_llamar))
    assert r["clasificacion"] == "dudoso"
    assert "AEMET" in r["motivo"]
