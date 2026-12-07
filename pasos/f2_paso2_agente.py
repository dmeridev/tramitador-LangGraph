"""Fase 2, paso 2: un agente. El modelo pide herramientas en bucle hasta poder responder.

Ejecutar:  uv run python pasos/f2_paso2_agente.py
"""

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from tramitador.herramientas import buscar_poliza, comprobar_carencia

load_dotenv()

modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq", temperature=0)

agente = create_agent(
    modelo,
    tools=[buscar_poliza, comprobar_carencia],
    system_prompt=(
        "Eres un tramitador de siniestros. Usa las herramientas para obtener los datos, "
        "no los supongas. Responde en dos frases como máximo."
    ),
)

pregunta = (
    "Un terremoto dañó una vivienda el 23 de noviembre de 2026. La póliza es la H-0907. "
    "¿El siniestro está dentro del plazo de carencia?"
)

resultado = agente.invoke({"messages": [{"role": "user", "content": pregunta}]})

# El agente devuelve la conversación entera: así vemos cada vuelta del bucle.
for mensaje in resultado["messages"]:
    if mensaje.type == "ai" and mensaje.tool_calls:
        for llamada in mensaje.tool_calls:
            print(f"[ai]    PIDE → {llamada['name']}({llamada['args']})")
    else:
        print(f"[{mensaje.type}]".ljust(7), mensaje.content)

llamadas = [m for m in resultado["messages"] if m.type == "ai"]
tokens = sum(m.usage_metadata["total_tokens"] for m in llamadas)
print(f"\nLlamadas al modelo: {len(llamadas)} | Tokens en total: {tokens}")
