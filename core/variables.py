"""Metadatos de las variables de entrada del modelo.

Cada variable tiene una etiqueta en español, una descripción, la sección
del formulario donde aparece y el tipo de control:

* ``derivada``: se calcula a partir de otra variable (solo lectura) para
  garantizar la coherencia entre columnas.
* ``conteo``: entero (``number_input``).
* ``continua``: número real (``slider`` con el rango observado).
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Variable:
    """Descripción de una columna de entrada del pipeline."""

    nombre: str
    etiqueta: str
    descripcion: str
    seccion: str
    control: str
    minimo: Optional[float] = None
    maximo: Optional[float] = None
    paso: float = 1.0


SECCIONES_FORMULARIO: dict[str, str] = {
    "calendario": "📅 Calendario (derivado del mes)",
    "tienda": "🏬 Tienda",
    "producto": "📦 Producto",
    "ventas_par": "🧾 Ventas pasadas del par tienda-producto",
    "ventas_agregadas": "📈 Ventas promedio de producto, tienda y categoría",
    "precio": "💲 Precio del producto",
    "recencia": "⏱️ Recencia del par",
}

_LAG = "Ventas del par tienda-producto hace {k} mes(es), recortadas a 0-20."
_PROM = "Ventas promedio {de} hace {k} mes(es)."

VARIABLES: list[Variable] = [
    Variable("month", "Mes del año", "Mes calendario (1-12).",
             "calendario", "derivada"),
    Variable("days_in_month", "Días del mes", "Cantidad de días del mes.",
             "calendario", "derivada"),
    Variable("n_weekend_days", "Días de fin de semana",
             "Sábados y domingos del mes.", "calendario", "derivada"),
    Variable("city", "Ciudad", "Ciudad de la tienda.", "tienda",
             "derivada"),
    Variable("shop_type", "Tipo de tienda",
             "Física, en línea o evento.", "tienda", "derivada"),
    Variable("shop_age", "Antigüedad de la tienda (meses)",
             "Meses desde la primera venta de la tienda.", "tienda",
             "conteo", 0, 34),
    Variable("cat_type", "Tipo de categoría",
             "Texto antes del guion en la categoría.", "producto",
             "derivada"),
    Variable("cat_subtype", "Subtipo de categoría",
             "Plataforma o formato (texto después del guion).", "producto",
             "derivada"),
    Variable("item_age", "Antigüedad del producto (meses)",
             "Meses desde la primera venta del producto; vacío si nunca "
             "se ha vendido.", "producto", "conteo", 1, 34),
    Variable("is_new_item", "¿Producto nuevo?",
             "1 si el producto nunca se ha vendido (antigüedad vacía).",
             "producto", "derivada"),
    *[Variable(f"cnt_lag_{k}", f"Ventas del par hace {k} mes(es)",
               _LAG.format(k=k), "ventas_par", "conteo", 0, 20)
      for k in (1, 2, 3, 6, 12)],
    Variable("cnt_roll_mean_3", "Promedio del par últimos 3 meses",
             "Promedio de las ventas del par en los últimos 3 meses "
             "(los vacíos cuentan como 0).", "ventas_par", "derivada"),
    *[Variable(f"item_cnt_lag_{k}", f"Promedio del producto hace {k} mes(es)",
               _PROM.format(de="del producto por tienda", k=k),
               "ventas_agregadas", "continua", 0, 20, 0.01)
      for k in (1, 2, 3)],
    *[Variable(f"shop_cnt_lag_{k}", f"Promedio de la tienda hace {k} mes(es)",
               _PROM.format(de="por producto de la tienda", k=k),
               "ventas_agregadas", "continua", 0, 20, 0.001)
      for k in (1, 12)],
    Variable("shop_cat_cnt_lag_1", "Promedio tienda-categoría hace 1 mes",
             _PROM.format(de="por producto de la categoría en la tienda",
                          k=1),
             "ventas_agregadas", "continua", 0, 20, 0.001),
    *[Variable(f"cat_cnt_lag_{k}", f"Promedio de la categoría hace {k} "
               "mes(es)", _PROM.format(de="por tienda-producto de la "
                                       "categoría", k=k),
               "ventas_agregadas", "continua", 0, 20, 0.001)
      for k in (1, 12)],
    Variable("item_avg_price", "Precio promedio histórico (rublos)",
             "Promedio del precio de todas las ventas anteriores.",
             "precio", "continua", 0, 50_000, 1.0),
    Variable("item_last_price", "Último precio mensual (rublos)",
             "Precio promedio del último mes con ventas.", "precio",
             "continua", 0, 50_000, 1.0),
    Variable("price_delta", "Cambio del último precio vs promedio",
             "último precio / precio promedio - 1.", "precio", "derivada"),
    Variable("pair_months_since_sale", "Meses desde la última venta del par",
             "Meses desde la última venta del par; vacío si nunca se "
             "vendió.", "recencia", "conteo", 1, 34),
]

VARIABLES_POR_NOMBRE: dict[str, Variable] = {v.nombre: v for v in VARIABLES}

COLUMNAS_MODELO: list[str] = [
    "shop_id", "item_category_id", "city", "cat_type", "cat_subtype",
    "shop_type", "date_block_num", "month", "days_in_month",
    "n_weekend_days", "cnt_lag_1", "cnt_lag_2", "cnt_lag_3", "cnt_lag_6",
    "cnt_lag_12", "cnt_roll_mean_3", "item_cnt_lag_1", "item_cnt_lag_2",
    "item_cnt_lag_3", "shop_cnt_lag_1", "shop_cnt_lag_12",
    "shop_cat_cnt_lag_1", "cat_cnt_lag_1", "cat_cnt_lag_12",
    "item_avg_price", "item_last_price", "item_age",
    "pair_months_since_sale", "price_delta", "shop_age", "is_new_item",
]

LAGS_PAR: list[str] = [f"cnt_lag_{k}" for k in (1, 2, 3, 6, 12)]
