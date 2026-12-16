"""Ventanas modales con los resultados de la predicción."""

from typing import Any

import pandas as pd
import streamlit as st

from services.api import formatear_fecha


@st.dialog("Resultado de la predicción")
def modal_una(resultado: dict[str, Any], contexto: str) -> None:
    """Muestra la predicción de una combinación.

    Args:
        resultado: Respuesta de ``/predict_one_row``.
        contexto: Descripción de la combinación (mes, tienda, producto).
    """
    st.metric("Ventas estimadas del mes",
              f"{resultado['item_cnt_month']:,.2f} unidades")
    st.markdown(contexto)
    st.markdown(f"**Fecha y hora:** {formatear_fecha(resultado['timestamp'])}")
    st.markdown(f"**UUID:** `{resultado['uuid']}`")
    st.caption("La predicción está recortada al rango 0-20 unidades, "
               "igual que el objetivo del modelo.")


@st.dialog("Resultados de las predicciones", width="large")
def modal_varias(resultados: list[dict[str, Any]],
                 contextos: list[dict[str, str]]) -> None:
    """Muestra la tabla de predicciones de varias combinaciones.

    Args:
        resultados: Respuesta de ``/predict_multiple_rows``.
        contextos: Par, tienda y producto de cada fila.
    """
    filas = []
    for contexto, resultado in zip(contextos, resultados):
        valor = resultado.get("item_cnt_month")
        filas.append({
            **contexto,
            "Predicción (unidades)": (None if valor is None
                                      else round(float(valor), 2)),
            "Fecha": formatear_fecha(resultado.get("timestamp")),
            "UUID": resultado.get("uuid"),
            "Error": resultado.get("error") or "",
        })
    tabla = pd.DataFrame(filas)
    st.dataframe(tabla, hide_index=True)
    con_error = int((tabla["Error"] != "").sum())
    if con_error:
        st.warning(f"{con_error} combinación(es) no se pudieron predecir; "
                   "revise la columna «Error».")
    else:
        st.success(f"{len(tabla)} predicción(es) generada(s).")
