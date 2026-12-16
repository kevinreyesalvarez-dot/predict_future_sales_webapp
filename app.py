"""Web app de Predict Future Sales (Streamlit).

Se ejecuta con::

    streamlit run app.py

Abre en http://localhost:8501. El Dashboard funciona sin el API; la
sección de Predicción consume el API de FastAPI (por defecto en
http://127.0.0.1:8000, configurable con la variable SALES_API_URL).
"""

import streamlit as st

st.set_page_config(
    page_title="Predict Future Sales",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

from components.barra_lateral import barra_lateral  # noqa: E402
from views import dashboard, prediccion  # noqa: E402

VISTAS = {"dashboard": dashboard.mostrar, "prediccion": prediccion.mostrar}


def main() -> None:
    """Dibuja el menú lateral y la vista elegida."""
    seccion = barra_lateral()
    VISTAS[seccion]()


main()
