"""Fase 3, paso 1: un grafo mínimo de LangGraph. Dos nodos y ningún LLM.

Ejecutar:  uv run python pasos/f3_paso1_grafo.py
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from tramitador.herramientas import buscar_poliza


# 1. EL ESTADO: el expediente que va pasando de mesa en mesa.
class Estado(TypedDict):
    numero_poliza: str
    poliza: dict
    resultado: str


# 2. LOS NODOS: funciones que leen el estado y devuelven SOLO lo que cambian.
def consultar_poliza(estado: Estado) -> dict:
    return {"poliza": buscar_poliza.invoke({"numero_poliza": estado["numero_poliza"]})}


def comprobar_recargo(estado: Estado) -> dict:
    if estado["poliza"]["recargo_consorcio_pagado"]:
        return {"resultado": "Recargo pagado: se puede seguir tramitando"}
    return {"resultado": "NO CUBIERTO: recargo del Consorcio impagado"}


# 3. LAS ARISTAS: en qué orden se recorren los nodos.
constructor = StateGraph(Estado)
constructor.add_node("consultar_poliza", consultar_poliza)
constructor.add_node("comprobar_recargo", comprobar_recargo)
constructor.add_edge(START, "consultar_poliza")
constructor.add_edge("consultar_poliza", "comprobar_recargo")
constructor.add_edge("comprobar_recargo", END)
grafo = constructor.compile()

# Una ejecución, viendo qué añade cada nodo al estado.
print("=== PASO A PASO (C-3302) ===")
for cambio in grafo.stream({"numero_poliza": "C-3302"}, stream_mode="updates"):
    for nodo, novedades in cambio.items():
        print(f"[{nodo}] añade → {novedades}")

# El caso en el que el agente dudaba, tres veces. Y una póliza normal.
print("\n=== RESULTADOS ===")
for numero in ["C-3302", "C-3302", "C-3302", "H-0153"]:
    final = grafo.invoke({"numero_poliza": numero})
    print(numero, "→", final["resultado"])
