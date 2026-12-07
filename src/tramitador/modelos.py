"""Creación de los modelos de chat.

`init_chat_model` es el equivalente en LangChain de la clase `ClienteOpenAICompatible` que
escribimos a mano en consorcio-RAG: devuelve un objeto con el mismo interfaz sea cual sea el
proveedor. Para pasar a OpenAI o Anthropic basta con cambiar `proveedor` y `modelo` (e
instalar `langchain-openai` o `langchain-anthropic`).
"""

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

MODELO_GRANDE = "openai/gpt-oss-120b"
MODELO_PEQUENO = "openai/gpt-oss-20b"


def crear_modelo(
    modelo: str = MODELO_PEQUENO, proveedor: str = "groq", **opciones
) -> BaseChatModel:
    """Modelo de chat listo para usar. Lee la clave (GROQ_API_KEY) del archivo .env.

    `opciones` son parámetros propios del proveedor, como `reasoning_effort` en Groq.
    """
    load_dotenv()
    # temperature=0: para extraer datos queremos la respuesta más probable, no creatividad.
    # max_retries: LangChain reintenta solo los errores temporales (límite de peticiones,
    # caídas), algo que en consorcio-RAG había que programar.
    return init_chat_model(
        modelo, model_provider=proveedor, temperature=0, max_retries=8, **opciones
    )
