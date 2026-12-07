"""El tramitador completo como grafo de LangGraph.

    extraer_ficha (LLM) ─ faltan datos ─▶ pedir_datos ⏸ ─▶ (vuelve a extraer_ficha)
          │
          ▼
    consultar_poliza ─ no existe ─▶ pedir_datos ⏸
          │
          ▼
    comprobar_poliza ─ incumple algo ─────────────┐
          │                                       │
          ▼                                       ▼
    valorar_evento (RAG + LLM) ─────────────▶ proponer ─▶ revision_humana ⏸ ─▶ redactar (LLM)

⏸ = el grafo se para con `interrupt` y sigue cuando alguien responde con `Command(resume=...)`.

El estado solo guarda datos simples (textos, números, listas y diccionarios), para que el
checkpointer pueda escribirlos en disco y leerlos después sin depender de nuestras clases.
"""

import operator
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Annotated, Literal, TypedDict

from langchain_core.runnables import Runnable
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import RetryPolicy, interrupt

from tramitador.extraer import crear_extractor, extraer
from tramitador.ficha import FichaSiniestro, datos_faltantes, incoherencias
from tramitador.herramientas import buscar_poliza
from tramitador.modelos import MODELO_GRANDE, crear_modelo
from tramitador.redactar import crear_redactor, redactar
from tramitador.reglas import comprobar
from tramitador.valorar import crear_valorador, valorar_evento

MAX_PETICIONES = 2  # tras pedir datos dos veces sin éxito, el caso pasa a una persona

NOMBRES = {
    "numero_poliza": "el número de póliza",
    "fecha_siniestro": "la fecha del siniestro",
    "lugar": "el lugar",
    "causa": "la causa de los daños",
    "bienes_danados": "los bienes dañados",
}


class Estado(TypedDict, total=False):
    # operator.add es el "reducer": lo que devuelve un nodo se AÑADE a la lista en lugar de
    # sustituirla. En los demás campos, el valor nuevo reemplaza al anterior.
    mensajes: Annotated[list[str], operator.add]
    fecha_recepcion: str
    ficha: dict
    pendientes: list[str]
    peticiones: int
    poliza: dict
    comprobaciones: list[dict]
    valoracion: dict
    propuesta: dict
    revision: dict
    respuesta: str


@dataclass(frozen=True)
class Servicios:
    """Lo que usa un LLM o la normativa. En los tests se sustituye por versiones falsas."""

    extractor: Runnable
    valorador: Runnable
    redactor: Runnable
    valorar: Callable[[str, str, Runnable], dict] = valorar_evento


def crear_servicios() -> Servicios:
    pequeno, grande = crear_modelo(), crear_modelo(MODELO_GRANDE)
    return Servicios(
        extractor=crear_extractor(pequeno),
        valorador=crear_valorador(grande),
        # Con el razonamiento normal, a veces agotaba los tokens pensando y no escribía nada.
        redactor=crear_redactor(crear_modelo(reasoning_effort="low")),
    )


def entrada(correo: str, fecha_recepcion: date) -> Estado:
    """Estado inicial de un expediente."""
    return {"mensajes": [correo], "fecha_recepcion": fecha_recepcion.isoformat(), "peticiones": 0}


# --- Nodos que no usan LLM ---


def consultar_poliza(estado: Estado) -> dict:
    poliza = buscar_poliza.invoke({"numero_poliza": estado["ficha"]["numero_poliza"]})
    return {"poliza": poliza, "pendientes": [poliza["error"]] if "error" in poliza else []}


def pedir_datos(estado: Estado) -> dict:
    # Al reanudar, el nodo se ejecuta otra vez DESDE EL PRINCIPIO: antes de interrupt no puede
    # haber nada que no se pueda repetir (por ejemplo, enviar un correo).
    respuesta = interrupt({"tipo": "pedir_datos", "pendientes": estado["pendientes"]})
    return {"mensajes": [respuesta], "peticiones": estado["peticiones"] + 1}


def comprobar_poliza(estado: Estado) -> dict:
    ficha = FichaSiniestro.model_validate(estado["ficha"])
    return {"comprobaciones": comprobar(ficha, estado["poliza"])}


def proponer(estado: Estado) -> dict:
    """La propuesta sale de reglas fijas sobre lo que han dejado los nodos anteriores."""
    if estado["pendientes"]:
        motivos = ["No se han conseguido estos datos: " + "; ".join(estado["pendientes"])]
        return {"propuesta": {"decision": "dudoso", "motivos": motivos, "citas": []}}

    fallos = [c["detalle"] for c in estado["comprobaciones"] if not c["ok"]]
    if fallos:
        return {"propuesta": {"decision": "no_tramitable", "motivos": fallos, "citas": []}}

    valoracion = estado["valoracion"]
    decision = {
        "extraordinario": "tramitable",
        "no_extraordinario": "no_tramitable",
        "dudoso": "dudoso",
    }[valoracion["clasificacion"]]
    return {
        "propuesta": {
            "decision": decision,
            "motivos": [valoracion["motivo"]],
            "citas": valoracion["citas"],
        }
    }


