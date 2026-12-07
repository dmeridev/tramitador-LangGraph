"""Evaluación de la decisión: del correo a la propuesta, antes de que intervenga una persona.

    uv run python -m tramitador.evaluar                      # el grafo, con los 24 casos
    uv run python -m tramitador.evaluar --sistema agente     # el agente libre
    uv run python -m tramitador.evaluar --casos E01,E05      # solo algunos
    uv run python -m tramitador.evaluar --resumen            # sin llamar al LLM

Cada resultado se guarda al momento en data/evaluacion/decision_<sistema>.jsonl. Si se agota la
cuota, al repetir el comando solo se ejecutan los casos que faltan (con --repetir, todos).
"""

import argparse
import json
import time
from collections import Counter
from datetime import date
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback
from langgraph.checkpoint.memory import InMemorySaver

from tramitador.extraer import con_dia_semana
from tramitador.grafo import crear_grafo, entrada
from tramitador.modelos import MODELO_GRANDE, crear_modelo

RAIZ = Path(__file__).resolve().parents[2]
CASOS = RAIZ / "data" / "casos_evaluacion.jsonl"
SALIDA = RAIZ / "data" / "evaluacion"
SISTEMAS = ("grafo", "agente")


def leer(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    return [json.loads(linea) for linea in ruta.read_text().splitlines() if linea.strip()]


def decision_del_grafo(resultado: dict) -> tuple[str, list[str]]:
    """El grafo se para en una de sus dos pausas: ahí está su decisión."""
    pausa = resultado["__interrupt__"][0].value
    if pausa["tipo"] == "pedir_datos":
        return "pedir_datos", pausa["pendientes"]
    return pausa["propuesta"]["decision"], pausa["propuesta"]["motivos"]


def preparar(sistema: str):
    """Función que recibe un caso y devuelve (decisión, motivos)."""
    if sistema == "grafo":
        grafo = crear_grafo(checkpointer=InMemorySaver())

        def ejecutar(caso: dict) -> tuple[str, list[str]]:
            hilo = {"configurable": {"thread_id": caso["id"]}}
            recepcion = date.fromisoformat(caso["fecha_recepcion"])
            return decision_del_grafo(grafo.invoke(entrada(caso["texto"], recepcion), hilo))

        return ejecutar

    from tramitador.agente import crear_agente

    agente = crear_agente(crear_modelo(MODELO_GRANDE))

    def ejecutar_agente(caso: dict) -> tuple[str, list[str]]:
        recepcion = con_dia_semana(date.fromisoformat(caso["fecha_recepcion"]))
        texto = f"Fecha de recepción: {recepcion}\n\n<declaracion>\n{caso['texto']}\n</declaracion>"
        r = agente.invoke(
            {"messages": [{"role": "user", "content": texto}]}, {"recursion_limit": 30}
        )
        return r["structured_response"].decision, [r["structured_response"].motivo]

    return ejecutar_agente


def medir(caso: dict, ejecutar) -> dict:
    inicio = time.monotonic()
    with get_usage_metadata_callback() as uso:
        decision, motivos = ejecutar(caso)
    return {
        "id": caso["id"],
        "esperado": caso["esperado"],
        "decision": decision,
        "motivos": motivos,
        "tokens": sum(u["total_tokens"] for u in uso.usage_metadata.values()),
        "segundos": round(time.monotonic() - inicio, 1),
    }


def resumir(resultados: list[dict]) -> dict:
    """Acierto y, aparte, los errores peligrosos: decidir mal en firme en lugar de dudar."""
    aciertos = [r for r in resultados if r["decision"] == r["esperado"]]
    firmes = ("tramitable", "no_tramitable")
    peligrosos = [r for r in resultados if r not in aciertos and r["decision"] in firmes]
    return {
        "casos": len(resultados),
        "aciertos": len(aciertos),
        "acierto": len(aciertos) / len(resultados) if resultados else 0.0,
        "errores_peligrosos": [r["id"] for r in peligrosos],
        "tokens_por_caso": sum(r["tokens"] for r in resultados) / max(len(resultados), 1),
    }


def imprimir(sistema: str, resultados: list[dict]) -> None:
    r = resumir(resultados)
    print(f"\n=== {sistema.upper()} ===")
    print(f"Acierto: {r['aciertos']}/{r['casos']} ({r['acierto']:.0%})")
    print(f"Errores peligrosos: {', '.join(r['errores_peligrosos']) or 'ninguno'}")
    print(f"Tokens por caso: {r['tokens_por_caso']:.0f}")
    for x in resultados:
        if x["decision"] != x["esperado"]:
            print(f"  {x['id']}: esperaba {x['esperado']}, salió {x['decision']}: {x['motivos']}")
    print("Decisiones:", dict(Counter(x["decision"] for x in resultados)))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sistema", choices=SISTEMAS, default="grafo")
    p.add_argument("--casos", help="identificadores separados por comas")
    p.add_argument("--repetir", action="store_true")
    p.add_argument("--resumen", action="store_true")
    a = p.parse_args()

    if a.resumen:
        for sistema in SISTEMAS:
            if guardados := leer(SALIDA / f"decision_{sistema}.jsonl"):
                imprimir(sistema, guardados)
        return

    casos = leer(CASOS)
    if a.casos:
        casos = [c for c in casos if c["id"] in a.casos.split(",")]
    SALIDA.mkdir(exist_ok=True)
    ruta = SALIDA / f"decision_{a.sistema}.jsonl"
    if a.repetir:
        ruta.unlink(missing_ok=True)
    hechos = {r["id"] for r in leer(ruta)}

    ejecutar = preparar(a.sistema)
    for caso in casos:
        if caso["id"] in hechos:
            continue
        try:
            resultado = medir(caso, ejecutar)
        except Exception as error:  # noqa: BLE001 — cuota o red: se reintenta otro día
            print(f"{caso['id']}: no se pudo ejecutar ({type(error).__name__}: {str(error)[:200]})")
            continue
        with ruta.open("a") as f:
            f.write(json.dumps(resultado, ensure_ascii=False) + "\n")
        marca = "✅" if resultado["decision"] == resultado["esperado"] else "❌"
        print(
            f"{caso['id']} {marca} {resultado['decision']} ({resultado['tokens']} tokens)",
            flush=True,
        )
    imprimir(a.sistema, leer(ruta))


if __name__ == "__main__":
    main()
