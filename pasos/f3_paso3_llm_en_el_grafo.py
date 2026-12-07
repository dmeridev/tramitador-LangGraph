"""Fase 3, paso 3: el LLM entra en el grafo, en un solo nodo. El resto lo decide el código.

Ejecutar:  uv run python pasos/f3_paso3_llm_en_el_grafo.py
"""

import json
from datetime import date
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from tramitador.extraer import crear_extractor, extraer
from tramitador.ficha import FichaSiniestro, datos_faltantes
from tramitador.herramientas import buscar_poliza, comprobar_carencia
from tramitador.modelos import crear_modelo

extractor = crear_extractor(crear_modelo())  # la cadena de la fase 1: plantilla | modelo + esquema

# El art. 8.1 del Reglamento solo aplica la carencia a los fenómenos de la naturaleza.
NATURALEZA = {
    "inundacion",
    "viento",
    "terremoto",
    "erupcion_volcanica",
    "embate_de_mar",
    "caida_de_meteorito",
}


class Estado(TypedDict):
    correo: str
    fecha_recepcion: date
    ficha: FichaSiniestro
    poliza: dict
    resultado: str


# --- NODOS ---
def extraer_ficha(estado: Estado) -> dict:
    """El ÚNICO nodo que usa el LLM."""
    return {"ficha": extraer(estado["correo"], estado["fecha_recepcion"], extractor)}


def pedir_datos(estado: Estado) -> dict:
    return {"resultado": "Pedir al asegurado: " + ", ".join(datos_faltantes(estado["ficha"]))}


def consultar_poliza(estado: Estado) -> dict:
    return {"poliza": buscar_poliza.invoke({"numero_poliza": estado["ficha"].numero_poliza})}


def pedir_numero(estado: Estado) -> dict:
    return {"resultado": f"Pedir que revise el número {estado['ficha'].numero_poliza}"}


def comprobar_poliza(estado: Estado) -> dict:
    ficha, poliza = estado["ficha"], estado["poliza"]
    emision = date.fromisoformat(poliza["fecha_emision"])
    vencimiento = date.fromisoformat(poliza["fecha_vencimiento"])

    problemas = []
    if not emision <= ficha.fecha_siniestro <= vencimiento:
        problemas.append("la póliza no estaba en vigor")
    elif ficha.causa in NATURALEZA:
        fechas = {"fecha_emision": emision, "fecha_siniestro": ficha.fecha_siniestro}
        if comprobar_carencia.invoke(fechas)["en_carencia"]:
            problemas.append("está en plazo de carencia")
    if not poliza["recargo_consorcio_pagado"]:
        problemas.append("recargo del Consorcio impagado")

    if problemas:
        return {"resultado": "NO CUBIERTO: " + "; ".join(problemas)}
    return {"resultado": "Póliza correcta: falta valorar si el evento es extraordinario"}


# --- DECISIONES ---
def faltan_datos(estado: Estado) -> Literal["pedir_datos", "consultar_poliza"]:
    return "pedir_datos" if datos_faltantes(estado["ficha"]) else "consultar_poliza"


def existe_la_poliza(estado: Estado) -> Literal["pedir_numero", "comprobar_poliza"]:
    return "pedir_numero" if "error" in estado["poliza"] else "comprobar_poliza"


# --- EL GRAFO ---
constructor = StateGraph(Estado)
for nodo in [extraer_ficha, pedir_datos, consultar_poliza, pedir_numero, comprobar_poliza]:
    constructor.add_node(nodo.__name__, nodo)

constructor.add_edge(START, "extraer_ficha")
constructor.add_conditional_edges("extraer_ficha", faltan_datos)
constructor.add_conditional_edges("consultar_poliza", existe_la_poliza)
for ultimo in ["pedir_datos", "pedir_numero", "comprobar_poliza"]:
    constructor.add_edge(ultimo, END)
grafo = constructor.compile()


if __name__ == "__main__":
    lineas = Path("data/declaraciones.jsonl").read_text().splitlines()
    casos = {c["id"]: c for c in map(json.loads, lineas)}
    for id_caso in ["D01", "D03", "D05", "D06", "D07"]:
        caso = casos[id_caso]
        entrada = {
            "correo": caso["texto"],
            "fecha_recepcion": date.fromisoformat(caso["fecha_recepcion"]),
        }
        print(f"{id_caso}: {caso['texto'][:75]}...")
        camino = []
        for cambio in grafo.stream(entrada, stream_mode="updates"):
            for nodo, novedades in cambio.items():
                camino.append(nodo)
                if nodo == "extraer_ficha":
                    f = novedades["ficha"]
                    print(f"   ficha:     {f.numero_poliza} | {f.fecha_siniestro} | {f.causa}")
        print(f"   camino:    {' → '.join(camino)}")
        print(f"   resultado: {novedades['resultado']}\n")
