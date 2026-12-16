"""Validaciones de coherencia entre columnas (las hace la web app).

El API no valida la coherencia entre columnas: solo revisa tipos. Por
eso, antes de enviar una fila, la web app recalcula las variables
derivadas y verifica que los valores tengan sentido entre sí.
"""

from typing import Any, Optional

import numpy as np

from core.config import LIMITE_VENTAS
from core.variables import LAGS_PAR, VARIABLES_POR_NOMBRE
from services.historia import calendario

LAGS_AGREGADOS = [n for n, v in VARIABLES_POR_NOMBRE.items()
                  if v.seccion == "ventas_agregadas"]


def completar_derivadas(fila: dict[str, Any]) -> dict[str, Any]:
    """Recalcula las variables derivadas a partir de las editables.

    Args:
        fila: Fila con las variables editables.

    Returns:
        Copia de la fila con calendario, promedio móvil, cambio de
        precio y bandera de producto nuevo actualizados.
    """
    fila = dict(fila)
    fila.update(calendario(fila["date_block_num"]))
    tres = [fila.get(f"cnt_lag_{k}") or 0.0 for k in (1, 2, 3)]
    fila["cnt_roll_mean_3"] = float(np.mean(tres))
    promedio, ultimo = fila.get("item_avg_price"), fila.get("item_last_price")
    fila["price_delta"] = (ultimo / promedio - 1
                           if promedio and ultimo else None)
    fila["is_new_item"] = int(fila.get("item_age") is None)
    return fila


def _positivo(valor: Optional[float]) -> bool:
    """Indica si un valor opcional es mayor que cero."""
    return valor is not None and valor > 0


def validar(fila: dict[str, Any]) -> list[str]:
    """Revisa la coherencia de una fila antes de enviarla al API.

    Args:
        fila: Fila completa (con derivadas recalculadas).

    Returns:
        Lista de problemas encontrados (vacía si la fila es coherente).
    """
    errores: list[str] = []
    mes = fila["date_block_num"]
    bajo, alto = LIMITE_VENTAS
    for col in LAGS_PAR + LAGS_AGREGADOS:
        valor = fila.get(col)
        if valor is not None and not bajo <= valor <= alto:
            errores.append(f"«{VARIABLES_POR_NOMBRE[col].etiqueta}» debe "
                           f"estar entre {bajo} y {alto}.")
    for col in ("item_avg_price", "item_last_price"):
        valor = fila.get(col)
        if valor is not None and valor <= 0:
            errores.append(f"«{VARIABLES_POR_NOMBRE[col].etiqueta}» debe "
                           "ser mayor que 0.")

    edad = fila.get("item_age")
    recencia = fila.get("pair_months_since_sale")
    if edad is None:
        historicos = (LAGS_PAR + LAGS_AGREGADOS[:3]
                      + ["item_avg_price", "item_last_price"])
        if any(_positivo(fila.get(c)) for c in historicos):
            errores.append("Un producto sin ventas previas (antigüedad "
                           "«No disponible») no puede tener ventas ni "
                           "precios históricos.")
        if recencia is not None:
            errores.append("Un producto sin ventas previas no puede tener "
                           "«Meses desde la última venta del par».")
    elif not 1 <= edad <= mes:
        errores.append(f"La antigüedad del producto debe estar entre 1 y "
                       f"{mes} meses para el mes elegido.")
    if recencia is not None:
        if not 1 <= recencia <= mes:
            errores.append("«Meses desde la última venta del par» debe "
                           f"estar entre 1 y {mes}.")
        if edad is not None and recencia > edad:
            errores.append("El par no puede haberse vendido antes de la "
                           "primera venta del producto (recencia mayor "
                           "que la antigüedad).")
    for k in (1, 2, 3, 6, 12):
        if _positivo(fila.get(f"cnt_lag_{k}")):
            if recencia is None or recencia > k:
                errores.append(f"Hubo ventas del par hace {k} mes(es), "
                               "así que «Meses desde la última venta del "
                               f"par» debe ser {k} o menos.")
            break
    tienda = fila.get("shop_age")
    if tienda is not None and not 0 <= tienda <= mes:
        errores.append(f"La antigüedad de la tienda debe estar entre 0 y "
                       f"{mes} meses.")
    if fila.get("shop_id") is None or fila.get("item_id") is None:
        errores.append("Debe elegir una tienda y un producto.")
    return errores
