"""Fase 5, paso 2: el tramitador completo, con sus dos pausas. Aquí respondemos con código.

Ejecutar:  uv run python pasos/f5_paso2_tramitador.py
"""

from datetime import date

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from tramitador.grafo import crear_grafo, entrada

grafo = crear_grafo(checkpointer=InMemorySaver())
hilo = {"configurable": {"thread_id": "paiporta"}}

correo = (
    "Hola, con la DANA se desbordó el barranco y se me ha llenado de agua el local que tengo en "
    "Paiporta. Se han perdido todas las existencias de la tienda. ¿Qué tengo que hacer?"
)
print("CORREO:", correo)

# 1. Faltan la póliza y la fecha: el grafo se para y dice qué necesita.
resultado = grafo.invoke(entrada(correo, date(2026, 11, 2)), hilo)
print("\n⏸ PAUSA 1:", resultado["__interrupt__"][0].value)

# 2. Llega la respuesta del asegurado. El grafo vuelve a extraer la ficha con los dos textos.
respuesta = "Perdón, la póliza es la H-0153 y fue el 29 de octubre de 2026."
print("\nASEGURADO:", respuesta)
resultado = grafo.invoke(Command(resume=respuesta), hilo)
print("\n⏸ PAUSA 2:", resultado["__interrupt__"][0].value)

# 3. El tramitador decide, y solo entonces se redacta la carta.
resultado = grafo.invoke(
    Command(resume={"decision": "tramitable", "comentario": "Un perito visitará el local."}), hilo
)
print("\nBORRADOR DE RESPUESTA\n" + "-" * 60 + "\n" + resultado["respuesta"])
