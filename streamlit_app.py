"""Demo del tramitador. La lógica está en `tramitador.grafo`; aquí solo está la interfaz.

Uso local: `uv run streamlit run streamlit_app.py`
En Streamlit Community Cloud, la clave va en los *secrets* de la app: GROQ_API_KEY = "..."
"""

import json
import os
import uuid
from datetime import date
from pathlib import Path

import streamlit as st
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from tramitador.grafo import Servicios, crear_grafo, crear_servicios, entrada

DATOS = Path(__file__).parent / "data"
REPO = "https://github.com/dmeridev/tramitador-LangGraph"
MAX_CARACTERES = 1000
MAX_EXPEDIENTES = 8  # por visita: la cuota gratuita de Groq es de todos

NODOS = {
    "extraer_ficha": "🤖 Leer el correo y extraer la ficha",
    "pedir_datos": "✉️ Incorporar la respuesta del asegurado",
    "consultar_poliza": "🗂️ Consultar la póliza",
    "comprobar_poliza": "📏 Comprobar vigencia, recargo y carencia",
    "valorar_evento": "🤖 Valorar el evento con la normativa",
    "proponer": "📋 Preparar la propuesta",
    "revision_humana": "👤 Registrar la decisión del tramitador",
    "redactar": "🤖 Redactar el borrador de respuesta",
}
DECISIONES = {
    "tramitable": "✅ Tramitable",
    "no_tramitable": "⛔ No tramitable",
    "dudoso": "❓ Dudoso: hace falta criterio humano",
}

st.set_page_config(page_title="Tramitador LangGraph", page_icon="🌊", layout="centered")


def cargar_secretos() -> None:
    """Pasa los secrets de Streamlit a variables de entorno. En local no hay: se usa .env."""
    try:
        secretos = dict(st.secrets)
    except Exception:  # noqa: BLE001 — sin fichero de secrets
        return
    for nombre in ("GROQ_API_KEY", "RAG_EMBEDDINGS"):
        if nombre in secretos and not os.getenv(nombre):
            os.environ[nombre] = str(secretos[nombre])


@st.cache_resource(show_spinner="Preparando el tramitador…")
def servicios() -> Servicios:
    """Los modelos se crean una vez y se comparten entre todas las visitas."""
    return crear_servicios()


def grafo():
    """Cada visita tiene su propia memoria: nadie ve los expedientes de los demás."""
    if "grafo" not in st.session_state:
        st.session_state.grafo = crear_grafo(servicios(), InMemorySaver())
    return st.session_state.grafo


def hilo() -> dict:
    return {"configurable": {"thread_id": st.session_state.expediente}}


def avanzar(dato) -> None:
    """Ejecuta el grafo hasta la siguiente pausa o hasta el final, enseñando cada nodo."""
    try:
        with st.status("Tramitando…", expanded=True) as estado:
            for cambio in grafo().stream(dato, hilo(), stream_mode="updates"):
                for nodo in cambio:
                    if nodo in NODOS:
                        st.write(NODOS[nodo])
            estado.update(label="Hecho", state="complete")
    except Exception as error:  # noqa: BLE001 — cuota agotada, red o clave
        print(f"Error al tramitar: {type(error).__name__}: {error}")
        st.session_state.error = (
            "El modelo no ha respondido, seguramente por el límite de la cuota gratuita. "
            "El expediente está guardado: espera un minuto y pulsa Reintentar."
        )
    st.rerun()


def mostrar(valores: dict) -> None:
    if ficha := valores.get("ficha"):
        with st.expander("Ficha extraída por el LLM", expanded=True):
            bienes = "; ".join(b["descripcion"] for b in ficha["bienes_danados"]) or "—"
            st.table(
                {
                    "Dato": ["Póliza", "Fecha", "Lugar", "Causa", "Bienes dañados", "Hechos"],
                    "Valor": [
                        ficha["numero_poliza"] or "—",
                        ficha["fecha_siniestro"] or "—",
                        ficha["lugar"] or "—",
                        (ficha["causa"] or "—").replace("_", " "),
                        bienes,
                        ficha["descripcion_hechos"],
                    ],
                }
            )
    if comprobaciones := valores.get("comprobaciones"):
        with st.expander("Reglas comprobadas por el código", expanded=True):
            for c in comprobaciones:
                st.write(
                    "✅" if c["ok"] else "❌", f"**{c['regla'].capitalize()}.** {c['detalle']}"
                )
    if propuesta := valores.get("propuesta"):
        st.subheader("Propuesta del sistema")
        st.write(f"**{DECISIONES[propuesta['decision']]}**")
        for motivo in propuesta["motivos"]:
            st.write(motivo)
        if propuesta["citas"]:
            st.caption("Normativa consultada: " + "; ".join(propuesta["citas"]))


