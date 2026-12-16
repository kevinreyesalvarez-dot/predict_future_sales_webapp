"""Vista de Predicción: una combinación o varias combinaciones.

Decisión de diseño: el usuario elige mes, tienda y producto, y la web app
calcula automáticamente las 31 columnas del modelo con el historial de
ventas (igual que el Proyecto #2). Las variables que dependen solo de la
tienda, la categoría o el mes se muestran como solo lectura para que la
fila sea coherente; el resto se puede editar para simular escenarios.
"""

from typing import Any, Optional

import streamlit as st

from components import formulario
from components.modales import modal_una, modal_varias
from core.config import MAX_PARES
from core.variables import SECCIONES_FORMULARIO, VARIABLES, Variable
from services import api
from services.data import (
    cargar_historia, cargar_rangos, cargar_tablas, pares_destacados,
)
from services.validacion import completar_derivadas, validar


def _variables_de(seccion: str) -> list[Variable]:
    """Variables de una sección del formulario."""
    return [v for v in VARIABLES if v.seccion == seccion]


def _rangos(historia: Any) -> dict[str, Any]:
    """Une los rangos de precios con los máximos de los promedios."""
    return {**cargar_rangos(), **historia.rangos()}


def _contexto(tablas: dict, fila: dict[str, Any]) -> dict[str, str]:
    """Nombres legibles de la tienda y el producto de una fila."""
    tiendas = dict(zip(tablas["tiendas"]["shop_id"],
                       tablas["tiendas"]["etiqueta"]))
    productos = dict(zip(tablas["productos"]["item_id"],
                         tablas["productos"]["etiqueta"]))
    return {
        "Mes": formulario.etiqueta_mes_prediccion(fila["date_block_num"]),
        "Tienda": tiendas.get(fila["shop_id"], str(fila["shop_id"])),
        "Producto": productos.get(fila["item_id"], str(fila["item_id"])),
    }


def _aviso_tienda(calculada: dict[str, Any], prefijo: str = "") -> None:
    """Avisa si la tienda aún no tenía ventas en el mes elegido."""
    edad = calculada.get("shop_age")
    if edad is not None and edad < 0:
        st.warning(f"{prefijo}La tienda {calculada['shop_id']} empezó a "
                   f"vender {int(-edad)} mes(es) después del mes elegido; "
                   "su antigüedad se ajusta a 0.", icon="⚠️")


def _mostrar_errores(errores: list[str], titulo: str) -> None:
    """Muestra los problemas de coherencia encontrados."""
    st.error(f"{titulo}\n\n" + "\n".join(f"- {e}" for e in errores))


# ----------------------------------------------------------------------
# Una combinación
# ----------------------------------------------------------------------
def _una_combinacion() -> None:
    """Formulario de una combinación con controles por sección."""
    tablas, historia = cargar_tablas(), cargar_historia()
    rangos = _rangos(historia)
    tienda_def, producto_def = pares_destacados(tablas, 1)[0]

    st.markdown("##### 1. Elija la combinación")
    mes, tienda, _, producto = formulario.selector_combinacion(
        tablas, "una", tienda_def, producto_def,
        contenedores=st.columns([2, 3, 3, 4]))
    calculada = historia.calcular(mes, tienda, producto)
    combo = f"{mes}_{tienda}_{producto}"
    _aviso_tienda(calculada)

    st.markdown("##### 2. Revise o ajuste las variables")
    st.caption("Valores calculados con el historial de ventas. Marque "
               "«No disponible» para enviar null (el pipeline lo imputa).")
    elegida: dict[str, Any] = {
        c: calculada[c] for c in ("item_id", "shop_id", "item_category_id",
                                  "city", "shop_type", "cat_type",
                                  "cat_subtype", "date_block_num")
    }
    for seccion, titulo in SECCIONES_FORMULARIO.items():
        with st.expander(titulo, expanded=seccion == "ventas_par"):
            for var in _variables_de(seccion):
                if var.control == "derivada":
                    continue
                elegida[var.nombre] = formulario.control_editable(
                    var, calculada[var.nombre], mes, rangos,
                    f"una_{var.nombre}_{combo}")
            fila_actual = completar_derivadas({**calculada, **elegida})
            for var in _variables_de(seccion):
                if var.control == "derivada":
                    formulario.control_derivada(
                        var, fila_actual[var.nombre],
                        f"una_{var.nombre}_{combo}")

    fila = completar_derivadas({**calculada, **elegida})
    with st.expander("🔎 Ver JSON que se enviará al API"):
        st.json(api.limpiar_fila(fila))

    if st.button("Predecir", type="primary", icon="🔮"):
        errores = validar(fila)
        if errores:
            _mostrar_errores(errores, "Corrija estos datos antes de "
                                      "predecir:")
            return
        try:
            with st.spinner("Consultando el modelo…"):
                resultado = api.predecir_una(fila)
        except api.ErrorAPI as error:
            st.error(str(error), icon="🚫")
            return
        ctx = _contexto(tablas, fila)
        modal_una(resultado, f"**Mes:** {ctx['Mes']}  \n"
                             f"**Tienda:** {ctx['Tienda']}  \n"
                             f"**Producto:** {ctx['Producto']}")


