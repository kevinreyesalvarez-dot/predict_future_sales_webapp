"""Carga de datos agregados y cálculos del Dashboard.

Las funciones con ``st.cache_data`` / ``st.cache_resource`` leen los
archivos de ``data/`` una sola vez por sesión del servidor.
"""

import json
from typing import Any

import pandas as pd
import streamlit as st

from core.config import CARPETA_DATOS, INICIO_SERIE, MESES_CORTOS
from core.traducciones import traducir_categoria, traducir_tipo
from services.historia import Historia


# ----------------------------------------------------------------------
# Carga
# ----------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando datos de ventas…")
def cargar_tablas() -> dict[str, pd.DataFrame]:
    """Lee las tablas agregadas de ``data/``.

    Returns:
        Diccionario con ``pares``, ``precios``, ``productos``,
        ``categorias`` y ``tiendas``.
    """
    tablas = {
        "pares": pd.read_csv(CARPETA_DATOS / "ventas_par_mes.csv.gz"),
        "precios": pd.read_csv(CARPETA_DATOS / "precios_producto_mes.csv.gz"),
        "productos": pd.read_csv(CARPETA_DATOS / "productos.csv.gz"),
        "categorias": pd.read_csv(CARPETA_DATOS / "categorias.csv"),
        "tiendas": pd.read_csv(CARPETA_DATOS / "tiendas.csv"),
    }
    return preparar_catalogos(tablas)


@st.cache_data
def cargar_rangos() -> dict[str, Any]:
    """Lee ``data/rangos.json`` (rangos observados de precios).

    Returns:
        Diccionario con precio mínimo, máximo, mediana y último mes.
    """
    return json.loads((CARPETA_DATOS / "rangos.json").read_text("utf-8"))


@st.cache_resource(show_spinner="Preparando el historial…")
def cargar_historia() -> Historia:
    """Construye (una vez) los índices para calcular variables.

    Returns:
        Objeto :class:`Historia`.
    """
    t = cargar_tablas()
    return Historia(t["pares"], t["precios"], t["productos"],
                    t["categorias"], t["tiendas"])


@st.cache_data
def tabla_tablero() -> pd.DataFrame:
    """Ventas por mes, tienda y categoría (base del Dashboard).

    Returns:
        Tabla agregada con unidades e ingresos.
    """
    return agregar_tablero(cargar_tablas())


# ----------------------------------------------------------------------
# Funciones puras (sin Streamlit)
# ----------------------------------------------------------------------
def etiqueta_mes(mes: int) -> str:
    """Etiqueta corta de un ``date_block_num``, por ejemplo «Nov 2015».

    Args:
        mes: Número de mes desde enero de 2013.

    Returns:
        Mes abreviado y año.
    """
    periodo = pd.Period(INICIO_SERIE, freq="M") + int(mes)
    return f"{MESES_CORTOS[periodo.month - 1]} {periodo.year}"


def preparar_catalogos(tablas: dict[str, pd.DataFrame]
                       ) -> dict[str, pd.DataFrame]:
    """Agrega etiquetas en español a los catálogos.

    Args:
        tablas: Tablas leídas de ``data/``.

    Returns:
        Las mismas tablas con columnas ``etiqueta``.
    """
    cat = tablas["categorias"].copy()
    cat["nombre_es"] = cat["item_category_name"].map(traducir_categoria)
    cat["tipo_es"] = cat["cat_type"].map(traducir_tipo)
    cat["etiqueta"] = (cat["item_category_id"].astype(str) + " · "
                       + cat["nombre_es"])
    tiendas = tablas["tiendas"].copy()
    tiendas["etiqueta"] = (tiendas["shop_id"].astype(str) + " · "
                           + tiendas["shop_name"])
    productos = tablas["productos"].copy()
    productos["etiqueta"] = (productos["item_id"].astype(str) + " · "
                             + productos["item_name"].astype(str))
    return {**tablas, "categorias": cat, "tiendas": tiendas,
            "productos": productos}


