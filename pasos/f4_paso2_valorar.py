"""Fase 4, paso 2: buscar los artículos y que el LLM valore el evento citándolos.

Ejecutar:  uv run python pasos/f4_paso2_valorar.py
"""

from tramitador.modelos import MODELO_GRANDE, crear_modelo
from tramitador.valorar import crear_valorador, valorar_evento

# Interpretar la norma es más difícil que extraer datos: aquí usamos el modelo grande.
valorador = crear_valorador(crear_modelo(MODELO_GRANDE))

# (causa, hechos, lo que esperamos)
eventos = [
    ("inundacion", "El río se desbordó y entró agua en la planta baja.", "extraordinario"),
    ("danos_por_agua", "Se rompió la tubería de la lavadora.", "no_extraordinario"),
    ("lluvia", "Entró agua de lluvia por el tejado y manchó el techo.", "no_extraordinario"),
    ("terremoto", "Aparecieron grietas tras un terremoto.", "extraordinario"),
    ("viento", "Un vendaval tiró un árbol sobre un coche.", "dudoso"),
    ("granizo", "El granizo rompió la cubierta de un invernadero.", "no_extraordinario"),
]

for causa, hechos, esperado in eventos:
    r = valorar_evento(causa, hechos, valorador)
    marca = "✅" if r["clasificacion"] == esperado else f"❌ (esperaba {esperado})"
    print(f"{causa}: {r['clasificacion']} {marca}")
    print(f"   motivo: {r['motivo']}")
    print(f"   citas:  {'; '.join(r['citas'])}\n")