# ----------------------------------------------------------------------
# Varias combinaciones
# ----------------------------------------------------------------------
def _botones_pares() -> int:
    """Botones + / − para el número de pares (1 a 8)."""
    if "n_pares" not in st.session_state:
        st.session_state["n_pares"] = 3
    c1, c2, c3 = st.columns([1.2, 1.2, 6], vertical_alignment="center")
    if c1.button("➕ Agregar par",
                 disabled=st.session_state["n_pares"] >= MAX_PARES):
        st.session_state["n_pares"] += 1
        st.rerun()
    if c2.button("➖ Quitar par",
                 disabled=st.session_state["n_pares"] <= 1):
        st.session_state["n_pares"] -= 1
        st.rerun()
    c3.caption(f"{st.session_state['n_pares']} de {MAX_PARES} pares "
               "posibles. Celda vacía = «No disponible» (null).")
    return st.session_state["n_pares"]


def _fila_matriz(etiqueta: str, ayuda: str, n: int) -> list:
    """Crea una fila de la matriz: etiqueta + una columna por par."""
    columnas = st.columns([2.4] + [1.6] * n, vertical_alignment="center")
    columnas[0].markdown(f"**{etiqueta}**", help=ayuda)
    return columnas[1:]


def _varias_combinaciones() -> None:
    """Matriz variables × pares con predicción por lote."""
    tablas, historia = cargar_tablas(), cargar_historia()
    rangos = _rangos(historia)
    destacados = pares_destacados(tablas, MAX_PARES)
    n = _botones_pares()

    encabezado = _fila_matriz("Variable", "Cada columna es un par "
                                          "tienda-producto.", n)
    for i, col in enumerate(encabezado):
        col.markdown(f"**Par {i + 1}**")

    combinaciones: list[tuple[int, int, int]] = []
    selectores = [("Mes a predecir", "date_block_num"),
                  ("Tienda", "shop_id"), ("Categoría", "item_category_id"),
                  ("Producto", "item_id")]
    with st.container(border=True):
        st.markdown("**Combinación**")
        columnas = _fila_matriz(
            " / ".join(s[0] for s in selectores),
            "Mes, tienda, categoría y producto de cada par.", n)
        for i, col in enumerate(columnas):
            tienda_def, producto_def = destacados[i % len(destacados)]
            with col:
                mes, tienda, _, producto = formulario.selector_combinacion(
                    tablas, f"par{i}", tienda_def, producto_def,
                    compacto=True)
            combinaciones.append((mes, tienda, producto))

    calculadas = [historia.calcular(*c) for c in combinaciones]
    for i, calc in enumerate(calculadas):
        _aviso_tienda(calc, f"Par {i + 1}: ")
    combos = [f"{i}_{m}_{t}_{p}" for i, (m, t, p)
              in enumerate(combinaciones)]
    elegidas: list[dict[str, Any]] = [
        {c: calc[c] for c in ("item_id", "shop_id", "item_category_id",
                              "city", "shop_type", "cat_type",
                              "cat_subtype", "date_block_num")}
        for calc in calculadas]

    for seccion, titulo in SECCIONES_FORMULARIO.items():
        with st.expander(titulo, expanded=seccion == "ventas_par"):
            for var in _variables_de(seccion):
                if var.control == "derivada":
                    continue
                for i, col in enumerate(_fila_matriz(var.etiqueta,
                                                     var.descripcion, n)):
                    with col:
                        elegidas[i][var.nombre] = formulario.celda_editable(
                            var, calculadas[i][var.nombre],
                            combinaciones[i][0], rangos,
                            f"varias_{var.nombre}_{combos[i]}")
            actuales = [completar_derivadas({**calculadas[i],
                                             **elegidas[i]})
                        for i in range(n)]
            for var in _variables_de(seccion):
                if var.control != "derivada":
                    continue
                for i, col in enumerate(_fila_matriz(
                        f"{var.etiqueta} (auto)", var.descripcion, n)):
                    with col:
                        formulario.control_derivada(
                            var, actuales[i][var.nombre],
                            f"varias_{var.nombre}_{combos[i]}",
                            compacto=True)

    filas = [completar_derivadas({**calculadas[i], **elegidas[i]})
             for i in range(n)]
    if st.button(f"Predecir {n} par{'es' if n > 1 else ''}",
                 type="primary", icon="🔮"):
        errores = []
        for i, fila in enumerate(filas):
            errores += [f"Par {i + 1}: {e}" for e in validar(fila)]
        if errores:
            _mostrar_errores(errores, "Corrija estos datos antes de "
                                      "predecir:")
            return
        try:
            with st.spinner("Consultando el modelo…"):
                resultados = api.predecir_varias(filas)
        except api.ErrorAPI as error:
            st.error(str(error), icon="🚫")
            return
        contextos = [{"Par": f"Par {i + 1}", **_contexto(tablas, f)}
                     for i, f in enumerate(filas)]
        modal_varias(resultados, contextos)


def mostrar(seccion: Optional[str] = None) -> None:
    """Dibuja la vista de predicción con sus dos modos."""
    st.title("🔮 Predicción de ventas")
    st.caption("Estima `item_cnt_month` (unidades del mes) con el pipeline "
               "completo servido por el API.")
    una, varias = st.tabs(["Una combinación", "Varias combinaciones"])
    with una:
        _una_combinacion()
    with varias:
        _varias_combinaciones()
