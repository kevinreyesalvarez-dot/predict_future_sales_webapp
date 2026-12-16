"""Configuración central de la web app."""

import os
from pathlib import Path

RAIZ: Path = Path(__file__).resolve().parent.parent
CARPETA_DATOS: Path = RAIZ / "data"

# --- API -------------------------------------------------------------------
API_URL: str = os.getenv("SALES_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIEMPO_ESPERA: float = float(os.getenv("SALES_API_TIMEOUT", "15"))

# --- Serie de tiempo -------------------------------------------------------
INICIO_SERIE: str = "2013-01"  # date_block_num = 0
MES_PREDICCION: int = 34  # noviembre de 2015 (mes de test.csv)
PRIMER_MES_PREDICCION: int = 12  # primer mes con lag de 12 meses
LIMITE_VENTAS: tuple[int, int] = (0, 20)  # recorte del objetivo
MAX_PARES: int = 8

MESES_ES: list[str] = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
    "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
MESES_CORTOS: list[str] = [m[:3] for m in MESES_ES]

TIPOS_TIENDA_ES: dict[str, str] = {
    "fisica": "Física", "online": "En línea", "evento": "Evento / feria",
}

# --- Apariencia ------------------------------------------------------------
PALETAS: dict[str, dict] = {
    "light": {
        "principal": "#2F6690",
        "secundario": "#81A4CD",
        "calor": [[0.0, "#EEF3F8"], [0.5, "#81A4CD"], [1.0, "#1B3A5C"]],
    },
    "dark": {
        "principal": "#81A4CD",
        "secundario": "#BFD7EA",
        "calor": [[0.0, "#1B2631"], [0.5, "#3A7CA5"], [1.0, "#D6E6F2"]],
    },
}

SECCIONES: list[dict[str, str]] = [
    {"clave": "dashboard", "icono": "📊", "nombre": "Dashboard",
     "frase": "Explora las ventas históricas por tienda, categoría y mes."},
    {"clave": "prediccion", "icono": "🔮", "nombre": "Predicción",
     "frase": "Estima las ventas del próximo mes con el modelo del API."},
]
