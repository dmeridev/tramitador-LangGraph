"""Búsqueda en la normativa del Consorcio, reutilizando el proyecto consorcio-RAG."""

from functools import lru_cache

from rag_consorcio.bm25 import Tokenizador
from rag_consorcio.buscar import Buscador
from rag_consorcio.demo import preparar_indices


@lru_cache(maxsize=1)
def _buscador() -> Buscador:
    """Se crea una sola vez: cargar el modelo de embeddings es lento."""
    preparar_indices()  # trocea e indexa la normativa solo si aún no está hecho
    # La configuración que ganó la evaluación de consorcio-RAG: artículo + RRF + raíces.
    return Buscador(tokenizador=Tokenizador(raices=True))


def buscar_normativa(pregunta: str, k: int = 5) -> list[dict]:
    """Los k fragmentos de la normativa más relevantes para la pregunta."""
    return [r.fragmento for r in _buscador().buscar(pregunta, metodo="rrf", k=k)]
