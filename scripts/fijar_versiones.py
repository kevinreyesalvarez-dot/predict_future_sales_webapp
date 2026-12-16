"""Fija en requirements.txt las versiones instaladas en el entorno activo.

Así el repositorio documenta exactamente las versiones con las que se
probó la web app.

Uso (con el entorno del proyecto activado)::

    python scripts/fijar_versiones.py
"""

import re
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "requirements.txt"
PATRON = re.compile(r"^([A-Za-z0-9_.\-]+)(\[[^\]]+\])?")


def fijar(archivo: Path = ARCHIVO) -> None:
    """Reescribe cada línea como ``paquete==versión_instalada``.

    Args:
        archivo: Ruta del requirements.txt.
    """
    lineas = []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        coincide = PATRON.match(linea.strip())
        if not coincide or linea.strip().startswith("#"):
            lineas.append(linea)
            continue
        nombre, extras = coincide.group(1), coincide.group(2) or ""
        try:
            instalada = version(nombre)
        except PackageNotFoundError:
            print(f"⚠️  {nombre} no está instalado; se deja como estaba.")
            lineas.append(linea)
            continue
        lineas.append(f"{nombre}{extras}=={instalada}")
        print(f"{nombre:<16} {instalada}")
    archivo.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Actualizado: {archivo}")


if __name__ == "__main__":
    fijar()
