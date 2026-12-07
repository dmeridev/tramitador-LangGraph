"""Paso 1: mandar un mensaje al modelo y ver qué devuelve.

Ejecutar:  uv run python pasos/paso1_hola.py
"""

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()  # lee GROQ_API_KEY del archivo .env

modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq")
respuesta = modelo.invoke("Hola, ¿qué es el Consorcio de Compensación de Seguros? En dos frases.")

print("TIPO:", type(respuesta).__name__)
print()
print("TEXTO:", respuesta.content)
print()
print("TOKENS:", respuesta.usage_metadata)
