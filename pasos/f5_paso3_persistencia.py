"""Fase 5, paso 3: el expediente se guarda en disco y se resuelve otro día.

Son DOS ejecuciones separadas. Entre una y otra el programa está cerrado:

    uv run python pasos/f5_paso3_persistencia.py abrir
    uv run python pasos/f5_paso3_persistencia.py resolver
"""

import sys
from datetime import date

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from tramitador.grafo import crear_grafo, entrada

hilo = {"configurable": {"thread_id": "lorca"}}
correo = (
    "Tras el terremoto de anoche han aparecido grietas en las paredes de mi vivienda de Lorca. "
    "Póliza H-0907."
)

# Lo único que cambia respecto al paso 2: SqliteSaver en lugar de InMemorySaver.
with SqliteSaver.from_conn_string("data/expedientes.sqlite") as memoria:
    grafo = crear_grafo(checkpointer=memoria)

    if sys.argv[1:] == ["abrir"]:
        memoria.delete_thread("lorca")  # para poder repetir la prueba desde cero
        resultado = grafo.invoke(entrada(correo, date(2026, 11, 24)), hilo)
        print("⏸ Guardado en disco, a la espera de:", resultado["__interrupt__"][0].value)
        print("\nCierra el programa tranquilamente. Después ejecuta:  ... resolver")
    elif sys.argv[1:] == ["resolver"]:
        guardado = grafo.get_state(hilo)
        if not guardado.next:
            sys.exit("No hay ningún expediente pendiente: ejecuta antes 'abrir'.")
        print("Recuperado del disco. Está en:", guardado.next[0])
        print("Propuesta:", guardado.values["propuesta"])
        resultado = grafo.invoke(Command(resume={"decision": "no_tramitable"}), hilo)
        print("\n" + resultado["respuesta"])
    else:
        sys.exit(__doc__)
