"""Fase 4, paso 3: la valoración del evento, como una mesa más del grafo de la fase 3.

Ejecutar:  uv run python pasos/f4_paso3_valorar_en_el_grafo.py
"""

import json
from datetime import date
from pathlib import Path
from typing import Literal

# Reutilizamos el estado, los nodos y las decisiones del script de la fase 3, sin tocarlos.
from f3_paso3_llm_en_el_grafo import (
    Estado,
    comprobar_poliza,
    consultar_poliza,
    existe_la_poliza,
    extraer_ficha,
    faltan_datos,
    pedir_datos,
    pedir_numero,
)
from langgraph.graph import END, START, StateGraph

from tramitador.modelos import MODELO_GRANDE, crear_modelo
from tramitador.valorar import crear_valorador, valorar_evento

valorador = crear_valorador(crear_modelo(MODELO_GRANDE))


# NUEVO: el nodo que busca en la normativa y valora.
def valorar(estado: Estado) -> dict:
    ficha = estado["ficha"]
    v = valorar_evento(ficha.causa, ficha.descripcion_hechos, valorador)
    return {"resultado": f"{v['clasificacion'].upper()} | {v['motivo']} | {'; '.join(v['citas'])}"}


# NUEVO: si la póliza ya incumple una regla, no gastamos una llamada al modelo grande.
def poliza_correcta(estado: Estado) -> Literal["valorar", "__end__"]:
    return END if estado["resultado"].startswith("NO CUBIERTO") else "valorar"


constructor = StateGraph(Estado)
for nodo in [extraer_ficha, pedir_datos, consultar_poliza, pedir_numero, comprobar_poliza, valorar]:
    constructor.add_node(nodo.__name__, nodo)
constructor.add_edge(START, "extraer_ficha")
constructor.add_conditional_edges("extraer_ficha", faltan_datos)
constructor.add_conditional_edges("consultar_poliza", existe_la_poliza)
constructor.add_conditional_edges("comprobar_poliza", poliza_correcta)  # antes iba a END
for ultimo in ["pedir_datos", "pedir_numero", "valorar"]:
    constructor.add_edge(ultimo, END)
grafo = constructor.compile()

lineas = Path("data/declaraciones.jsonl").read_text().splitlines()
casos = {c["id"]: c for c in map(json.loads, lineas)}
for id_caso in ["D01", "D02", "D06", "D08"]:
    caso = casos[id_caso]
    recepcion = date.fromisoformat(caso["fecha_recepcion"])
    camino = []
    entrada = {"correo": caso["texto"], "fecha_recepcion": recepcion}
    for cambio in grafo.stream(entrada, stream_mode="updates"):
        for nodo, novedades in cambio.items():
            camino.append(nodo)
    print(f"{id_caso} ({caso['nota']})")
    print(f"   camino:    {' → '.join(camino)}")
    print(f"   resultado: {novedades['resultado']}\n")
