"""Fase 3, paso 2: una arista condicional. El camino depende de lo que haya en el estado.

Ejecutar:  uv run python pasos/f3_paso2_condicional.py
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from tramitador.herramientas import buscar_poliza


class Estado(TypedDict):
    numero_poliza: str
    poliza: dict
    resultado: str


# Los dos nodos del paso 1, sin cambios.
def consultar_poliza(estado: Estado) -> dict:
    return {"poliza": buscar_poliza.invoke({"numero_poliza": estado["numero_poliza"]})}


def comprobar_recargo(estado: Estado) -> dict:
    if estado["poliza"]["recargo_consorcio_pagado"]:
        return {"resultado": "Recargo pagado: se puede seguir tramitando"}
    return {"resultado": "NO CUBIERTO: recargo del Consorcio impagado"}


# NUEVO: el nodo del otro camino.
def pedir_numero(estado: Estado) -> dict:
    return {"resultado": f"Pedir al asegurado que revise el número {estado['numero_poliza']}"}


# NUEVO: la función que elige el camino. No cambia el estado: devuelve el NOMBRE del nodo.
def existe_la_poliza(estado: Estado) -> Literal["comprobar_recargo", "pedir_numero"]:
    if "error" in estado["poliza"]:
        return "pedir_numero"
    return "comprobar_recargo"


constructor = StateGraph(Estado)
constructor.add_node("consultar_poliza", consultar_poliza)
constructor.add_node("comprobar_recargo", comprobar_recargo)
constructor.add_node("pedir_numero", pedir_numero)

constructor.add_edge(START, "consultar_poliza")
constructor.add_conditional_edges("consultar_poliza", existe_la_poliza)  # NUEVO
constructor.add_edge("comprobar_recargo", END)
constructor.add_edge("pedir_numero", END)
grafo = constructor.compile()

for numero in ["H-0153", "C-3302", "X-999"]:
    camino = []
    for cambio in grafo.stream({"numero_poliza": numero}, stream_mode="updates"):
        for nodo, novedades in cambio.items():
            camino.append(nodo)
    print(f"{numero}: {' → '.join(camino)}")
    print(f"   {novedades['resultado']}\n")
