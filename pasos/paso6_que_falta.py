"""Paso 6: lo que decide el código, no el modelo. Este script NO llama a ningún LLM.

Ejecutar:  uv run python pasos/paso6_que_falta.py
"""

from datetime import date

from pydantic import ValidationError

from tramitador.ficha import BienDanado, FichaSiniestro, datos_faltantes, incoherencias

# Tres fichas escritas a mano, como si las hubiera devuelto el modelo.
completa = FichaSiniestro(
    numero_poliza="H-0153",
    fecha_siniestro=date(2026, 11, 3),
    lugar="Orihuela",
    causa="inundacion",
    descripcion_hechos="El desbordamiento del río inundó la planta baja.",
    bienes_danados=[BienDanado(tipo="contenido", descripcion="sofá y nevera")],
    hay_heridos=False,
    importe_estimado_eur=12000,
)

# Como el caso D03: "con la DANA se me ha llenado de agua el sótano del local de Paiporta".
incompleta = completa.model_copy(update={"numero_poliza": None, "fecha_siniestro": None})

# Una fecha imposible: el siniestro sería posterior a la llegada del correo.
rara = completa.model_copy(update={"fecha_siniestro": date(2026, 12, 1)})

recepcion = date(2026, 11, 5)
for nombre, ficha in [("completa", completa), ("incompleta", incompleta), ("rara", rara)]:
    faltan = ", ".join(datos_faltantes(ficha)) or "nada"
    raras = " ".join(incoherencias(ficha, recepcion)) or "ninguna"
    print(f"{nombre:11} faltan: {faltan:32} incoherencias: {raras}")

# Y lo que pasa si alguien (o el modelo) intenta colar un campo que no existe:
print()
try:
    FichaSiniestro(**completa.model_dump(), cubierto=True)
except ValidationError as error:
    print("Rechazada:", str(error).splitlines()[0], "→", str(error).splitlines()[1])