def agregar_tablero(tablas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Suma unidades e ingresos por mes, tienda y categoría.

    Args:
        tablas: Tablas preparadas con :func:`preparar_catalogos`.

    Returns:
        Tabla ``date_block_num, shop_id, item_category_id, unidades,
        ingresos``.
    """
    pares = tablas["pares"].merge(
        tablas["productos"][["item_id", "item_category_id"]], on="item_id",
        how="left")
    tabla = (pares.groupby(["date_block_num", "shop_id", "item_category_id"],
                           as_index=False)
             .agg(unidades=("item_cnt_month", "sum"),
                  ingresos=("revenue", "sum")))
    return tabla


def filtrar(tabla: pd.DataFrame, tiendas: list[int], categorias: list[int],
            desde: int, hasta: int) -> pd.DataFrame:
    """Aplica los filtros del Dashboard.

    Args:
        tabla: Tabla del Dashboard (o de pares con categoría).
        tiendas: IDs de tienda (lista vacía = todas).
        categorias: IDs de categoría (lista vacía = todas).
        desde: Primer mes incluido.
        hasta: Último mes incluido.

    Returns:
        Filas que cumplen los filtros.
    """
    mascara = tabla["date_block_num"].between(desde, hasta)
    if tiendas:
        mascara &= tabla["shop_id"].isin(tiendas)
    if categorias:
        mascara &= tabla["item_category_id"].isin(categorias)
    return tabla[mascara]


def indicadores(filtrada: pd.DataFrame, total: pd.DataFrame,
                desde: int, hasta: int) -> dict[str, Any]:
    """Calcula los KPIs del Dashboard.

    Args:
        filtrada: Tabla filtrada.
        total: Tabla completa (sin filtros).
        desde: Primer mes del rango.
        hasta: Último mes del rango.

    Returns:
        Unidades, ingresos, promedio mensual, sus equivalentes totales y
        la tienda líder.
    """
    meses = hasta - desde + 1
    meses_total = total["date_block_num"].nunique()
    por_tienda = filtrada.groupby("shop_id")["unidades"].sum()
    return {
        "unidades": float(filtrada["unidades"].sum()),
        "ingresos": float(filtrada["ingresos"].sum()),
        "promedio": float(filtrada["unidades"].sum()) / meses,
        "unidades_total": float(total["unidades"].sum()),
        "ingresos_total": float(total["ingresos"].sum()),
        "promedio_total": float(total["unidades"].sum()) / meses_total,
        "tienda_top": (int(por_tienda.idxmax()) if len(por_tienda)
                       else None),
        "tienda_top_unidades": (float(por_tienda.max()) if len(por_tienda)
                                else 0.0),
    }


def productos_top(tablas: dict[str, pd.DataFrame], tiendas: list[int],
                  categorias: list[int], desde: int, hasta: int,
                  metrica: str, n: int = 10) -> pd.DataFrame:
    """Productos con más ventas según los filtros.

    Args:
        tablas: Tablas preparadas.
        tiendas: IDs de tienda (vacío = todas).
        categorias: IDs de categoría (vacío = todas).
        desde: Primer mes.
        hasta: Último mes.
        metrica: ``unidades`` o ``ingresos``.
        n: Número de productos.

    Returns:
        Tabla ``item_id, unidades, ingresos, etiqueta``.
    """
    pares = tablas["pares"]
    mascara = pares["date_block_num"].between(desde, hasta)
    if tiendas:
        mascara &= pares["shop_id"].isin(tiendas)
    if categorias:
        ids = tablas["productos"].loc[
            tablas["productos"]["item_category_id"].isin(categorias),
            "item_id"]
        mascara &= pares["item_id"].isin(ids)
    top = (pares[mascara].groupby("item_id")
           .agg(unidades=("item_cnt_month", "sum"),
                ingresos=("revenue", "sum"))
           .nlargest(n, metrica).reset_index())
    return top.merge(tablas["productos"][["item_id", "etiqueta"]],
                     on="item_id", how="left")


def estacionalidad(filtrada: pd.DataFrame) -> pd.DataFrame:
    """Promedio mensual de unidades e ingresos por mes del año.

    Args:
        filtrada: Tabla filtrada.

    Returns:
        Tabla con ``mes_anio`` (1-12), ``unidades`` e ``ingresos``.
    """
    mensual = (filtrada.groupby("date_block_num")[["unidades", "ingresos"]]
               .sum().reset_index())
    mensual["mes_anio"] = mensual["date_block_num"] % 12 + 1
    return (mensual.groupby("mes_anio")[["unidades", "ingresos"]].mean()
            .reindex(range(1, 13)).reset_index())


def pares_destacados(tablas: dict[str, pd.DataFrame], n: int = 8
                     ) -> list[tuple[int, int]]:
    """Pares tienda-producto con más ventas en el último mes.

    Sirven como valores iniciales del formulario de predicción.

    Args:
        tablas: Tablas preparadas.
        n: Número de pares.

    Returns:
        Lista de tuplas ``(shop_id, item_id)``.
    """
    pares = tablas["pares"]
    ultimo = pares[pares["date_block_num"] == pares["date_block_num"].max()]
    top = ultimo.nlargest(n, "item_cnt_month")
    return list(zip(top["shop_id"].astype(int), top["item_id"].astype(int)))
