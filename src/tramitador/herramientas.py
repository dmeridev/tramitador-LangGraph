"""Herramientas (tools): funciones de nuestro código que el modelo puede pedir que ejecutemos.

El decorador @tool convierte una función normal en una herramienta de LangChain. Lo que el
modelo ve de ella es:
- el NOMBRE de la función,
- el DOCSTRING (la descripción: cuándo usarla y qué devuelve),
- los ARGUMENTOS con sus tipos.
Por eso el docstring no es un comentario para programadores: es parte del prompt.
"""

import json
from datetime import date
from pathlib import Path

from langchain.tools import tool

POLIZAS = Path(__file__).resolve().parents[2] / "data" / "polizas.json"


@tool
def buscar_poliza(numero_poliza: str) -> dict:
    """Busca una póliza por su número y devuelve su ramo, fechas de emisión y vencimiento,
    y si el recargo del Consorcio está pagado. Úsala siempre que necesites datos de una póliza."""
    polizas = json.loads(POLIZAS.read_text())
    numero = numero_poliza.strip().upper()
    poliza = polizas.get(numero)
    if poliza is None:
        # Devolvemos el error como dato, en lugar de lanzar una excepción, para que el modelo
        # pueda leerlo y reaccionar (por ejemplo, avisando de que el número no existe).
        return {"error": f"No existe ninguna póliza con el número {numero_poliza}."}
    # La "nota" es para nosotros (explica la trampa del caso); el modelo no debe verla.
    return {"numero_poliza": numero, **{k: v for k, v in poliza.items() if k != "nota"}}


DIAS_CARENCIA = 7


@tool
def comprobar_carencia(fecha_emision: date, fecha_siniestro: date) -> dict:
    """Calcula si un siniestro causado por un fenómeno de la naturaleza ocurrió dentro del plazo
    de carencia de la póliza. Úsala siempre para esto: no calcules tú los días."""
    # Reglamento del seguro de riesgos extraordinarios, art. 8.1: la emisión tiene que preceder
    # en siete días naturales al siniestro. Simplificado: no contempla las excepciones
    # (sustitución de póliza...) ni una fecha de efecto posterior a la de emisión.
    dias = (fecha_siniestro - fecha_emision).days
    if dias < 0:
        return {"error": "El siniestro es anterior a la emisión de la póliza."}
    return {"dias_desde_emision": dias, "en_carencia": dias < DIAS_CARENCIA}
