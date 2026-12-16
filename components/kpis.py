"""Tarjetas de indicadores (KPIs) del Dashboard."""

from typing import Any, Optional

import streamlit as st


def numero(valor: float, decimales: int = 0) -> str:
    """Formatea un número con separador de miles.

    Args:
        valor: Número a formatear.
        decimales: Cantidad de decimales.

    Returns:
        Texto como ``1,234,567``.
    """
    return f"{valor:,.{decimales}f}"


def _porcentaje(parte: float, total: float) -> Optional[str]:
    """Porcentaje de ``parte`` sobre ``total`` como texto."""
    if not total:
        return None
    return f"{parte / total:.1%} del total"


def _participacion(parte: float, total: float) -> Optional[str]:
    """Porcentaje de ``parte`` sobre lo filtrado, como texto."""
    if not total:
        return None
    return f"{parte / total:.1%} de lo filtrado"


def _variacion(valor: float, referencia: float) -> Optional[str]:
    """Variación porcentual contra una referencia, como texto."""
    if not referencia:
        return None
    return f"{valor / referencia - 1:+.1%} vs total"


def mostrar_kpis(kpi: dict[str, Any], hay_filtros: bool,
                 nombre_tienda: str, nombre_producto: str,
                 unidades_producto: float) -> None:
    """Dibuja la fila de KPIs.

    Cuando hay filtros, cada KPI muestra su relación con el total.

    Args:
        kpi: Resultado de :func:`services.data.indicadores`.
        hay_filtros: Si el usuario aplicó algún filtro.
        nombre_tienda: Etiqueta de la tienda con más unidades.
        nombre_producto: Etiqueta del producto con más unidades.
        unidades_producto: Unidades del producto líder.
    """
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Unidades vendidas", numero(kpi["unidades"]),
              _porcentaje(kpi["unidades"], kpi["unidades_total"])
              if hay_filtros else None, delta_color="off")
    c2.metric("Ingresos (rublos)", numero(kpi["ingresos"]),
              _porcentaje(kpi["ingresos"], kpi["ingresos_total"])
              if hay_filtros else None, delta_color="off")
    c3.metric("Ventas mensuales promedio", numero(kpi["promedio"]),
              _variacion(kpi["promedio"], kpi["promedio_total"])
              if hay_filtros else None, delta_color="normal")
    c4.metric("Tienda con más ventas", nombre_tienda.split(" · ")[0],
              _participacion(kpi["tienda_top_unidades"], kpi["unidades"]),
              delta_color="off", help=nombre_tienda)
    c5.metric("Producto con más ventas", nombre_producto.split(" · ")[0],
              _participacion(unidades_producto, kpi["unidades"]),
              delta_color="off", help=nombre_producto)
    st.caption(f"🏬 Tienda líder: **{nombre_tienda}** · 📦 Producto líder: "
               f"**{nombre_producto}**")
