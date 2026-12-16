"""Cliente HTTP del API de predicción (FastAPI)."""

import math
from datetime import datetime
from typing import Any

import requests

from core.config import API_URL, TIEMPO_ESPERA


class ErrorAPI(Exception):
    """Error al comunicarse con el API, con mensaje en español."""


def a_python(valor: Any) -> Any:
    """Convierte tipos de numpy/pandas a tipos nativos para JSON.

    Args:
        valor: Valor de una celda.

    Returns:
        ``int``, ``float``, ``str`` o ``None``.
    """
    if valor is None:
        return None
    if hasattr(valor, "item"):
        valor = valor.item()
    if isinstance(valor, float) and (math.isnan(valor)
                                     or math.isinf(valor)):
        return None
    return valor


def limpiar_fila(fila: dict[str, Any]) -> dict[str, Any]:
    """Prepara una fila para enviarla como JSON.

    Args:
        fila: Columnas del modelo.

    Returns:
        Fila con tipos nativos de Python.
    """
    return {clave: a_python(valor) for clave, valor in fila.items()}


def formatear_fecha(timestamp: str) -> str:
    """Convierte ``YYYY-MM-DD HH:MM:SS`` a ``dd/mm/aaaa - HH:mm:ss``.

    Args:
        timestamp: Fecha devuelta por el API.

    Returns:
        Fecha con el formato de la interfaz.
    """
    try:
        fecha = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(timestamp)
    return fecha.strftime("%d/%m/%Y - %H:%M:%S")


def _detalle(respuesta: requests.Response) -> str:
    """Extrae el motivo del error de una respuesta del API."""
    try:
        detalle = respuesta.json().get("detail", respuesta.text)
    except ValueError:
        return respuesta.text
    if isinstance(detalle, list):
        return "; ".join(str(d.get("msg", d)) for d in detalle)
    return str(detalle)


def _solicitar(metodo: str, ruta: str, cuerpo: Any = None,
               espera: float = TIEMPO_ESPERA) -> Any:
    """Envía una solicitud al API y traduce los errores.

    Args:
        metodo: ``GET`` o ``POST``.
        ruta: Ruta del endpoint (por ejemplo ``/predict_one_row``).
        cuerpo: Cuerpo JSON de la solicitud.
        espera: Segundos máximos de espera.

    Returns:
        Cuerpo JSON de la respuesta.

    Raises:
        ErrorAPI: Si no hay conexión, se agota el tiempo o el API
            responde con error.
    """
    url = f"{API_URL}{ruta}"
    try:
        respuesta = requests.request(metodo, url, json=cuerpo,
                                     timeout=espera)
    except requests.exceptions.ConnectionError as error:
        raise ErrorAPI(
            f"No se pudo conectar con el API en {API_URL}. Verifique que "
            "esté encendido (uvicorn app.main:app --reload) o configure "
            "la variable SALES_API_URL.") from error
    except requests.exceptions.Timeout as error:
        raise ErrorAPI(
            f"El API no respondió en {espera:.0f} segundos. Intente de "
            "nuevo en unos momentos.") from error
    except requests.exceptions.RequestException as error:
        raise ErrorAPI(f"Error inesperado al llamar al API: {error}") \
            from error
    if respuesta.status_code == 422:
        raise ErrorAPI("El API rechazó los datos enviados (422): "
                       f"{_detalle(respuesta)}")
    if respuesta.status_code == 503:
        raise ErrorAPI("El API está encendido, pero el modelo no está "
                       f"cargado (503): {_detalle(respuesta)}")
    if respuesta.status_code >= 500:
        raise ErrorAPI("El API tuvo un error interno "
                       f"({respuesta.status_code}): {_detalle(respuesta)}")
    if respuesta.status_code >= 400:
        raise ErrorAPI(f"El API respondió con el código "
                       f"{respuesta.status_code}: {_detalle(respuesta)}")
    try:
        return respuesta.json()
    except ValueError as error:
        raise ErrorAPI("El API devolvió una respuesta que no es JSON.") \
            from error


def estado_api() -> tuple[bool, str]:
    """Consulta ``/health``.

    Returns:
        Tupla ``(disponible, mensaje)``.
    """
    try:
        datos = _solicitar("GET", "/health", espera=2)
    except ErrorAPI as error:
        return False, str(error)
    return bool(datos.get("modelo_cargado")), str(datos.get("estado"))


def predecir_una(fila: dict[str, Any]) -> dict[str, Any]:
    """Llama a ``/predict_one_row``.

    Args:
        fila: Columnas del modelo.

    Returns:
        ``uuid``, ``item_cnt_month`` y ``timestamp``.
    """
    return _solicitar("POST", "/predict_one_row", limpiar_fila(fila))


def predecir_varias(filas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Llama a ``/predict_multiple_rows``.

    Args:
        filas: Lista de filas (1 a 1,000).

    Returns:
        Un resultado por fila, en el mismo orden.
    """
    return _solicitar("POST", "/predict_multiple_rows",
                      [limpiar_fila(f) for f in filas])
