"""La demo de Streamlit de principio a fin, con LLM falsos."""

from pathlib import Path

import pytest
import streamlit as st
from langchain_core.runnables import RunnableLambda
from streamlit.testing.v1 import AppTest
from test_grafo import Falsos, ficha

import tramitador.grafo as modulo

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


@pytest.fixture
def abrir(monkeypatch):
    def _abrir(falsos: Falsos, redactor=None) -> AppTest:
        st.cache_resource.clear()
        servicios = modulo.Servicios(
            extractor=RunnableLambda(falsos._extraer),
            valorador=RunnableLambda(lambda x: x),
            redactor=RunnableLambda(redactor or falsos._redactar),
            valorar=falsos._valorar,
        )
        monkeypatch.setattr(modulo, "crear_servicios", lambda: servicios)
        return AppTest.from_file(APP, default_timeout=30).run()

    yield _abrir
    st.cache_resource.clear()


def pulsar(app: AppTest, texto: str) -> AppTest:
    return next(b for b in app.button if b.label == texto).click().run()


def subtitulos(app: AppTest) -> list[str]:
    return [s.value for s in app.subheader]


def test_del_correo_al_borrador(abrir):
    app = pulsar(abrir(Falsos(ficha())), "Tramitar")
    assert not app.exception
    assert "⏸ Revisión del tramitador" in subtitulos(app)

    app.radio[0].set_value("tramitable")
    app = pulsar(app, "Confirmar")
    assert "admitido a trámite" in app.text[0].value


def test_pide_los_datos_que_faltan_y_sigue(abrir):
    app = pulsar(abrir(Falsos(ficha(numero_poliza=None), ficha())), "Tramitar")
    assert "⏸ Faltan datos del asegurado" in subtitulos(app)

    app.text_area[0].set_value("La póliza es la H-0153")
    app = pulsar(app, "Enviar respuesta")
    assert "⏸ Revisión del tramitador" in subtitulos(app)


def test_corregir_sin_motivo_avisa(abrir):
    app = pulsar(abrir(Falsos(ficha())), "Tramitar")
    app.radio[0].set_value("no_tramitable")
    app = pulsar(app, "Confirmar")
    assert any("indicar el motivo" in w.value for w in app.warning)
    assert not app.text


def test_si_falla_el_modelo_se_puede_reintentar(abrir):
    """El expediente no se pierde: al reintentar sigue desde el nodo que falló."""
    cuota = {"agotada": True}

    def redactar(_):
        if cuota["agotada"]:
            raise RuntimeError("429")
        return "Explicación."

    app = pulsar(abrir(Falsos(ficha()), redactar), "Tramitar")
    app.radio[0].set_value("tramitable")
    app = pulsar(app, "Confirmar")
    assert app.error

    cuota["agotada"] = False
    app = pulsar(app, "Reintentar")
    assert not app.error
    assert "admitido a trámite" in app.text[0].value
