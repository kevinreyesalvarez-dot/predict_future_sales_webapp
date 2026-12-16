"""Gráficos de Plotly del Dashboard.

Los gráficos no fijan plantilla de colores de fondo: Streamlit aplica su
tema (claro u oscuro) con ``theme="streamlit"``. Solo se usa una paleta
sobria de azules para las series.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from core.config import MESES_CORTOS, PALETAS

ETIQUETAS_METRICA: dict[str, str] = {
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (rublos)",
}


def paleta() -> dict:
    """Colores de las series según el tema activo (claro u oscuro).

    Returns:
        Diccionario con los colores ``principal``, ``secundario`` y la
        escala ``calor`` del mapa de calor.
    """
    try:
        tema = st.context.theme.type or "light"
    except AttributeError:
        tema = "light"
    return PALETAS.get(tema, PALETAS["light"])


def _formato(fig: go.Figure, alto: int = 380) -> go.Figure:
    """Aplica márgenes y tipografía comunes.

    Args:
        fig: Figura de Plotly.
        alto: Altura en píxeles.

    Returns:
        La misma figura con el formato aplicado.
    """
    fig.update_layout(height=alto, margin={"l": 10, "r": 10, "t": 40,
                                           "b": 10},
                      hoverlabel={"namelength": -1},
                      separators=".,")
    return fig


def evolucion_mensual(serie: pd.DataFrame, metrica: str) -> go.Figure:
    """Línea de la métrica por mes.

    Args:
        serie: Tabla con ``etiqueta_mes`` y la métrica.
        metrica: ``unidades`` o ``ingresos``.

    Returns:
        Figura de líneas.
    """
    fig = px.line(serie, x="etiqueta_mes", y=metrica, markers=True,
                  labels={"etiqueta_mes": "Mes",
                          metrica: ETIQUETAS_METRICA[metrica]},
                  title=f"Evolución mensual — {ETIQUETAS_METRICA[metrica]}")
    fig.update_traces(line_color=paleta()["principal"])
    fig.update_xaxes(type="category")
    return _formato(fig)


def barras_horizontales(tabla: pd.DataFrame, metrica: str, titulo: str,
                        etiqueta_eje: str) -> go.Figure:
    """Barras horizontales ordenadas de mayor a menor.

    Args:
        tabla: Tabla con ``etiqueta`` y la métrica.
        metrica: ``unidades`` o ``ingresos``.
        titulo: Título del gráfico.
        etiqueta_eje: Nombre del eje de categorías.

    Returns:
        Figura de barras.
    """
    tabla = tabla.sort_values(metrica, ascending=True)
    fig = px.bar(tabla, x=metrica, y="etiqueta", orientation="h",
                 labels={metrica: ETIQUETAS_METRICA[metrica],
                         "etiqueta": etiqueta_eje},
                 title=titulo)
    fig.update_traces(marker_color=paleta()["principal"])
    fig.update_yaxes(type="category")
    return _formato(fig, alto=max(320, 22 * len(tabla) + 90))


def mapa_calor(tabla: pd.DataFrame, metrica: str,
               filas: str) -> go.Figure:
    """Mapa de calor filas (tienda o categoría) × mes.

    Args:
        tabla: Tabla con ``etiqueta``, ``etiqueta_mes``,
            ``date_block_num`` y la métrica.
        metrica: ``unidades`` o ``ingresos``.
        filas: Nombre de las filas («Tienda» o «Categoría»).

    Returns:
        Figura de mapa de calor.
    """
    orden_meses = (tabla[["date_block_num", "etiqueta_mes"]]
                   .drop_duplicates().sort_values("date_block_num")
                   ["etiqueta_mes"].tolist())
    matriz = tabla.pivot_table(index="etiqueta", columns="etiqueta_mes",
                               values=metrica, aggfunc="sum", fill_value=0)
    matriz = matriz.reindex(columns=orden_meses)
    matriz = matriz.loc[matriz.sum(axis=1).sort_values().index]
    fig = go.Figure(go.Heatmap(
        z=matriz.to_numpy(), x=matriz.columns.tolist(),
        y=matriz.index.tolist(), colorscale=paleta()["calor"],
        colorbar={"title": ETIQUETAS_METRICA[metrica]},
        hovertemplate=(f"{filas}: %{{y}}<br>Mes: %{{x}}<br>"
                       f"{ETIQUETAS_METRICA[metrica]}: %{{z:,.0f}}"
                       "<extra></extra>"),
    ))
    fig.update_layout(title=f"{ETIQUETAS_METRICA[metrica]} por {filas.lower()}"
                            " y mes")
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category")
    return _formato(fig, alto=max(360, 18 * len(matriz) + 120))


def estacionalidad(tabla: pd.DataFrame) -> go.Figure:
    """Dos paneles: promedio de unidades e ingresos por mes del año.

    Se usan dos paneles (no doble eje Y) para no mezclar escalas.

    Args:
        tabla: Tabla de :func:`services.data.estacionalidad`.

    Returns:
        Figura con dos subgráficos.
    """
    colores = paleta()
    meses = [MESES_CORTOS[m - 1] for m in tabla["mes_anio"]]
    fig = make_subplots(rows=1, cols=2, subplot_titles=(
        "Unidades promedio por mes del año",
        "Ingresos promedio por mes del año (rublos)"))
    fig.add_trace(go.Bar(x=meses, y=tabla["unidades"],
                         marker_color=colores["principal"], name="Unidades",
                         hovertemplate="%{x}: %{y:,.0f}<extra></extra>"),
                  row=1, col=1)
    fig.add_trace(go.Bar(x=meses, y=tabla["ingresos"],
                         marker_color=colores["secundario"], name="Ingresos",
                         hovertemplate="%{x}: %{y:,.0f}<extra></extra>"),
                  row=1, col=2)
    fig.update_layout(showlegend=False,
                      title="Estacionalidad (promedio de los años "
                            "en el rango)")
    fig.update_xaxes(type="category")
    return _formato(fig).update_layout(margin_t=90)
