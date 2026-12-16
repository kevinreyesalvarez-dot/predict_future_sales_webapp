"""Controles del formulario de predicción.

Reglas de los controles:

* Variables continuas → ``slider`` con el rango observado (una
  combinación) o ``number_input`` (varias combinaciones).
* Conteos discretos → ``number_input``.
* Identificadores y categorías → ``selectbox`` con búsqueda que muestra
  el nombre y envía el ID.
* «No disponible» → el valor se envía como ``null`` y el pipeline lo
  imputa igual que en el entrenamiento.
"""

from typing import Any, Optional

import pandas as pd
import streamlit as st

from core.config import (
    MES_PREDICCION, PRIMER_MES_PREDICCION, TIPOS_TIENDA_ES,
)
from core.traducciones import traducir_tipo
from core.variables import Variable
from services.data import etiqueta_mes

MESES_PREDICCION: list[int] = list(range(PRIMER_MES_PREDICCION,
                                         MES_PREDICCION + 1))


def etiqueta_mes_prediccion(mes: int) -> str:
    """Etiqueta del selector de mes, por ejemplo «Nov 2015 (mes 34)»."""
    return f"{etiqueta_mes(mes)} (mes {mes})"


def selector_combinacion(tablas: dict[str, pd.DataFrame], prefijo: str,
                         tienda_def: int, producto_def: int,
                         compacto: bool = False,
                         contenedores: Optional[list] = None
                         ) -> tuple[int, int, int, int]:
    """Selectores de mes, tienda, categoría y producto.

    El producto se elige dentro de la categoría seleccionada, así la
    categoría enviada al modelo siempre coincide con la del producto.

    Args:
        tablas: Tablas preparadas.
        prefijo: Prefijo único de las llaves de los widgets.
        tienda_def: Tienda inicial.
        producto_def: Producto inicial.
        compacto: Oculta las etiquetas (vista de varias combinaciones).
        contenedores: Cuatro columnas donde dibujar los selectores; si
            no se indican, se dibujan uno debajo del otro.

    Returns:
        Tupla ``(mes, tienda, categoria, producto)``.
    """
    c_mes, c_tienda, c_cat, c_prod = contenedores or [st] * 4
    visibilidad = "collapsed" if compacto else "visible"
    tiendas = tablas["tiendas"].sort_values("shop_id")
    categorias = tablas["categorias"].sort_values("item_category_id")
    productos = tablas["productos"]
    ids_tienda = tiendas["shop_id"].tolist()
    ids_cat = categorias["item_category_id"].tolist()
    nombre_tienda = dict(zip(tiendas["shop_id"], tiendas["etiqueta"]))
    nombre_cat = dict(zip(categorias["item_category_id"],
                          categorias["etiqueta"]))
    cat_def = productos.loc[productos["item_id"] == producto_def,
                            "item_category_id"]
    cat_def = int(cat_def.iloc[0]) if len(cat_def) else ids_cat[0]

    mes = c_mes.selectbox(
        "Mes a predecir", MESES_PREDICCION,
        index=len(MESES_PREDICCION) - 1,
        format_func=etiqueta_mes_prediccion, key=f"{prefijo}_mes",
        label_visibility=visibilidad,
        help="date_block_num: meses desde enero de 2013.")
    tienda = c_tienda.selectbox(
        "Tienda", ids_tienda,
        index=ids_tienda.index(tienda_def) if tienda_def in ids_tienda else 0,
        format_func=nombre_tienda.get, key=f"{prefijo}_tienda",
        label_visibility=visibilidad, help="shop_id (se envía el ID).")
    categoria = c_cat.selectbox(
        "Categoría", ids_cat, index=ids_cat.index(cat_def),
        format_func=nombre_cat.get, key=f"{prefijo}_categoria",
        label_visibility=visibilidad,
        help="item_category_id; filtra la lista de productos.")
    en_cat = productos[productos["item_category_id"] == categoria]
    ids_prod = en_cat["item_id"].tolist()
    nombre_prod = dict(zip(en_cat["item_id"], en_cat["etiqueta"]))
    producto = c_prod.selectbox(
        "Producto", ids_prod,
        index=ids_prod.index(producto_def) if producto_def in ids_prod else 0,
        format_func=nombre_prod.get, key=f"{prefijo}_producto_{categoria}",
        label_visibility=visibilidad,
        help="item_id (informativo para el log del API).")
    return int(mes), int(tienda), int(categoria), int(producto)


def valor_tipico(var: Variable, mes: int, rangos: dict[str, Any]) -> float:
    """Valor inicial cuando el historial no tiene dato (mediana/moda).

    Args:
        var: Variable.
        mes: Mes a predecir.
        rangos: Rangos observados (``data/rangos.json``).

    Returns:
        Valor típico para iniciar el control.
    """
    if var.nombre in ("item_avg_price", "item_last_price"):
        return float(rangos.get("precio_mediana", 399.0))
    if var.nombre == "shop_age":
        return float(mes)
    if var.nombre in ("item_age", "pair_months_since_sale"):
        return 1.0
    return 0.0


