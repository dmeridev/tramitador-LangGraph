"""Paso 3: plantillas de prompt y el operador |.

Ejecutar:  uv run python pasos/paso3_plantilla.py
"""

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq")

# La plantilla: los mismos dos mensajes del paso 2, pero con HUECOS entre llaves.
plantilla = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Eres un tramitador de siniestros. Resume la declaración del asegurado en tres "
                "viñetas: qué pasó, cuándo y dónde. Usa solo lo que dice el texto. "
                "La declaración se recibió el {fecha_recepcion}: úsala para las fechas relativas."
            ),
        ),
        ("human", "{correo}"),
    ]
)

# --- 1. Qué hace la plantilla por sí sola (sin llamar al modelo) ---
correo = "Ayer por la noche, con el vendaval, se cayó un árbol encima de mi coche en Tarifa."
mensajes = plantilla.invoke({"correo": correo, "fecha_recepcion": "20-11-2026"})

print("=== MENSAJES QUE GENERA LA PLANTILLA ===")
for m in mensajes.to_messages():
    print(f"[{m.type}] {m.content}\n")

# --- 2. Plantilla y modelo encadenados con | ---
cadena = plantilla | modelo

correos = [
    ("20-11-2026", correo),
    ("24-11-2026", "Tras el terremoto de anoche han aparecido grietas en mi casa de Lorca."),
]

print("=== RESPUESTAS DEL MODELO ===")
for fecha, texto in correos:
    respuesta = cadena.invoke({"correo": texto, "fecha_recepcion": fecha})
    print(respuesta.content, "\n")
