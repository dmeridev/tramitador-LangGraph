import pytest
from langchain_core.runnables import RunnableLambda

from tramitador.redactar import redactar


def test_el_codigo_pone_la_decision_y_las_citas():
    carta = redactar("no_tramitable", ["Granizo"], ["art. 6"], RunnableLambda(lambda _: "Motivo."))
    assert "no puede tramitarse" in carta
    assert "Motivo." in carta
    assert "Normativa consultada: art. 6." in carta


def test_una_explicacion_vacia_es_un_error():
    """Pasó de verdad: el modelo agotó los tokens razonando y la carta salió sin motivo."""
    with pytest.raises(ValueError, match="explicación"):
        redactar("tramitable", ["Motivo"], [], RunnableLambda(lambda _: "  "))
