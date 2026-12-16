"""Vista del Dashboard de ventas históricas."""

import pandas as pd
import streamlit as st

from components import graficos
from components.kpis import mostrar_kpis
from services.data import (
    cargar_tablas, estacionalidad, etiqueta_mes, filtrar, indicadores,
    productos_top, tabla_tablero,
)

MAX_FILAS_CALOR = 30
MAX_CATEGORIAS = 25


def _filtros(tablas: dict[str, pd.DataFrame], meses: list[int]
             ) -> tuple[list[int], list[int], int, int, str]:
    """Dibuja los filtros horizontales y devuelve la selección.

    Args:
        tablas: Tablas preparadas.
        meses: Meses disponibles.

    Returns:
        Tiendas, categorías, mes inicial, mes final y métrica.
    """
    tiendas = tablas["tiendas"].sort_values("shop_id")
    categorias = tablas["categorias"].sort_values("item_category_id")
    c1, c2, c3, c4 = st.columns([3, 3, 4, 2])
    sel_tiendas = c1.multiselect(
        "Tienda", tiendas["shop_id"].tolist(),
        format_func=dict(zip(tiendas["shop_id"], tiendas["etiqueta"])).get,
        placeholder="Todas las tiendas")
    sel_categorias = c2.multiselect(
        "Categoría", categorias["item_category_id"].tolist(),
        format_func=dict(zip(categorias["item_category_id"],
                             categorias["etiqueta"])).get,
        placeholder="Todas las categorías")
    desde, hasta = c3.select_slider(
        "Rango de fechas (año / mes)", options=meses,
        value=(meses[0], meses[-1]), format_func=etiqueta_mes)
    metrica = c4.radio("Métrica de los gráficos", ["unidades", "ingresos"],
                       format_func=str.capitalize, horizontal=True)
    return sel_tiendas, sel_categorias, desde, hasta, metrica


def mostrar() -> None:
    """Dibuja el Dashboard completo."""
    st.title("📊 Dashboard de ventas")
    st.caption("Ventas históricas limpias de 1C Company (enero 2013 – "
               "octubre 2015). No necesita el API.")
    tablas = cargar_tablas()
    base = tabla_tablero()
    meses = sorted(base["date_block_num"].unique().tolist())
    tiendas, categorias, desde, hasta, metrica = _filtros(tablas, meses)
    hay_filtros = bool(tiendas or categorias
                       or (desde, hasta) != (meses[0], meses[-1]))

    datos = filtrar(base, tiendas, categorias, desde, hasta)
    if datos.empty:
        st.info("No hay ventas con los filtros elegidos.")
        return
    nombres_tienda = dict(zip(tablas["tiendas"]["shop_id"],
                              tablas["tiendas"]["etiqueta"]))
    nombres_cat = dict(zip(tablas["categorias"]["item_category_id"],
                           tablas["categorias"]["etiqueta"]))
    kpi = indicadores(datos, base, desde, hasta)
    top = productos_top(tablas, tiendas, categorias, desde, hasta, metrica)
    top_unidades = productos_top(tablas, tiendas, categorias, desde, hasta,
                                 "unidades", n=1)
    mostrar_kpis(kpi, hay_filtros,
                 nombres_tienda.get(kpi["tienda_top"], "—"),
                 top_unidades["etiqueta"].iloc[0] if len(top_unidades)
                 else "—",
                 float(top_unidades["unidades"].iloc[0])
                 if len(top_unidades) else 0.0)

    serie = (datos.groupby("date_block_num")[["unidades", "ingresos"]].sum()
             .reset_index())
    serie["etiqueta_mes"] = serie["date_block_num"].map(etiqueta_mes)
    st.plotly_chart(graficos.evolucion_mensual(serie, metrica),
                    theme="streamlit", width="stretch")

    por_tienda = (datos.groupby("shop_id")[["unidades", "ingresos"]].sum()
                  .reset_index())
    por_tienda["etiqueta"] = por_tienda["shop_id"].map(nombres_tienda)
    st.plotly_chart(graficos.barras_horizontales(
        por_tienda, metrica, "Ventas por tienda", "Tienda"),
        theme="streamlit", width="stretch")

    por_cat = (datos.groupby("item_category_id")[["unidades", "ingresos"]]
               .sum().reset_index().nlargest(MAX_CATEGORIAS, metrica))
    por_cat["etiqueta"] = por_cat["item_category_id"].map(nombres_cat)
    st.plotly_chart(graficos.barras_horizontales(
        por_cat, metrica,
        f"Ventas por categoría (top {MAX_CATEGORIAS})", "Categoría"),
        theme="streamlit", width="stretch")
    st.plotly_chart(graficos.barras_horizontales(
        top, metrica, "Top 10 productos", "Producto"),
        theme="streamlit", width="stretch")

    filas = st.radio("Filas del mapa de calor", ["Tienda", "Categoría"],
                     horizontal=True)
    clave, nombres = (("shop_id", nombres_tienda) if filas == "Tienda"
                      else ("item_category_id", nombres_cat))
    calor = (datos.groupby([clave, "date_block_num"])[metrica].sum()
             .reset_index())
    principales = (calor.groupby(clave)[metrica].sum()
                   .nlargest(MAX_FILAS_CALOR).index)
    calor = calor[calor[clave].isin(principales)]
    calor["etiqueta"] = calor[clave].map(nombres)
    calor["etiqueta_mes"] = calor["date_block_num"].map(etiqueta_mes)
    st.plotly_chart(graficos.mapa_calor(calor, metrica, filas),
                    theme="streamlit", width="stretch")
    if len(principales) == MAX_FILAS_CALOR:
        st.caption(f"Se muestran las {MAX_FILAS_CALOR} filas con más ventas.")

    st.plotly_chart(graficos.estacionalidad(estacionalidad(datos)),
                    theme="streamlit", width="stretch")

    with st.expander("📋 Ver datos filtrados"):
        tabla = datos.assign(
            Mes=datos["date_block_num"].map(etiqueta_mes),
            Tienda=datos["shop_id"].map(nombres_tienda),
            Categoría=datos["item_category_id"].map(nombres_cat),
        ).rename(columns={"unidades": "Unidades", "ingresos": "Ingresos",
                          "date_block_num": "N.º de mes"})
        tabla = tabla.sort_values(["N.º de mes", "Unidades"],
                                  ascending=[True, False])
        st.dataframe(
            tabla[["N.º de mes", "Mes", "Tienda", "Categoría", "Unidades",
                   "Ingresos"]],
            hide_index=True,
            column_config={
                "Ingresos": st.column_config.NumberColumn(format="localized"),
                "Unidades": st.column_config.NumberColumn(format="localized"),
            })
        st.caption(f"{len(tabla):,} filas (mes × tienda × categoría).")
