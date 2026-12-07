"""Fase 4, paso 1: buscar en la normativa con el RAG del otro proyecto. Todavía sin LLM.

Ejecutar:  uv run python pasos/f4_paso1_normativa.py
"""

from tramitador.normativa import buscar_normativa

preguntas = [
    "¿Es un riesgo extraordinario la inundación por el desbordamiento de un río?",
    "¿Cubre el Consorcio los daños por la rotura de una tubería?",
    "¿Qué se entiende por inundación extraordinaria y qué agua queda excluida?",
]

for pregunta in preguntas:
    print(f"\n{pregunta}")
    for puesto, fragmento in enumerate(buscar_normativa(pregunta), start=1):
        print(f"  {puesto}. {fragmento['cita']}")
