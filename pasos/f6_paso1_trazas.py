"""Fase 6, paso 1: trazas. Qué nodo se ejecuta, cuánto tarda y cuántos tokens gasta.

Ejecutar:  uv run python pasos/f6_paso1_trazas.py
"""

import time
from datetime import date

from langchain_core.callbacks import get_usage_metadata_callback
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from tramitador.grafo import crear_grafo, entrada

grafo = crear_grafo(checkpointer=InMemorySaver())
hilo = {"configurable": {"thread_id": "traza"}}


def tramo(dato) -> None:
    """Ejecuta el grafo hasta la siguiente pausa y escribe una línea por nodo."""
    with get_usage_metadata_callback() as uso:
        antes, gastados = time.monotonic(), 0
        # stream devuelve el control después de cada nodo, con lo que ese nodo ha cambiado.
        for cambio in grafo.stream(dato, hilo, stream_mode="updates"):
            ahora = time.monotonic()
            total = sum(u["total_tokens"] for u in uso.usage_metadata.values())
            for nodo, valor in cambio.items():
                campos = "pausa" if nodo == "__interrupt__" else ", ".join(valor)
                print(f"{nodo:18} {ahora - antes:5.1f} s {total - gastados:6} tokens   → {campos}")
            antes, gastados = ahora, total


correo = (
    "El 3 de noviembre se desbordó el río y se inundó la planta baja de mi casa de Orihuela. "
    "Se han estropeado la caldera y los muebles. Póliza H-0153."
)
tramo(entrada(correo, date(2026, 11, 5)))
tramo(Command(resume={"decision": "tramitable"}))

# El checkpointer ha guardado una copia del estado después de cada paso: es el historial.
print("\nHISTORIAL (del primer paso al último)")
for foto in reversed(list(grafo.get_state_history(hilo))):
    print(f"  paso {foto.metadata['step']:2}  siguiente: {', '.join(foto.next) or 'fin'}")