def limites(var: Variable, mes: int, rangos: dict[str, Any],
            valor: float) -> tuple[float, float]:
    """Rango del control según la variable y el mes elegido.

    Args:
        var: Variable.
        mes: Mes a predecir.
        rangos: Rangos observados.
        valor: Valor inicial (el rango se amplía para incluirlo).

    Returns:
        Tupla ``(minimo, maximo)``.
    """
    minimo, maximo = float(var.minimo or 0), float(var.maximo or 0)
    if var.nombre in ("item_age", "pair_months_since_sale", "shop_age"):
        maximo = float(max(mes, 1))
    elif var.nombre in ("item_avg_price", "item_last_price"):
        maximo = float(rangos.get("precio_max", maximo))
    elif var.seccion == "ventas_agregadas":
        prefijo = var.nombre.rsplit("_lag_", 1)[0]
        maximo = float(rangos.get(prefijo, maximo))
    return minimo, max(maximo, valor, minimo + var.paso)


def control_editable(var: Variable, valor: Optional[float], mes: int,
                     rangos: dict[str, Any], llave: str) -> Optional[float]:
    """Control de una variable editable con la opción «No disponible».

    Args:
        var: Variable.
        valor: Valor calculado del historial (``None`` = sin dato).
        mes: Mes a predecir.
        rangos: Rangos observados.
        llave: Llave única del widget.

    Returns:
        Valor elegido o ``None`` si se marcó «No disponible».
    """
    col_control, col_nulo = st.columns([5, 1.4],
                                       vertical_alignment="bottom")
    nulo = col_nulo.checkbox("No disponible", value=valor is None,
                             key=f"{llave}_na",
                             help="Envía null; el pipeline lo imputa.")
    inicial = valor if valor is not None else valor_tipico(var, mes, rangos)
    minimo, maximo = limites(var, mes, rangos, inicial)
    inicial = min(max(inicial, minimo), maximo)
    if var.control == "conteo":
        elegido = col_control.number_input(
            var.etiqueta, min_value=int(minimo), max_value=int(maximo),
            value=int(round(inicial)), step=1, disabled=nulo,
            help=f"{var.descripcion} (columna `{var.nombre}`)", key=llave)
    else:
        elegido = col_control.slider(
            var.etiqueta, min_value=float(minimo), max_value=float(maximo),
            value=float(inicial), step=float(var.paso), disabled=nulo,
            help=f"{var.descripcion} (columna `{var.nombre}`)", key=llave)
    return None if nulo else float(elegido)


def celda_editable(var: Variable, valor: Optional[float], mes: int,
                   rangos: dict[str, Any], llave: str) -> Optional[float]:
    """Celda numérica de la matriz de varias combinaciones.

    Vacía = «No disponible» (se envía null).

    Args:
        var: Variable.
        valor: Valor calculado del historial.
        mes: Mes a predecir.
        rangos: Rangos observados.
        llave: Llave única del widget.

    Returns:
        Valor elegido o ``None``.
    """
    minimo, maximo = limites(var, mes, rangos, valor or 0.0)
    if var.control == "conteo":
        inicial = None if valor is None else int(round(min(max(
            valor, minimo), maximo)))
        elegido = st.number_input(
            var.etiqueta, min_value=int(minimo), max_value=int(maximo),
            value=inicial, step=1, placeholder="No disponible",
            label_visibility="collapsed", key=llave)
    else:
        elegido = st.number_input(
            var.etiqueta, min_value=float(minimo), max_value=float(maximo),
            value=None if valor is None else float(valor),
            step=float(var.paso), format="%.3f",
            placeholder="No disponible", label_visibility="collapsed",
            key=llave)
    return None if elegido is None else float(elegido)


def texto_derivada(nombre: str, valor: Any) -> str:
    """Texto legible de una variable derivada.

    Args:
        nombre: Columna.
        valor: Valor calculado.

    Returns:
        Texto para mostrar.
    """
    if valor is None:
        return "No disponible"
    if nombre == "shop_type":
        return TIPOS_TIENDA_ES.get(valor, valor)
    if nombre == "cat_type":
        return f"{traducir_tipo(valor)} ({valor})"
    if nombre == "is_new_item":
        return "Sí" if valor else "No"
    if nombre == "price_delta":
        return f"{valor:+.1%}"
    if isinstance(valor, float):
        return f"{valor:,.3f}".rstrip("0").rstrip(".")
    return str(valor)


def control_derivada(var: Variable, valor: Any, llave: str,
                     compacto: bool = False) -> None:
    """Muestra una variable derivada (solo lectura).

    Args:
        var: Variable.
        valor: Valor calculado.
        llave: Prefijo de la llave del widget.
        compacto: Oculta la etiqueta.
    """
    texto = texto_derivada(var.nombre, valor)
    st.text_input(var.etiqueta, value=texto, disabled=True,
                  key=f"{llave}_{texto}",
                  label_visibility="collapsed" if compacto else "visible",
                  help=f"{var.descripcion} Se calcula automáticamente "
                       f"(columna `{var.nombre}`).")
