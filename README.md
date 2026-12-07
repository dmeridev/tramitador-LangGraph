# tramitador-siniestros

Tramitador de siniestros de **riesgos extraordinarios** construido con **LangChain** y
**LangGraph**. Parte del correo del asegurado, extrae los datos, comprueba la póliza y valora
el evento con la normativa del Consorcio de Compensación de Seguros, citando el artículo.

Es un proyecto de aprendizaje, hermano de
[consorcio-RAG](https://github.com/dmeridev/consorcio-RAG), cuya búsqueda reutiliza. Las
pólizas y las declaraciones son **inventadas**; la normativa es pública.

## Idea central

El LLM lee e interpreta; las reglas fijas las aplica el código.

| Paso | Quién lo hace |
|---|---|
| Leer el correo y extraer la ficha | LLM, con salida estructurada |
| Datos que faltan, vigencia, carencia y recargo | Código |
| Valorar si el evento es extraordinario | LLM, con los artículos que encuentra el RAG |
| Aprobar la decisión | Una persona (pendiente) |

## Estado

| Fase | Qué incluye | Estado |
|---|---|---|
| 1 | Extracción de la ficha con LangChain | ✅ |
| 2 | Herramientas y agente con `create_agent` | ✅ |
| 3 | El proceso como grafo de LangGraph | ✅ |
| 4 | Valoración del evento con la normativa | 🟡 Funciona por separado, falta añadirla al grafo |
| 5 | Pausas para el tramitador y el asegurado | ⏳ |
| 6 | Trazas y evaluación | ⏳ |
| 7 | Demo y CI/CD | ⏳ |

## Estructura

- `src/tramitador/`: el código del proyecto.
- `pasos/`: un script por concepto, en el orden en que se aprendieron. Los de la fase 1 se
  llaman `paso1` a `paso6`; los siguientes, `f2_paso1`, `f3_paso1`…
- `data/`: declaraciones y pólizas inventadas, varias con trampa.
- `tests/`: no llaman a ninguna API.

## Puesta en marcha

Hace falta [uv](https://docs.astral.sh/uv/) y una clave de [Groq](https://console.groq.com).
Los dos repositorios tienen que estar en la misma carpeta:

```bash
git clone https://github.com/dmeridev/consorcio-RAG.git
git clone https://github.com/dmeridev/tramitador-siniestros.git
cd tramitador-siniestros
uv sync
cp .env.example .env   # y rellena GROQ_API_KEY
uv run pytest
uv run python pasos/f3_paso3_llm_en_el_grafo.py
```

La primera búsqueda en la normativa descarga el modelo de embeddings y crea el índice.

Si en macOS aparece `No module named 'tramitador'` y la carpeta está sincronizada con iCloud,
crea el entorno fuera de ella y enlázalo:

```bash
mkdir -p ~/.venvs && mv .venv ~/.venvs/tramitador-siniestros && ln -s ~/.venvs/tramitador-siniestros .venv && chflags -R nohidden ~/.venvs/tramitador-siniestros
```
