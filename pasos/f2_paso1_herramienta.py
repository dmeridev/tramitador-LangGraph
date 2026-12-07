"""Fase 2, paso 1: una herramienta y cómo el modelo PIDE usarla (pero no la ejecuta).

Ejecutar:  uv run python pasos/f2_paso1_herramienta.py
"""

import json

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from tramitador.herramientas import buscar_poliza

load_dotenv()

# --- 1. Lo que el modelo "ve" de la herramienta ---
print("=== LA HERRAMIENTA, VISTA POR EL MODELO ===")
print("nombre:     ", buscar_poliza.name)
print("descripción:", buscar_poliza.description)
print("argumentos: ", json.dumps(buscar_poliza.args, ensure_ascii=False))

# --- 2. Le damos la herramienta al modelo con bind_tools ---
modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq", temperature=0)
modelo_con_herramientas = modelo.bind_tools([buscar_poliza])

respuesta = modelo_con_herramientas.invoke(
    "¿Estaba en vigor la póliza H-0907 el 23 de noviembre de 2026?"
)

print("\n=== LA RESPUESTA DEL MODELO ===")
print("texto:          ", repr(respuesta.content))
print("pide herramienta:", respuesta.tool_calls)

# --- 3. La ejecutamos NOSOTROS, con los argumentos que ha pedido el modelo ---
print("\n=== EJECUTAMOS LA HERRAMIENTA ===")
for llamada in respuesta.tool_calls:
    resultado = buscar_poliza.invoke(llamada["args"])
    print(resultado)
