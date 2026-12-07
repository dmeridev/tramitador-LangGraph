"""Borrador de la respuesta al asegurado.

El código escribe la decisión y las citas. El LLM solo redacta la explicación: así no puede
cambiar lo que ha decidido el tramitador ni citar un artículo equivocado.
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

DECISIONES = {
    "tramitable": "Su siniestro se ha admitido a trámite.",
    "no_tramitable": "Su siniestro no puede tramitarse como riesgo extraordinario.",
}

PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Redactas la explicación de una carta a un asegurado. La decisión ya está tomada "
                "y va escrita antes: no la repitas, no la cambies ni la matices. Explica el motivo "
                "en dos o tres frases, en lenguaje claro, respetuoso y de usted. Usa solo los "
                "motivos que se te dan. No prometas importes, plazos ni indemnizaciones y no pongas "
                "saludo ni despedida. No escribas números de artículo ni de fragmento: si un "
                "motivo dice 'según el fragmento 1', escribe 'según la normativa'."
            ),
        ),
        ("human", "Decisión: {decision}\n\nMotivos:\n{motivos}"),
    ]
)


def crear_redactor(modelo: BaseChatModel) -> Runnable:
    # StrOutputParser saca el texto del AIMessage: la cadena devuelve un str.
    return PROMPT | modelo | StrOutputParser()


def redactar(decision: str, motivos: list[str], citas: list[str], redactor: Runnable) -> str:
    frase = DECISIONES[decision]
    explicacion = redactor.invoke({"decision": frase, "motivos": "\n".join(motivos)}).strip()
    if not explicacion:
        # El nodo falla y LangGraph lo reintenta: mejor eso que una carta sin motivo.
        raise ValueError("El modelo no ha escrito la explicación.")
    partes = ["Estimado/a asegurado/a:", frase, explicacion]
    if citas:
        partes.append("Normativa consultada: " + "; ".join(citas) + ".")
    partes.append("Atentamente,\nDepartamento de siniestros")
    return "\n\n".join(partes)
