"""Paso 2: mensajes con papel (system y human).

Ejecutar:  uv run python pasos/paso2_mensajes.py
"""

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq")

correo = (
    "Se rompió la tubería de la lavadora y se ha inundado la cocina, y el agua ha pasado "
    "al piso de abajo. Fue el martes 10 de noviembre. Vivo en la calle Sol 4, 2.º B, "
    "de Granada. Póliza H-4410."
)

mensajes = [
    # SYSTEM: quién es el modelo y qué reglas sigue. Lo escribe el programador y no cambia.
    SystemMessage(
        "Eres un tramitador de siniestros. Resume la declaración del asegurado en tres "
        "viñetas: qué pasó, cuándo y dónde. Usa solo lo que dice el texto, sin inventar nada."
    ),
    # HUMAN: los datos de esta llamada. Cambia cada vez (cada correo que llega).
    HumanMessage(correo),
]

respuesta = modelo.invoke(mensajes)
print(respuesta.content)
