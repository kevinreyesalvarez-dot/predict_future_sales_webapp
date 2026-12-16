"""Cálculo de las variables del modelo a partir del historial de ventas.

Reproduce exactamente la construcción de variables del Proyecto #2
(``build_monthly_matrix``), pero para una sola combinación
mes-tienda-producto, usando las tablas agregadas de ``data/``. Así el
usuario solo elige mes, tienda y producto, y el formulario se llena con
valores coherentes con el historial.
"""

import math
from typing import Any, Optional

import numpy as np
import pandas as pd

from core.config import INICIO_SERIE, LIMITE_VENTAS

LAGS_PAR = [1, 2, 3, 6, 12]
LAGS_PRODUCTO = [1, 2, 3]
LAGS_TIENDA = [1, 12]
LAGS_TIENDA_CAT = [1]
LAGS_CATEGORIA = [1, 12]


def calendario(mes: int) -> dict[str, int]:
    """Variables de calendario de un ``date_block_num``.

    Args:
        mes: Número de mes desde enero de 2013 (0 = enero 2013).

    Returns:
        ``month``, ``days_in_month`` y ``n_weekend_days``.
    """
    periodo = pd.Period(INICIO_SERIE, freq="M") + int(mes)
    dias = pd.date_range(periodo.start_time, periodo.end_time.normalize())
    return {
        "month": int(periodo.month),
        "days_in_month": int(len(dias)),
        "n_weekend_days": int((dias.dayofweek >= 5).sum()),
    }


def _nulo(valor: Any) -> Optional[float]:
    """Convierte NaN/numpy en ``None`` o en un número de Python."""
    if valor is None:
        return None
    valor = float(valor)
    return None if math.isnan(valor) else valor