def pantalla_inicio() -> None:
    ejemplos = [json.loads(x) for x in (DATOS / "declaraciones.jsonl").read_text().splitlines()]
    por_nota = {f"{e['id']} · {e['nota']}": e for e in ejemplos}
    elegido = st.selectbox("Elige un correo de ejemplo o escribe el tuyo", list(por_nota))
    ejemplo = por_nota[elegido]
    with st.form("nuevo"):
        correo = st.text_area(
            "Correo del asegurado", ejemplo["texto"], height=180, max_chars=MAX_CARACTERES
        )
        recepcion = st.date_input(
            "Fecha de recepción", date.fromisoformat(ejemplo["fecha_recepcion"])
        )
        enviar = st.form_submit_button("Tramitar", type="primary")
    with st.expander("Pólizas inventadas con las que puedes probar"):
        polizas = json.loads((DATOS / "polizas.json").read_text())
        st.table(
            [
                {
                    "Póliza": numero,
                    "Ramo": p["ramo"],
                    "Emisión": p["fecha_emision"],
                    "Vencimiento": p["fecha_vencimiento"],
                    "Recargo pagado": "Sí" if p["recargo_consorcio_pagado"] else "No",
                }
                for numero, p in polizas.items()
            ]
        )
    if enviar and correo.strip():
        usados = st.session_state.get("usados", 0)
        if usados >= MAX_EXPEDIENTES:
            st.error("Has llegado al límite de expedientes de esta demo. ¡Gracias por probarla!")
            return
        st.session_state.usados = usados + 1
        st.session_state.expediente = str(uuid.uuid4())
        st.session_state.inicio = entrada(correo.strip(), recepcion)
        avanzar(st.session_state.inicio)


def pantalla_expediente() -> None:
    guardado = grafo().get_state(hilo())
    mostrar(guardado.values)
    pausas = guardado.interrupts

    if error := st.session_state.get("error"):
        st.error(error)
        if st.button("Reintentar", type="primary"):
            del st.session_state.error
            # None = sigue por donde se quedó. Si no llegó ni a empezar, se lanza de nuevo.
            avanzar(None if guardado.next else st.session_state.inicio)
    elif pausas and pausas[0].value["tipo"] == "pedir_datos":
        st.subheader("⏸ Faltan datos del asegurado")
        st.write("Hay que aclarar: " + "; ".join(pausas[0].value["pendientes"]))
        with st.form("respuesta", clear_on_submit=True):
            texto = st.text_area("Responde como si fueras el asegurado", max_chars=MAX_CARACTERES)
            if st.form_submit_button("Enviar respuesta", type="primary") and texto.strip():
                avanzar(Command(resume=texto.strip()))
    elif pausas:
        st.subheader("⏸ Revisión del tramitador")
        if aviso := pausas[0].value["aviso"]:
            st.warning(aviso)
        with st.form("revision"):
            decision = st.radio(
                "Tu decisión",
                ["tramitable", "no_tramitable"],
                format_func=DECISIONES.get,
                index=None,
                horizontal=True,
            )
            comentario = st.text_input(
                "Motivo (obligatorio si te apartas de la propuesta)", max_chars=300
            )
            if st.form_submit_button("Confirmar", type="primary"):
                if decision is None:
                    st.warning("Elige una decisión.")
                else:
                    avanzar(Command(resume={"decision": decision, "comentario": comentario}))
    elif respuesta := guardado.values.get("respuesta"):
        st.subheader("Borrador de respuesta")
        st.text(respuesta)
        st.caption("Es un borrador: la demo no envía nada.")

    if st.button("Empezar otro expediente"):
        for clave in ("expediente", "error", "inicio"):
            st.session_state.pop(clave, None)
        st.rerun()


cargar_secretos()
st.title("Tramitador de siniestros con LangGraph")
st.markdown(
    "Del correo de un asegurado a una propuesta razonada sobre **riesgos extraordinarios**. "
    "El LLM lee e interpreta, el código aplica las reglas y **una persona decide**."
)
st.link_button("Ver el código en GitHub", REPO, icon=":material/code:")
st.warning(
    "Proyecto personal de aprendizaje, sin relación con el Consorcio de Compensación de Seguros. "
    "Las pólizas son inventadas y las respuestas no tienen validez legal. No escribas datos "
    "personales: el texto se envía a un proveedor externo (Groq).",
    icon="⚠️",
)

if "expediente" in st.session_state:
    pantalla_expediente()
else:
    pantalla_inicio()
