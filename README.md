# tramitador-LangGraph

[![CI](https://github.com/dmeridev/tramitador-LangGraph/actions/workflows/ci.yml/badge.svg)](https://github.com/dmeridev/tramitador-LangGraph/actions/workflows/ci.yml)

Tramitador de siniestros de **riesgos extraordinarios** construido con **LangChain** y
**LangGraph**. Parte del correo del asegurado, extrae los datos, comprueba la póliza, valora el
evento con la normativa del Consorcio de Compensación de Seguros y **espera a que una persona
decida** antes de redactar la respuesta.

**▶ [Prueba la demo](https://tramitador-langgraph.streamlit.app/)** (si lleva tiempo sin visitas, tarda un minuto en despertar).

Es un proyecto personal de aprendizaje, hermano de
[consorcio-RAG](https://github.com/dmeridev/consorcio-RAG), cuya búsqueda reutiliza. No tiene
relación con el Consorcio. Las pólizas y los correos son **inventados**; la normativa es pública.

## Cómo funciona

El LLM lee e interpreta, el código aplica las reglas y una persona decide.

```
correo ─▶ extraer_ficha (LLM) ─ faltan datos ─▶ pedir_datos ⏸ ─▶ (vuelve a extraer)
               │
               ▼
          consultar_poliza ─ no existe ─▶ pedir_datos ⏸
               │
               ▼
          comprobar_poliza ─ incumple algo ────────┐
               │                                   │
               ▼                                   ▼
          valorar_evento (RAG + LLM) ─────────▶ proponer ─▶ revision_humana ⏸ ─▶ redactar (LLM)
```

⏸ = el grafo se para (`interrupt`) y guarda el expediente. Con SQLite, se puede reanudar otro día y
en otro proceso.

| Paso | Quién lo hace |
|---|---|
| Leer el correo y extraer la ficha | LLM, con salida estructurada |
| Datos que faltan, vigencia, recargo y carencia | Código |
| Valorar si el evento es extraordinario | LLM, con los artículos que encuentra el RAG |
| Viento | Código: siempre dudoso, porque la norma exige una medición oficial |
| Decidir | Una persona. Si se aparta de la propuesta, tiene que indicar el motivo |
| Escribir la respuesta | El código pone la decisión y las citas; el LLM, la explicación |

## Resultados: grafo frente a agente libre

El mismo trabajo, hecho por el grafo y por un agente (`create_agent`) que tiene las mismas fuentes y
las mismas reglas en el prompt, con 24 casos que no se usaron para ajustar el sistema:

| | Grafo | Agente libre |
|---|---|---|
| Aciertos | **22 de 24 (92 %)** | 18 de 24 (75 %) |
| Errores peligrosos (decisión firme equivocada) | **0** | 4 |
| Casos sin terminar | 0 | 1 |
| Tokens de media por caso | **3.444** | 4.944 |

Se mide la propuesta, antes de que intervenga la persona. En los dos fallos del grafo, el sistema pide
un dato en lugar de decidir. El caso que el agente no terminó falló por formato en tres intentos.

**Cómo leer estas cifras:** son 24 casos inventados y una ejecución por sistema. Las etiquetas están
escritas a partir de la normativa y están pendientes de una segunda revisión. Sirven para comparar los
dos diseños, no para predecir el acierto con correos reales. Los resultados de cada caso están en
[`data/evaluacion/`](data/evaluacion).

## Puesta en marcha

Hace falta [uv](https://docs.astral.sh/uv/) y una clave de [Groq](https://console.groq.com).

```bash
git clone --recurse-submodules https://github.com/dmeridev/tramitador-LangGraph.git
cd tramitador-LangGraph
uv sync
cp .env.example .env   # y rellena GROQ_API_KEY
```

| Para | Comando |
|---|---|
| Abrir la demo en local | `uv run streamlit run streamlit_app.py` |
| Pasar los tests (sin clave) | `uv run pytest` |
| Ver qué hace y gasta cada nodo | `uv run python pasos/f6_paso1_trazas.py` |
| Ver los resultados guardados (sin clave) | `uv run python -m tramitador.evaluar --resumen` |
| Repetir la evaluación | `uv run python -m tramitador.evaluar --repetir` (y `--sistema agente`) |

La primera búsqueda en la normativa descarga el modelo de embeddings y crea el índice.

## Estructura

- `src/tramitador/`: el código. El grafo está en `grafo.py` y el agente, en `agente.py`.
- `pasos/`: un script por concepto, en el orden en que se aprendieron (`paso1`…`paso6` y después
  `f2_paso1`, `f3_paso1`…).
- `data/`: correos y pólizas inventados, varios con trampa, y los resultados de la evaluación.
- `tests/`: no llaman a ningún LLM.
- `vendor/consorcio-RAG`: el otro proyecto, como submódulo de git.

## CI

En cada subida, GitHub Actions comprueba el estilo, los tests y la búsqueda real en la normativa. Si
todo pasa en `main`, actualiza la rama `deploy`, de la que se publica la demo. Esa rama lleva dentro los
archivos de consorcio-RAG, porque Streamlit Community Cloud no descarga los submódulos. El CI no llama
al LLM: la evaluación se lanza a mano.

## Límites conocidos

- No comprueba que el bien dañado sea el que asegura la póliza.
- El motivo que escribe el LLM puede mencionar mal un artículo. Las referencias válidas son las de
  la lista de normativa consultada, que monta el código.
- La carencia no contempla las excepciones por sustitución de póliza.
- El borrador de la carta hay que leerlo antes de enviarlo.

<details>
<summary>Si en macOS aparece <code>No module named 'tramitador'</code></summary>

Pasa cuando la carpeta está sincronizada con iCloud. Crea el entorno fuera de ella y enlázalo:

```bash
mkdir -p ~/.venvs && mv .venv ~/.venvs/tramitador-LangGraph && ln -s ~/.venvs/tramitador-LangGraph .venv && chflags -R nohidden ~/.venvs/tramitador-LangGraph
```
</details>
