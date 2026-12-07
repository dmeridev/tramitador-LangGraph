"""La búsqueda real en la normativa. No usa ningún LLM, pero descarga el modelo de embeddings."""

import pytest

from tramitador.normativa import buscar_normativa
from tramitador.valorar import GENERAL, PREGUNTAS

pytestmark = pytest.mark.modelo
REGLAMENTO = "Reglamento del seguro de riesgos extraordinarios, art. "


@pytest.mark.parametrize("causa", sorted(PREGUNTAS))
def test_cada_causa_encuentra_las_definiciones(causa):
    """Sin el artículo 2, el LLM tendría que valorar el evento de memoria."""
    assert REGLAMENTO + "2" in [f["cita"] for f in buscar_normativa(PREGUNTAS[causa])]


def test_la_pregunta_general_encuentra_la_lista_de_riesgos():
    """El resto de causas necesita saber qué enumera la norma y qué queda fuera."""
    textos = " ".join(f["texto"] for f in buscar_normativa(GENERAL))
    assert "tempestad ciclónica atípica" in textos
    assert "caídas de cuerpos siderales" in textos
