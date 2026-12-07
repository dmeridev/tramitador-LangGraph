"""Fase 2, paso 3: la misma pregunta abierta, varias veces. ¿Comprueba siempre lo mismo?

Ejecutar:  uv run python pasos/f2_paso3_repetir.py
"""

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from tramitador.herramientas import buscar_poliza, comprobar_carencia

load_dotenv()

# max_retries: si Groq nos frena por ir muy rápido, LangChain espera y reintenta.
modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq", temperature=0, max_retries=6)
agente = create_agent(
    modelo,
    tools=[buscar_poliza, comprobar_carencia],
    system_prompt=(
        "Eres un tramitador de siniestros del Consorcio. Usa las herramientas para obtener los "
        "datos, no los supongas. Empieza la respuesta por CUBIERTO, NO CUBIERTO o DUDOSO y "
        "explica el motivo en una frase."
    ),
)

# (siniestro, lo que respondería un tramitador)
casos = [
    (
        "El 3 de noviembre de 2026 se desbordó el río e inundó una vivienda. Póliza H-0153.",
        "CUBIERTO: en vigor, recargo pagado y fuera de carencia",
    ),
    (
        "El 23 de noviembre de 2026 un terremoto agrietó una vivienda. Póliza H-0907.",
        "NO CUBIERTO: en carencia (emitida 3 días antes)",
    ),
    (
        (
            "El 21 de noviembre de 2026, en un tumulto popular, rompieron el escaparate de una "
            "tienda. Póliza C-3302."
        ),
        "NO CUBIERTO: recargo impagado (y la carencia no se aplica a tumultos)",
    ),
]

REPETICIONES = 3
for siniestro, correcto in casos:
    print(f"\n### {siniestro}\n    Correcto → {correcto}")
    for n in range(1, REPETICIONES + 1):
        pregunta = f"{siniestro} ¿Está cubierto este siniestro?"
        mensajes = agente.invoke({"messages": [{"role": "user", "content": pregunta}]})["messages"]
        usadas = [c["name"] for m in mensajes if m.type == "ai" for c in m.tool_calls]
        print(f" {n}. herramientas: {' → '.join(usadas) or 'ninguna'}")
        print(f"    {mensajes[-1].content}")
