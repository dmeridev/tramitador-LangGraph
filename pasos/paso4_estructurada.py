"""Paso 4: salida estructurada. El modelo devuelve un objeto Python, no un texto.

Ejecutar:  uv run python pasos/paso4_estructurada.py
"""

from datetime import date
from typing import Literal

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

load_dotenv()


# 1. EL ESQUEMA: qué datos queremos y de qué tipo. Es una clase de Pydantic.
class Ficha(BaseModel):
    numero_poliza: str | None = Field(description="Número de póliza. null si no lo indica.")
    fecha_siniestro: date | None = Field(description="Día del siniestro. null si no se sabe.")
    causa: Literal["inundacion", "danos_por_agua", "lluvia", "viento", "terremoto", "otra"] = Field(
        description=(
            "inundacion: agua que llega desde fuera (riadas, desbordamientos, DANA). "
            "danos_por_agua: escape de una tubería o un electrodoméstico, aunque el "
            "asegurado diga 'inundado'. lluvia: agua de lluvia que entra por el tejado."
        )
    )


# 2. LA PLANTILLA: como en el paso 3, pero ya no pedimos viñetas.
plantilla = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Eres un tramitador de siniestros. Rellena la ficha con los datos de la "
                "declaración. No inventes nada. La declaración se recibió el {fecha_recepcion}."
            ),
        ),
        ("human", "{correo}"),
    ]
)

# 3. EL MODELO "CON ESQUEMA": responde con una Ficha en lugar de con texto libre.
modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq", temperature=0)
modelo_con_esquema = modelo.with_structured_output(Ficha, method="json_schema", strict=True)

cadena = plantilla | modelo_con_esquema

correos = [
    ("20-11-2026", "Ayer, con el vendaval, se cayó un árbol encima de mi coche. Póliza A-2291."),
    (
        "11-11-2026",
        "Se rompió la tubería de la lavadora y se ha inundado la cocina. Póliza H-4410.",
    ),
    ("02-11-2026", "Con la DANA se me ha llenado de agua el sótano del local de Paiporta."),
]

for fecha, texto in correos:
    ficha = cadena.invoke({"correo": texto, "fecha_recepcion": fecha})
    print(type(ficha).__name__, "→", ficha)
    print(
        "   póliza:",
        ficha.numero_poliza,
        "| fecha:",
        ficha.fecha_siniestro,
        "| causa:",
        ficha.causa,
    )
    print()
