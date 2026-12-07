"""Evaluación de la extracción: compara cada ficha con la esperada, campo a campo.

Uso:
    uv run python -m tramitador.evaluar_extraccion            # modelo pequeño
    uv run python -m tramitador.evaluar_extraccion --grande   # modelo grande

Solo se evalúan los campos que figuran en "esperado" de cada caso: si un caso es ambiguo
para un campo (¿un invernadero es edificio u otro?), simplemente no se incluye.
"""

import json
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

from langchain_core.runnables import Runnable

from tramitador.extraer import crear_extractor, extraer
from tramitador.ficha import FichaSiniestro

RAIZ = Path(__file__).resolve().parents[2]
CASOS = RAIZ / "data" / "declaraciones.jsonl"
SALIDA = RAIZ / "data" / "evaluacion"


def cargar_casos(ruta: Path = CASOS) -> list[dict]:
    return [json.loads(linea) for linea in ruta.read_text().splitlines() if linea.strip()]


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sin_tildes.lower().strip()


def comparar(ficha: FichaSiniestro, esperado: dict) -> dict[str, bool]:
    """Acierto (True/False) de cada campo evaluado."""
    obtenido = ficha.model_dump(mode="json")
    aciertos = {}
    for campo, valor in esperado.items():
        if campo == "tipos_bien":
            tipos = sorted({b["tipo"] for b in obtenido["bienes_danados"]})
            aciertos[campo] = tipos == sorted(valor)
        elif campo == "lugar":
            # Basta con que el municipio esperado aparezca en lo extraído.
            lugar = obtenido["lugar"]
            aciertos[campo] = (lugar is None and valor is None) or (
                lugar is not None and valor is not None and _normalizar(valor) in _normalizar(lugar)
            )
        elif campo == "numero_poliza" and valor and obtenido[campo]:
            aciertos[campo] = obtenido[campo].upper().strip() == valor
        else:
            aciertos[campo] = obtenido[campo] == valor
    return aciertos


def evaluar(extractor: Runnable, casos: list[dict]) -> dict:
    por_campo: dict[str, list[bool]] = defaultdict(list)
    detalle = []
    for caso in casos:
        try:
            ficha = extraer(caso["texto"], date.fromisoformat(caso["fecha_recepcion"]), extractor)
        except Exception as error:  # noqa: BLE001 — un fallo de la API o del esquema cuenta como fallo
            detalle.append({"id": caso["id"], "error": repr(error)})
            for campo in caso["esperado"]:
                por_campo[campo].append(False)
            continue
        aciertos = comparar(ficha, caso["esperado"])
        for campo, ok in aciertos.items():
            por_campo[campo].append(ok)
        detalle.append(
            {
                "id": caso["id"],
                "fallos": [c for c, ok in aciertos.items() if not ok],
                "ficha": ficha.model_dump(mode="json"),
            }
        )
    resumen = {campo: sum(v) / len(v) for campo, v in por_campo.items()}
    todos = [ok for v in por_campo.values() for ok in v]
    perfectos = sum(1 for d in detalle if d.get("fallos") == [])
    return {
        "acierto_por_campo": resumen,
        "acierto_global": sum(todos) / len(todos),
        "casos_perfectos": f"{perfectos}/{len(casos)}",
        "detalle": detalle,
    }


def main() -> None:
    from tramitador.modelos import MODELO_GRANDE, MODELO_PEQUENO, crear_modelo

    nombre = MODELO_GRANDE if "--grande" in sys.argv else MODELO_PEQUENO
    resultado = evaluar(crear_extractor(crear_modelo(nombre)), cargar_casos())
    resultado["modelo"] = nombre

    for campo, acierto in resultado["acierto_por_campo"].items():
        print(f"{campo:22} {acierto:6.0%}")
    print(f"{'GLOBAL':22} {resultado['acierto_global']:6.0%}")
    print("Casos perfectos:", resultado["casos_perfectos"])
    for d in resultado["detalle"]:
        if d.get("error") or d["fallos"]:
            print(f"  {d['id']}: {d.get('error') or d['fallos']}")

    SALIDA.mkdir(exist_ok=True)
    destino = SALIDA / f"extraccion_{nombre.split('/')[-1]}.json"
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
    print("Guardado en", destino.relative_to(RAIZ))


if __name__ == "__main__":
    main()