class Historia:
    """Índices del historial para calcular variables con rapidez."""

    def __init__(self, pares: pd.DataFrame, precios: pd.DataFrame,
                 productos: pd.DataFrame, categorias: pd.DataFrame,
                 tiendas: pd.DataFrame) -> None:
        """Prepara los índices a partir de las tablas agregadas.

        Args:
            pares: Ventas mensuales por tienda-producto.
            precios: Suma y número de precios por producto-mes.
            productos: Catálogo de productos.
            categorias: Catálogo de categorías.
            tiendas: Catálogo de tiendas.
        """
        self.cat_de_producto = productos.set_index("item_id")[
            "item_category_id"]
        self.categorias = categorias.set_index("item_category_id")
        self.tiendas = tiendas.set_index("shop_id")

        p = pares[["date_block_num", "shop_id", "item_id",
                   "item_cnt_month"]].copy()
        p["clip"] = p["item_cnt_month"].clip(*LIMITE_VENTAS)
        p["item_category_id"] = p["item_id"].map(self.cat_de_producto)

        self.par = p.set_index(["shop_id", "item_id", "date_block_num"])[
            ["clip", "item_cnt_month"]].sort_index()
        self.n_tiendas = p.groupby("date_block_num")["shop_id"].nunique()
        self.n_productos = p.groupby("date_block_num")["item_id"].nunique()
        self.suma_producto = p.groupby(["date_block_num", "item_id"])[
            "clip"].sum()
        self.suma_tienda = p.groupby(["date_block_num", "shop_id"])[
            "clip"].sum()
        self.suma_tienda_cat = p.groupby(
            ["date_block_num", "shop_id", "item_category_id"])["clip"].sum()
        self.suma_cat = p.groupby(["date_block_num", "item_category_id"])[
            "clip"].sum()
        self.n_productos_cat = p.groupby(
            ["date_block_num", "item_category_id"])["item_id"].nunique()
        self.primer_mes_tienda = p.groupby("shop_id")["date_block_num"].min()

        pr = precios.set_index(["item_id", "date_block_num"]).sort_index()
        self.precios = pr
        self.primer_mes_producto = precios.groupby("item_id")[
            "date_block_num"].min()

    # ------------------------------------------------------------------
    def _activa(self, mes: int, tienda: int) -> bool:
        """La tienda tuvo ventas en el mes."""
        return (mes, tienda) in self.suma_tienda.index

    def _vendido(self, mes: int, producto: int) -> bool:
        """El producto tuvo ventas en alguna tienda en el mes."""
        return (mes, producto) in self.suma_producto.index

    def _lags_par(self, mes: int, tienda: int, producto: int,
                  serie: pd.DataFrame) -> dict[str, Optional[float]]:
        """Lags del par: NaN si el par no estaba en la malla del mes."""
        salida = {}
        for k in LAGS_PAR:
            m = mes - k
            if m >= 0 and self._activa(m, tienda) and self._vendido(
                    m, producto):
                valor = serie["clip"].get(m, 0.0) if serie is not None else 0
                salida[f"cnt_lag_{k}"] = float(valor)
            else:
                salida[f"cnt_lag_{k}"] = None
        tres = [salida[f"cnt_lag_{k}"] or 0.0 for k in (1, 2, 3)]
        salida["cnt_roll_mean_3"] = float(np.mean(tres))
        return salida

    def _lags_agregados(self, mes: int, tienda: int, producto: int,
                        categoria: Optional[int]) -> dict[str, Any]:
        """Lags de producto, tienda, tienda-categoría y categoría."""
        salida: dict[str, Any] = {}
        for k in LAGS_PRODUCTO:
            m = mes - k
            valor = None
            if self._vendido(m, producto):
                valor = (self.suma_producto[(m, producto)]
                         / self.n_tiendas[m])
            salida[f"item_cnt_lag_{k}"] = _nulo(valor)
        for k in LAGS_TIENDA:
            m = mes - k
            valor = None
            if self._activa(m, tienda):
                valor = self.suma_tienda[(m, tienda)] / self.n_productos[m]
            salida[f"shop_cnt_lag_{k}"] = _nulo(valor)
        for k in LAGS_TIENDA_CAT:
            m = mes - k
            valor = None
            if (self._activa(m, tienda)
                    and (m, categoria) in self.n_productos_cat.index):
                valor = (self.suma_tienda_cat.get((m, tienda, categoria), 0.0)
                         / self.n_productos_cat[(m, categoria)])
            salida[f"shop_cat_cnt_lag_{k}"] = _nulo(valor)
        for k in LAGS_CATEGORIA:
            m = mes - k
            valor = None
            if (m, categoria) in self.n_productos_cat.index:
                valor = (self.suma_cat[(m, categoria)]
                         / (self.n_tiendas[m]
                            * self.n_productos_cat[(m, categoria)]))
            salida[f"cat_cnt_lag_{k}"] = _nulo(valor)
        return salida

    def _precios(self, mes: int, producto: int) -> dict[str, Any]:
        """Precio promedio histórico, último precio y antigüedad."""
        promedio = ultimo = edad = None
        try:
            pr = self.precios.loc[producto]
        except KeyError:
            pr = None
        if pr is not None:
            antes = pr[pr.index < mes]
            if len(antes):
                promedio = antes["price_sum"].sum() / antes["price_n"].sum()
                fila = antes.iloc[-1]
                ultimo = fila["price_sum"] / fila["price_n"]
            edad = mes - int(self.primer_mes_producto[producto])
            edad = edad if edad > 0 else None
        delta = (ultimo / promedio - 1) if promedio and ultimo else None
        return {
            "item_avg_price": _nulo(promedio),
            "item_last_price": _nulo(ultimo),
            "price_delta": _nulo(delta),
            "item_age": _nulo(edad),
            "is_new_item": int(edad is None),
        }

    # ------------------------------------------------------------------
    def calcular(self, mes: int, tienda: int,
                 producto: int) -> dict[str, Any]:
        """Calcula las 31 columnas del modelo para una combinación.

        Args:
            mes: ``date_block_num`` a predecir.
            tienda: ``shop_id``.
            producto: ``item_id``.

        Returns:
            Diccionario columna → valor (``None`` si no hay dato).
        """
        categoria = self.cat_de_producto.get(producto)
        categoria = int(categoria) if categoria is not None else None
        info_cat = (self.categorias.loc[categoria]
                    if categoria in self.categorias.index else None)
        info_tienda = (self.tiendas.loc[tienda]
                       if tienda in self.tiendas.index else None)
        try:
            serie = self.par.loc[(tienda, producto)]
        except KeyError:
            serie = None

        fila: dict[str, Any] = {
            "item_id": int(producto),
            "shop_id": int(tienda),
            "item_category_id": categoria,
            "city": None if info_tienda is None else info_tienda["city"],
            "shop_type": (None if info_tienda is None
                          else info_tienda["shop_type"]),
            "cat_type": None if info_cat is None else info_cat["cat_type"],
            "cat_subtype": (None if info_cat is None
                            or pd.isna(info_cat["cat_subtype"])
                            else info_cat["cat_subtype"]),
            "date_block_num": int(mes),
            **calendario(mes),
        }
        fila.update(self._lags_par(mes, tienda, producto, serie))
        fila.update(self._lags_agregados(mes, tienda, producto, categoria))
        fila.update(self._precios(mes, producto))

        ultima = None
        if serie is not None:
            ventas = serie[(serie["item_cnt_month"] > 0)
                           & (serie.index < mes)]
            if len(ventas):
                ultima = mes - int(ventas.index.max())
        fila["pair_months_since_sale"] = _nulo(ultima)
        primer = self.primer_mes_tienda.get(tienda)
        fila["shop_age"] = _nulo(None if primer is None else mes - primer)
        return fila

    def rangos(self) -> dict[str, float]:
        """Máximos observados de los promedios (rango de los sliders).

        Returns:
            Diccionario prefijo → máximo observado.
        """
        prod = (self.suma_producto
                / self.n_tiendas.reindex(
                    self.suma_producto.index.get_level_values(0)).to_numpy())
        tienda = (self.suma_tienda
                  / self.n_productos.reindex(
                      self.suma_tienda.index.get_level_values(0)).to_numpy())
        idx = self.suma_tienda_cat.index.droplevel(1)
        tienda_cat = (self.suma_tienda_cat
                      / self.n_productos_cat.reindex(idx).to_numpy())
        cat = (self.suma_cat
               / (self.n_tiendas.reindex(
                   self.suma_cat.index.get_level_values(0)).to_numpy()
                  * self.n_productos_cat.reindex(
                      self.suma_cat.index).to_numpy()))
        return {
            "item_cnt": float(prod.max()),
            "shop_cnt": float(tienda.max()),
            "shop_cat_cnt": float(tienda_cat.max()),
            "cat_cnt": float(cat.max()),
        }
