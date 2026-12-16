"""Menú lateral con tarjetas de navegación y estado del API."""

import streamlit as st

from core.config import API_URL, SECCIONES
from services.api import estado_api

ESTILOS = """
<style>
[data-testid="stSidebar"] .stButton button { width: 100%; }
.tarjeta-titulo { font-size: 1.15rem; font-weight: 600; margin: 0; }
.tarjeta-frase { font-size: 0.85rem; opacity: 0.75; margin: 0.2rem 0 0.6rem; }
</style>
"""


@st.cache_data(ttl=15, show_spinner=False)
def _estado_cacheado() -> tuple[bool, str]:
    """Consulta el estado del API como máximo cada 15 segundos."""
    return estado_api()


def barra_lateral() -> str:
    """Dibuja el menú y devuelve la sección elegida.

    Returns:
        Clave de la sección activa (``dashboard`` o ``prediccion``).
    """
    st.markdown(ESTILOS, unsafe_allow_html=True)
    if "seccion" not in st.session_state:
        st.session_state["seccion"] = SECCIONES[0]["clave"]
    with st.sidebar:
        st.markdown("## 🛒 Predict Future Sales")
        st.caption("1C Company · ventas mensuales por tienda y producto")
        for seccion in SECCIONES:
            activa = st.session_state["seccion"] == seccion["clave"]
            with st.container(border=True):
                st.markdown(
                    f"<p class='tarjeta-titulo'>{seccion['icono']} "
                    f"{seccion['nombre']}</p>"
                    f"<p class='tarjeta-frase'>{seccion['frase']}</p>",
                    unsafe_allow_html=True)
                if st.button("Abierta" if activa else "Abrir",
                             key=f"menu_{seccion['clave']}",
                             type="primary" if activa else "secondary",
                             disabled=activa):
                    st.session_state["seccion"] = seccion["clave"]
                    st.rerun()
        st.divider()
        disponible, _ = _estado_cacheado()
        if disponible:
            st.success("API conectada", icon="✅")
        else:
            st.warning("API no disponible: el Dashboard funciona, pero "
                       "la predicción necesita el API.", icon="⚠️")
        st.caption(f"URL del API: `{API_URL}`")
    return st.session_state["seccion"]
