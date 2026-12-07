"""Ficha del siniestro: lo que el LLM extrae de la declaración del asegurado.

El esquema cumple dos papeles a la vez:

1. **Instrucciones para el LLM.** LangChain convierte esta clase en un JSON Schema que se
   manda al modelo; las descripciones de cada campo (`Field(description=...)`) forman parte
   del prompt.
2. **Validación de la respuesta.** Pydantic comprueba tipos y valores permitidos: si el
   modelo devuelve una causa que no está en la lista o una fecha mal formada, falla aquí y
   no más adelante.

Todos los campos son obligatorios pero pueden ser `None`: el modelo tiene que pronunciarse
sobre cada uno, y `None` significa "la declaración no lo dice". El modo estricto de la API
exige además que no haya campos opcionales ni propiedades extra.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Causa = Literal[
    "inundacion",
    "danos_por_agua",
    "lluvia",
    "viento",
    "granizo",
    "nieve",
    "terremoto",
    "erupcion_volcanica",
    "embate_de_mar",
    "caida_de_meteorito",
    "atentado",
    "disturbios",
    "incendio",
    "robo",
    "otra",
]

TipoBien = Literal["edificio", "contenido", "vehiculo", "otro"]


class BienDanado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: TipoBien = Field(
        description=(
            "edificio: la construcción y sus instalaciones fijas (paredes, techos, puertas, "
            "ventanas, escaparates, caldera, cubiertas). contenido: muebles, "
            "electrodomésticos, enseres, existencias o mercancías. vehiculo: coches, motos, "
            "furgonetas. otro: cualquier otra cosa (cosechas, animales, jardines…)."
        )
    )
    descripcion: str = Field(description="Qué se ha dañado, en pocas palabras.")


class FichaSiniestro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    numero_poliza: str | None = Field(
        description="Número de póliza tal como lo escribe el asegurado. null si no lo indica."
    )
    fecha_siniestro: date | None = Field(
        description=(
            "Día en que ocurrió el siniestro, en formato AAAA-MM-DD. Las fechas relativas "
            "('ayer', 'el domingo') se calculan a partir de la fecha de recepción. null si no "
            "se puede saber."
        )
    )
    lugar: str | None = Field(
        description="Municipio (y dirección si la da) donde ocurrió. null si no lo indica."
    )
    causa: Causa | None = Field(
        description=(
            "Fenómeno que causó los daños según el relato. inundacion: agua que llega desde "
            "fuera (desbordamiento de ríos o ramblas, riadas, DANA, agua acumulada en la "
            "calle). danos_por_agua: escapes de tuberías, electrodomésticos o instalaciones "
            "del propio edificio. lluvia: agua de lluvia que entra por tejados, ventanas o "
            "filtraciones. disturbios: altercados, motines o tumultos. null si no se puede "
            "saber."
        )
    )
    descripcion_hechos: str = Field(
        description=(
            "Resumen neutro de lo ocurrido en dos o tres frases, en tercera persona. Conserva "
            "siempre cómo se produjo el daño tal como lo cuenta: de dónde venía el agua y por dónde "
            "entró (un río o barranco desbordado, la lluvia por el tejado, una tubería…), qué lo "
            "golpeó o quién lo causó."
        )
    )
    bienes_danados: list[BienDanado] = Field(
        description="Bienes dañados que menciona. Lista vacía si no menciona ninguno."
    )
    hay_heridos: bool | None = Field(
        description=(
            "true si menciona personas heridas, false si dice expresamente que no las hay, "
            "null si no dice nada."
        )
    )
    importe_estimado_eur: float | None = Field(
        description=(
            "Importe total de los daños que estima el propio asegurado, en euros. null si no "
            "da una estimación."
        )
    )


# Datos sin los cuales no se puede seguir tramitando. Lo decide el código, no el LLM: es una
# regla de negocio fija y tiene que dar siempre el mismo resultado.
OBLIGATORIOS = ("numero_poliza", "fecha_siniestro", "lugar", "causa", "bienes_danados")


def datos_faltantes(ficha: FichaSiniestro) -> list[str]:
    """Campos obligatorios que la declaración no aporta (None o lista vacía)."""
    return [campo for campo in OBLIGATORIOS if not getattr(ficha, campo)]


def incoherencias(ficha: FichaSiniestro, fecha_recepcion: date) -> list[str]:
    """Comprobaciones de sentido común que el código hace mejor que el LLM."""
    problemas = []
    if ficha.fecha_siniestro and ficha.fecha_siniestro > fecha_recepcion:
        problemas.append("La fecha del siniestro es posterior a la de recepción.")
    if ficha.importe_estimado_eur is not None and ficha.importe_estimado_eur < 0:
        problemas.append("El importe estimado es negativo.")
    return problemas
