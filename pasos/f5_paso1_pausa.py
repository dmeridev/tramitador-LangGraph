"""Fase 5, paso 1: parar el grafo para que decida una persona. Sin LLM.

Ejecutar:  uv run python pasos/f5_paso1_pausa.py
"""

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Estado(TypedDict):
    propuesta: str
    decision: str


def proponer(estado: Estado) -> dict:
    return {"propuesta": "NO TRAMITABLE: recargo impagado"}


def revision_humana(estado: Estado) -> dict:
    print("   (entro en revision_humana)")
    # interrupt PARA el grafo aquí y enseña este dato a quien lo ha lanzado. Cuando alguien
    # responde, el nodo se ejecuta otra vez desde el principio e interrupt devuelve la respuesta.
    decision = interrupt(
        {"pregunta": "¿Apruebas esta propuesta?", "propuesta": estado["propuesta"]}
    )
    return {"decision": decision}


constructor = StateGraph(Estado)
constructor.add_node("proponer", proponer)
constructor.add_node("revision_humana", revision_humana)
constructor.add_edge(START, "proponer")
constructor.add_edge("proponer", "revision_humana")
constructor.add_edge("revision_humana", END)

# El checkpointer guarda el estado tras cada paso. Sin él no habría nada que reanudar.
grafo = constructor.compile(checkpointer=InMemorySaver())

# El thread_id es el número de expediente: cada uno tiene su propio estado guardado.
ana = {"configurable": {"thread_id": "expediente-1"}}
luis = {"configurable": {"thread_id": "expediente-2"}}

print("1. Lanzamos dos expedientes: los dos se paran")
for nombre, hilo in [("expediente-1", ana), ("expediente-2", luis)]:
    resultado = grafo.invoke({}, hilo)
    print(f"   {nombre} espera → {resultado['__interrupt__'][0].value}")

print("\n2. ¿En qué mesa está cada uno?")
print("   expediente-1:", grafo.get_state(ana).next)

print("\n3. El tramitador responde solo al primero")
resultado = grafo.invoke(Command(resume="aprobada"), ana)
print("   expediente-1 terminado →", resultado)
print("   expediente-2 sigue en  →", grafo.get_state(luis).next)
