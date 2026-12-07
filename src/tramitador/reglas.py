"""Reglas fijas sobre la póliza. Código normal: ni LLM ni LangGraph."""

from datetime import date

from tramitador.ficha import FichaSiniestro
from tramitador.herramientas import comprobar_carencia

# El art. 8.1 del Reglamento solo aplica la carencia a los fenómenos de la naturaleza.
NATURALEZA = {
    "inundacion",
    "viento",
    "terremoto",
    "erupcion_volcanica",
    "embate_de_mar",
    "caida_de_meteorito",
}


def comprobar(ficha: FichaSiniestro, poliza: dict) -> list[dict]:
    """Cada regla con su resultado. Se comprueban todas, aunque falle la primera."""
    emision = date.fromisoformat(poliza["fecha_emision"])
    vencimiento = date.fromisoformat(poliza["fecha_vencimiento"])
    en_vigor = emision <= ficha.fecha_siniestro <= vencimiento

    resultado = [
        {
            "regla": "vigencia",
            "ok": en_vigor,
            "detalle": f"La póliza estaba en vigor del {emision:%d-%m-%Y} al {vencimiento:%d-%m-%Y} "
            f"y el siniestro es del {ficha.fecha_siniestro:%d-%m-%Y}.",
        },
        {
            "regla": "recargo",
            "ok": poliza["recargo_consorcio_pagado"],
            "detalle": "El recargo del Consorcio está pagado."
            if poliza["recargo_consorcio_pagado"]
            else "El recargo del Consorcio no está pagado.",
        },
    ]
    if en_vigor and ficha.causa in NATURALEZA:
        carencia = comprobar_carencia.invoke(
            {"fecha_emision": emision, "fecha_siniestro": ficha.fecha_siniestro}
        )
        resultado.append(
            {
                "regla": "carencia",
                "ok": not carencia["en_carencia"],
                "detalle": f"Entre la emisión y el siniestro pasaron {carencia['dias_desde_emision']} "
                "días; la carencia es de 7.",
            }
        )
    return resultado