def revisar(propuesta: dict, revision: dict) -> dict:
    """Valida lo que decide el tramitador. Si se aparta de la propuesta, tiene que decir por qué."""
    decision = revision.get("decision")
    comentario = (revision.get("comentario") or "").strip()
    if decision not in ("tramitable", "no_tramitable"):
        raise ValueError("La decisión tiene que ser 'tramitable' o 'no_tramitable'.")
    if decision != propuesta["decision"] and not comentario:
        raise ValueError("Para apartarse de la propuesta hay que indicar el motivo.")
    return {"decision": decision, "comentario": comentario}


def revision_humana(estado: Estado) -> dict:
    aviso = None
    while True:  # si la revisión no es válida, vuelve a pararse explicando el motivo
        revision = interrupt({"tipo": "revision", "propuesta": estado["propuesta"], "aviso": aviso})
        try:
            return {"revision": revisar(estado["propuesta"], revision)}
        except ValueError as error:
            aviso = str(error)


# --- Decisiones: qué nodo va después ---


def tras_extraer(estado: Estado) -> Literal["pedir_datos", "proponer", "consultar_poliza"]:
    return _pedir_o_seguir(estado, "consultar_poliza")


def tras_consultar(estado: Estado) -> Literal["pedir_datos", "proponer", "comprobar_poliza"]:
    return _pedir_o_seguir(estado, "comprobar_poliza")


def _pedir_o_seguir(estado: Estado, siguiente: str) -> str:
    if not estado["pendientes"]:
        return siguiente
    return "pedir_datos" if estado["peticiones"] < MAX_PETICIONES else "proponer"


def tras_comprobar(estado: Estado) -> Literal["valorar_evento", "proponer"]:
    # Si la póliza ya incumple una regla, no hace falta gastar una llamada al LLM.
    return "valorar_evento" if all(c["ok"] for c in estado["comprobaciones"]) else "proponer"


def crear_grafo(servicios: Servicios | None = None, checkpointer=None) -> CompiledStateGraph:
    """Monta el grafo. Necesita un checkpointer para poder pararse y reanudarse."""
    s = servicios or crear_servicios()

    def extraer_ficha(estado: Estado) -> dict:
        recepcion = date.fromisoformat(estado["fecha_recepcion"])
        texto = "\n\n[Respuesta posterior del asegurado]\n".join(estado["mensajes"])
        ficha = extraer(texto, recepcion, s.extractor)
        pendientes = [NOMBRES[c] for c in datos_faltantes(ficha)] + incoherencias(ficha, recepcion)
        return {"ficha": ficha.model_dump(mode="json"), "pendientes": pendientes}

    def valorar(estado: Estado) -> dict:
        ficha = estado["ficha"]
        return {"valoracion": s.valorar(ficha["causa"], ficha["descripcion_hechos"], s.valorador)}

    def redactar_respuesta(estado: Estado) -> dict:
        propuesta, revision = estado["propuesta"], estado["revision"]
        motivos, citas = propuesta["motivos"], propuesta["citas"]
        if revision["decision"] != propuesta["decision"]:
            # El tramitador ha corregido al sistema: manda su motivo, no el de la propuesta.
            motivos, citas = [revision["comentario"]], []
        elif revision["comentario"]:
            motivos = [*motivos, revision["comentario"]]
        return {"respuesta": redactar(revision["decision"], motivos, citas, s.redactor)}

    # Reintenta el nodo si el LLM falla o devuelve algo que no cumple el esquema.
    reintentos = RetryPolicy(max_attempts=3, retry_on=Exception)

    g = StateGraph(Estado)
    g.add_node("extraer_ficha", extraer_ficha, retry_policy=reintentos)
    g.add_node("pedir_datos", pedir_datos)
    g.add_node("consultar_poliza", consultar_poliza)
    g.add_node("comprobar_poliza", comprobar_poliza)
    g.add_node("valorar_evento", valorar, retry_policy=reintentos)
    g.add_node("proponer", proponer)
    g.add_node("revision_humana", revision_humana)
    g.add_node("redactar", redactar_respuesta, retry_policy=reintentos)

    g.add_edge(START, "extraer_ficha")
    g.add_conditional_edges("extraer_ficha", tras_extraer)
    g.add_edge("pedir_datos", "extraer_ficha")  # el bucle
    g.add_conditional_edges("consultar_poliza", tras_consultar)
    g.add_conditional_edges("comprobar_poliza", tras_comprobar)
    g.add_edge("valorar_evento", "proponer")
    g.add_edge("proponer", "revision_humana")
    g.add_edge("revision_humana", "redactar")
    g.add_edge("redactar", END)
    return g.compile(checkpointer=checkpointer)
