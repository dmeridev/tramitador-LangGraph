"""El grafo entero con LLM y normativa falsos: se prueban los caminos, no los modelos."""

from datetime import date

import pytest
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from tramitador.ficha import BienDanado, FichaSiniestro
from tramitador.grafo import Servicios, crear_grafo, entrada

HILO = {"configurable": {"thread_id": "exp-1"}}


def ficha(**cambios) -> FichaSiniestro:
    datos = {
        "numero_poliza": "H-0153",
        "fecha_siniestro": date(2026, 11, 3),
        "lugar": "Orihuela",
        "causa": "inundacion",
        "descripcion_hechos": "Se desbordó el río.",
        "bienes_danados": [BienDanado(tipo="contenido", descripcion="sofá")],
        "hay_heridos": None,
        "importe_estimado_eur": None,
    }
    return FichaSiniestro(**{**datos, **cambios})


class Falsos:
    """Devuelve las fichas en orden (repite la última) y apunta qué se ha llamado."""

    def __init__(self, *fichas, clasificacion="extraordinario"):
        self.fichas, self.clasificacion = list(fichas), clasificacion
        self.textos, self.valoraciones, self.motivos = [], 0, None

    def _extraer(self, prompt):
        self.textos.append(prompt["texto"])
        return self.fichas.pop(0) if len(self.fichas) > 1 else self.fichas[0]

    def _valorar(self, causa, hechos, _):
        self.valoraciones += 1
        return {"clasificacion": self.clasificacion, "motivo": "Motivo X", "citas": ["art. 2"]}

    def _redactar(self, datos):
        self.motivos = datos["motivos"]
        return "Explicación."

    def grafo(self, checkpointer=None):
        servicios = Servicios(
            extractor=RunnableLambda(self._extraer),
            valorador=RunnableLambda(lambda x: x),
            redactor=RunnableLambda(self._redactar),
            valorar=self._valorar,
        )
        return crear_grafo(servicios, checkpointer or InMemorySaver())


def iniciar(grafo):
    return grafo.invoke(entrada("correo", date(2026, 11, 28)), HILO)


def pausa(resultado):
    return resultado["__interrupt__"][0].value


def test_caso_completo_hasta_la_respuesta():
    falsos = Falsos(ficha())
    g = falsos.grafo()
    r = iniciar(g)
    assert pausa(r)["tipo"] == "revision"
    assert pausa(r)["propuesta"]["decision"] == "tramitable"
    assert "respuesta" not in r  # sin aprobación no se redacta nada

    r = g.invoke(Command(resume={"decision": "tramitable"}), HILO)
    assert "admitido a trámite" in r["respuesta"]
    assert "art. 2" in r["respuesta"]


@pytest.mark.parametrize(
    ("cambios", "texto"),
    [
        ({"numero_poliza": "H-0907", "fecha_siniestro": date(2026, 11, 23)}, "carencia"),
        ({"numero_poliza": "C-3302", "fecha_siniestro": date(2026, 11, 21)}, "no está pagado"),
        ({"numero_poliza": "H-4410", "fecha_siniestro": date(2026, 11, 10)}, "en vigor"),
    ],
)
def test_si_la_poliza_incumple_no_se_valora_el_evento(cambios, texto):
    falsos = Falsos(ficha(**cambios))
    propuesta = pausa(iniciar(falsos.grafo()))["propuesta"]
    assert propuesta["decision"] == "no_tramitable"
    assert texto in propuesta["motivos"][0]
    assert falsos.valoraciones == 0


@pytest.mark.parametrize(
    ("clasificacion", "decision"),
    [
        ("extraordinario", "tramitable"),
        ("no_extraordinario", "no_tramitable"),
        ("dudoso", "dudoso"),
    ],
)
def test_la_propuesta_sigue_a_la_valoracion(clasificacion, decision):
    r = iniciar(Falsos(ficha(), clasificacion=clasificacion).grafo())
    assert pausa(r)["propuesta"]["decision"] == decision


def test_pide_los_datos_que_faltan_y_continua_con_la_respuesta():
    falsos = Falsos(ficha(numero_poliza=None), ficha())
    g = falsos.grafo()
    assert pausa(iniciar(g)) == {"tipo": "pedir_datos", "pendientes": ["el número de póliza"]}

    r = g.invoke(Command(resume="Es la H-0153"), HILO)
    assert pausa(r)["tipo"] == "revision"
    # El reducer acumula los mensajes: la segunda extracción ve el correo y la respuesta.
    assert "correo" in falsos.textos[1]
    assert "Es la H-0153" in falsos.textos[1]


def test_poliza_inexistente_se_consulta_y_tras_dos_intentos_pasa_a_una_persona():
    g = Falsos(ficha(numero_poliza="X-999")).grafo()
    r = iniciar(g)
    for _ in range(2):
        assert "X-999" in pausa(r)["pendientes"][0]
        r = g.invoke(Command(resume="es esa"), HILO)
    assert pausa(r)["tipo"] == "revision"
    assert pausa(r)["propuesta"]["decision"] == "dudoso"


def test_corregir_la_propuesta_exige_motivo_y_ese_motivo_va_en_la_carta():
    falsos = Falsos(ficha())
    g = falsos.grafo()
    iniciar(g)
    r = g.invoke(Command(resume={"decision": "no_tramitable"}), HILO)
    assert "motivo" in pausa(r)["aviso"]
    r = g.invoke(Command(resume={"decision": "quizas"}), HILO)
    assert "tramitable" in pausa(r)["aviso"]

    r = g.invoke(
        Command(resume={"decision": "no_tramitable", "comentario": "El perito lo descarta"}), HILO
    )
    assert "no puede tramitarse" in r["respuesta"]
    assert falsos.motivos == "El perito lo descarta"
    assert "art. 2" not in r["respuesta"]


def test_reintenta_si_falla_el_llm():
    falsos = Falsos(ficha())
    original, intentos = falsos._extraer, []

    def falla_una_vez(x):
        intentos.append(1)
        if len(intentos) == 1:
            raise ValueError("JSON roto")
        return original(x)

    falsos._extraer = falla_una_vez
    assert pausa(iniciar(falsos.grafo()))["tipo"] == "revision"
    assert len(intentos) == 2


def test_el_expediente_sobrevive_a_un_reinicio(tmp_path):
    ruta = str(tmp_path / "expedientes.sqlite")
    with SqliteSaver.from_conn_string(ruta) as memoria:
        iniciar(Falsos(ficha()).grafo(memoria))
    # Otra conexión y otro grafo: como si el programa se hubiera cerrado y vuelto a abrir.
    with SqliteSaver.from_conn_string(ruta) as memoria:
        g = Falsos(ficha()).grafo(memoria)
        assert g.get_state(HILO).next == ("revision_humana",)
        r = g.invoke(Command(resume={"decision": "tramitable"}), HILO)
    assert "admitido a trámite" in r["respuesta"]
