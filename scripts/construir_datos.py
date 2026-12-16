"""Genera los datos agregados que usa la web app a partir de Kaggle.

Lee los archivos originales de la competencia (``data/raw``), aplica la
misma limpieza del Proyecto #1 y guarda en ``data/`` tablas agregadas y
livianas. ``sales_train.csv`` nunca se sube a GitHub: solo se suben las
tablas agregadas que genera este script.

Uso (desde la raíz del repositorio)::

    python scripts/construir_datos.py --raw ruta/a/data/raw
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "data"

# Decisiones de limpieza del EDA (Proyecto #1), iguales al Proyecto #2.
TIENDAS_DUPLICADAS = {0: 57, 1: 58, 11: 10}
TIENDAS_ONLINE = [12, 55]
TIENDAS_EVENTO = [9, 20]
PRECIO_MAX = 100_000
UNIDADES_DIA_MAX = 900


def limpiar_ventas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Aplica la limpieza del EDA a ``sales_train.csv``.

    Args:
        ventas: Tabla diaria original de Kaggle.

    Returns:
        Tabla diaria limpia.
    """
    v = ventas.copy()
    malos = v["item_price"] <= 0
    if malos.any():
        buenos = v.loc[~malos]
        claves = ["item_id", "shop_id", "date_block_num"]
        med_ism = buenos.groupby(claves)["item_price"].median()
        med_i = buenos.groupby("item_id")["item_price"].median()
        idx = pd.MultiIndex.from_frame(v.loc[malos, claves])
        relleno = pd.Series(med_ism.reindex(idx).to_numpy(),
                            index=v.index[malos])
        relleno = (relleno.fillna(v.loc[malos, "item_id"].map(med_i))
                   .fillna(buenos["item_price"].median()))
        v.loc[malos, "item_price"] = relleno
    v = v.drop_duplicates()
    v["shop_id"] = v["shop_id"].replace(TIENDAS_DUPLICADAS)
    v = v[(v["item_price"] <= PRECIO_MAX)
          & (v["item_cnt_day"] <= UNIDADES_DIA_MAX)]
    return v.reset_index(drop=True)


def catalogo_tiendas(tiendas: pd.DataFrame) -> pd.DataFrame:
    """Construye ciudad y tipo de cada tienda (igual que el Proyecto #2).

    Args:
        tiendas: ``shops.csv``.

    Returns:
        Tabla ``shop_id, shop_name, city, shop_type``.
    """
    t = tiendas[~tiendas["shop_id"].isin(TIENDAS_DUPLICADAS)].copy()
    t["city"] = (t["shop_name"].str.replace("!", "", regex=False)
                 .str.split().str[0])
    t["shop_type"] = np.select(
        [t["shop_id"].isin(TIENDAS_ONLINE), t["shop_id"].isin(TIENDAS_EVENTO)],
        ["online", "evento"], default="fisica")
    t["shop_name"] = t["shop_name"].str.replace("!", "", regex=False)
    return t[["shop_id", "shop_name", "city", "shop_type"]]


def catalogo_categorias(categorias: pd.DataFrame) -> pd.DataFrame:
    """Separa tipo y subtipo de cada categoría (igual que el Proyecto #2).

    Args:
        categorias: ``item_categories.csv``.

    Returns:
        Tabla ``item_category_id, item_category_name, cat_type,
        cat_subtype``.
    """
    c = categorias.copy()
    partes = c["item_category_name"].str.split(" - ", n=1)
    c["cat_type"] = (partes.str[0]
                     .str.replace(r"\s*\(.*\)", "", regex=True).str.strip())
    for prefijo in ["Игры", "Карты оплаты", "Чистые носители"]:
        c.loc[c["cat_type"].str.startswith(prefijo), "cat_type"] = prefijo
    c["cat_subtype"] = partes.str[1].str.strip()
    return c[["item_category_id", "item_category_name", "cat_type",
              "cat_subtype"]]


def construir(raw: Path, destino: Path = DESTINO) -> None:
    """Genera todas las tablas agregadas en ``destino``.

    Args:
        raw: Carpeta con los CSV de Kaggle.
        destino: Carpeta de salida (``data/`` de la web app).
    """
    destino.mkdir(parents=True, exist_ok=True)
    print("Leyendo archivos de Kaggle…")
    ventas = pd.read_csv(raw / "sales_train.csv")
    productos = pd.read_csv(raw / "items.csv")
    categorias = pd.read_csv(raw / "item_categories.csv")
    tiendas = pd.read_csv(raw / "shops.csv")
    test = pd.read_csv(raw / "test.csv")

    print("Limpiando ventas…")
    ventas = limpiar_ventas(ventas)
    ventas["revenue"] = ventas["item_price"] * ventas["item_cnt_day"]

    print("1/5 ventas mensuales por tienda-producto…")
    pares = (ventas.groupby(["date_block_num", "shop_id", "item_id"])
             .agg(item_cnt_month=("item_cnt_day", "sum"),
                  revenue=("revenue", "sum"))
             .reset_index())
    pares["item_cnt_month"] = pares["item_cnt_month"].round(0).astype(int)
    pares["revenue"] = pares["revenue"].round(2)
    pares.to_csv(destino / "ventas_par_mes.csv.gz", index=False)

    print("2/5 precios mensuales por producto…")
    precios = (ventas.groupby(["item_id", "date_block_num"])["item_price"]
               .agg(price_sum="sum", price_n="size").reset_index())
    precios["price_sum"] = precios["price_sum"].round(2)
    precios.to_csv(destino / "precios_producto_mes.csv.gz", index=False)

    print("3/5 catálogo de productos…")
    usados = set(ventas["item_id"]) | set(test["item_id"])
    productos = productos[productos["item_id"].isin(usados)]
    productos[["item_id", "item_name", "item_category_id"]].to_csv(
        destino / "productos.csv.gz", index=False)

    print("4/5 catálogos de tiendas y categorías…")
    catalogo_tiendas(tiendas).to_csv(destino / "tiendas.csv", index=False)
    catalogo_categorias(categorias).to_csv(destino / "categorias.csv",
                                           index=False)

    print("5/5 rangos observados de las variables…")
    rangos = {
        "precio_min": float(ventas["item_price"].min()),
        "precio_max": float(ventas["item_price"].quantile(0.999)),
        "precio_mediana": float(ventas["item_price"].median()),
        "ultimo_mes": int(ventas["date_block_num"].max()),
    }
    (destino / "rangos.json").write_text(json.dumps(rangos, indent=2),
                                         encoding="utf-8")
    for archivo in sorted(destino.glob("*.*")):
        print(f"   {archivo.name:<32} {archivo.stat().st_size / 1e6:6.2f} MB")
    print("Listo.")


def main() -> None:
    """Punto de entrada por línea de comandos."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=RAIZ / "data" / "raw",
                        help="Carpeta con los CSV originales de Kaggle.")
    args = parser.parse_args()
    construir(args.raw)


if __name__ == "__main__":
    main()
