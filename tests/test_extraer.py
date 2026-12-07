"""Tests de la extracción sin llamar a ninguna API.

`ModeloFalso` hereda de `GenericFakeChatModel` (de langchain-core) y sustituye
`with_structured_output` por un Runnable que guarda los mensajes recibidos y devuelve una
ficha preparada. Así comprobamos el prompt y el encadenado sin gastar cuota.
"""

from datetime import date

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.runnables import RunnableLambda
from pydantic import Field, ValidationError

from tramitador.evaluar_extraccion import cargar_casos, comparar, evaluar
from tramitador.extraer import crear_extractor, extraer
from tramitador.ficha import BienDanado, FichaSiniestro, datos_faltantes, incoherencias


def ficha_de_ejemplo(**cambios) -> FichaSiniestro:
    datos = {
        "numero_poliza": "H-0153",
        "fecha_siniestro": date(2026, 11, 3),
        "lugar": "Orihuela (Alicante)",
        "causa": "inundacion",
        "descripcion_hechos": "El desbordamiento del río inundó la planta baja.",
        "bienes_danados": [
            BienDanado(tipo="contenido", descripcion="sofá y nevera"),
            BienDanado(tipo="edificio", descripcion="puertas y caldera"),
        ],
        "hay_heridos": False,
        "importe_estimado_eur": 12000,
    }
    datos.update(cambios)
    return FichaSiniestro(**datos)


class ModeloFalso(GenericFakeChatModel):
    respuesta: FichaSiniestro
    recibido: list = Field(default_factory=list)

    def with_structured_output(self, schema, **kwargs):
        def responder(prompt_value):
            self.recibido.append(prompt_value.to_messages())
            return self.respuesta

        return RunnableLambda(responder)


def modelo_falso(ficha: FichaSiniestro) -> ModeloFalso:
    return ModeloFalso(messages=iter([]), respuesta=ficha)


def test_el_prompt_lleva_instrucciones_fecha_y_declaracion():
    modelo = modelo_falso(ficha_de_ejemplo())
    extraer("Se inundó mi casa.", date(2026, 11, 5), crear_extractor(modelo))

    sistema, humano = modelo.recibido[0]
    assert sistema.type == "system" and "No deduzcas ni inventes" in sistema.content
    assert humano.type == "human"
    assert "Fecha de recepción: jueves 2026-11-05" in humano.content
    assert "<declaracion>\nSe inundó mi casa.\n</declaracion>" in humano.content


def test_extraer_devuelve_la_ficha_validada():
    ficha = extraer("x", date(2026, 11, 5), crear_extractor(modelo_falso(ficha_de_ejemplo())))
    assert isinstance(ficha, FichaSiniestro)
    assert ficha.causa == "inundacion"


def test_el_esquema_rechaza_causas_desconocidas_y_campos_extra():
    with pytest.raises(ValidationError):
        ficha_de_ejemplo(causa="mala_suerte")
    with pytest.raises(ValidationError):
        FichaSiniestro(**ficha_de_ejemplo().model_dump(), cubierto=True)


def test_datos_faltantes():
    assert datos_faltantes(ficha_de_ejemplo()) == []
    incompleta = ficha_de_ejemplo(numero_poliza=None, fecha_siniestro=None, bienes_danados=[])
    assert datos_faltantes(incompleta) == ["numero_poliza", "fecha_siniestro", "bienes_danados"]


def test_incoherencias():
    assert incoherencias(ficha_de_ejemplo(), date(2026, 11, 5)) == []
    futura = ficha_de_ejemplo(fecha_siniestro=date(2026, 12, 1))
    assert incoherencias(futura, date(2026, 11, 5)) == [
        "La fecha del siniestro es posterior a la de recepción."
    ]


def test_comparar_campo_a_campo():
    esperado = {
        "numero_poliza": "H-0153",
        "lugar": "Orihuela",
        "tipos_bien": ["edificio", "contenido"],
        "hay_heridos": False,
        "fecha_siniestro": "2026-11-03",
        "importe_estimado_eur": 12000,
    }
    assert all(comparar(ficha_de_ejemplo(), esperado).values())
    mal = comparar(
        ficha_de_ejemplo(causa="danos_por_agua", lugar=None),
        {"causa": "inundacion", "lugar": "Orihuela"},
    )
    assert mal == {"causa": False, "lugar": False}


def test_los_casos_sinteticos_son_validos():
    casos = cargar_casos()
    assert len(casos) == 8
    campos = set(FichaSiniestro.model_fields) | {"tipos_bien"}
    for caso in casos:
        assert set(caso["esperado"]) <= campos, caso["id"]
        date.fromisoformat(caso["fecha_recepcion"])


def test_evaluar_cuenta_errores_como_fallos():
    def falla(_):
        raise RuntimeError("cuota agotada")

    caso = cargar_casos()[:1]
    resultado = evaluar(RunnableLambda(falla), caso)
    assert resultado["acierto_global"] == 0
    assert "cuota agotada" in resultado["detalle"][0]["error"]
