"""Paso 5: comprobar al modelo con casos cuya respuesta correcta conocemos.

Ejecutar:  uv run python pasos/paso5_comprobar.py
"""

import json
from datetime import date
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

load_dotenv()


# La misma ficha del paso 4, con dos causas más (granizo y disturbios) porque salen en los casos.
class Ficha(BaseModel):
    numero_poliza: str | None = Field(description="Número de póliza. null si no lo indica.")
    fecha_siniestro: date | None = Field(description="Día del siniestro. null si no se sabe.")
    causa: Literal[
        "inundacion",
        "danos_por_agua",
        "lluvia",
        "viento",
        "granizo",
        "terremoto",
        "disturbios",
        "otra",
    ] = Field(
        description=(
            "inundacion: agua que llega desde fuera (riadas, desbordamientos, DANA). "
            "danos_por_agua: escape de una tubería o un electrodoméstico, aunque el "
            "asegurado diga 'inundado'. lluvia: agua de lluvia que entra por el tejado."
        )
    )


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
modelo = init_chat_model("openai/gpt-oss-20b", model_provider="groq", temperature=0)
cadena = plantilla | modelo.with_structured_output(Ficha, method="json_schema", strict=True)

# Los 8 casos: cada uno trae el correo y la ficha CORRECTA (la escribimos nosotros).
casos = [json.loads(linea) for linea in Path("data/declaraciones.jsonl").read_text().splitlines()]

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def con_dia_semana(fecha_iso: str) -> str:
    """'2026-11-27' → 'viernes 27-11-2026'. El día de la semana lo calcula Python, no el LLM."""
    fecha = date.fromisoformat(fecha_iso)
    return f"{DIAS[fecha.weekday()]} {fecha.strftime('%d-%m-%Y')}"


CAMPOS = ["numero_poliza", "fecha_siniestro", "causa"]
aciertos = 0
print(f"{'caso':5} {'póliza':8} {'fecha':8} {'causa':8} qué prueba")
for caso in casos:
    recepcion = con_dia_semana(caso["fecha_recepcion"])
    ficha = cadena.invoke({"correo": caso["texto"], "fecha_recepcion": recepcion})
    obtenido = ficha.model_dump(mode="json")  # la ficha como diccionario, con fechas en texto
    marcas = []
    for campo in CAMPOS:
        bien = obtenido[campo] == caso["esperado"][campo]
        aciertos += bien
        marcas.append("✅" if bien else "❌")
    print(f"{caso['id']:5} {marcas[0]:7} {marcas[1]:7} {marcas[2]:7} {caso['nota']}")
    for campo, marca in zip(CAMPOS, marcas):
        if marca == "❌":
            print(f"      {campo}: esperaba {caso['esperado'][campo]!r}, salió {obtenido[campo]!r}")

total = len(casos) * len(CAMPOS)
print(f"\nAciertos: {aciertos}/{total} ({aciertos / total:.0%})")
