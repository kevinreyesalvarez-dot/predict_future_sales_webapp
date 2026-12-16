# Web app — Predict Future Sales (Proyecto #3)

Aplicación de **Streamlit** con dos secciones:

- **📊 Dashboard**: ventas históricas de 1C Company (enero 2013 – octubre 2015) con filtros por
  tienda, categoría y rango de fechas, KPIs y gráficos de Plotly. Funciona **sin el API**.
- **🔮 Predicción**: estima `item_cnt_month` de una combinación o de varias (hasta 8) consumiendo el
  API de FastAPI.

Repositorios relacionados:

- API: https://github.com/kevinreyesalvarez-dot/predict_future_sales_api
- Investigación y modelo (Proyectos #1 y #2): https://github.com/kevinreyesalvarez-dot/predict-future-sales

## Estructura (arquitectura por capas)

```
predict_future_sales_webapp/
├── app.py                   # punto de entrada: configuración de página y navegación
├── .streamlit/config.toml   # tema claro y oscuro (paleta sobria de azules)
├── core/
│   ├── config.py            # URL del API, rutas, constantes y colores
│   ├── variables.py         # metadatos de las 31 variables del modelo
│   └── traducciones.py      # categorías traducidas al español
├── services/
│   ├── data.py              # carga (con caché) y cálculos del Dashboard
│   ├── historia.py          # cálculo de las variables del modelo desde el historial
│   ├── validacion.py        # coherencia entre columnas antes de llamar al API
│   └── api.py               # cliente HTTP del API y manejo de errores
├── components/              # menú lateral, KPIs, gráficos, formulario y modales
├── views/
│   ├── dashboard.py
│   └── prediccion.py
├── data/                    # tablas AGREGADAS (sin sales_train.csv)
└── scripts/
    ├── construir_datos.py   # genera data/ a partir de los CSV de Kaggle
    └── fijar_versiones.py
```

## Cómo ejecutarla

1. **Entorno** (puede ser el mismo de conda del Proyecto #2):

   ```bash
   conda activate ciencia_datos_clase1
   python -m pip install -r requirements.txt
   ```

2. **Datos agregados.** La carpeta `data/` contiene las tablas agregadas que usa la app (se
   suben a GitHub). Para generarlas o regenerarlas, copie los CSV de Kaggle a `data/raw/` (esa
   carpeta está en `.gitignore`) y ejecute:

   ```bash
   python scripts/construir_datos.py --raw data/raw
   ```

3. **API.** En otra terminal, levante el API del repositorio
   [`predict_future_sales_api`](https://github.com/kevinreyesalvarez-dot/predict_future_sales_api) con `uvicorn app.main:app --reload`. La URL por defecto es `http://127.0.0.1:8000`; se cambia en `core/config.py` o con la
   variable de entorno `SALES_API_URL`:

   ```bash
   # PowerShell
   $env:SALES_API_URL = "http://127.0.0.1:8000"
   # bash
   export SALES_API_URL=http://127.0.0.1:8000
   ```

4. **Web app:**

   ```bash
   streamlit run app.py
   ```

   Abre en <http://localhost:8501>. El tema claro/oscuro se cambia en el menú ⋮ › *Settings*.

## Datos

`sales_train.csv` (≈ 94 MB) **no se sube** a GitHub. `scripts/construir_datos.py` aplica la misma
limpieza del Proyecto #1 (precios ≤ 0 imputados, duplicados eliminados, tiendas duplicadas 0→57,
1→58, 11→10, outliers de precio > 100,000 y unidades/día > 900) y guarda solo tablas agregadas:

| Archivo | Contenido |
|---|---|
| `ventas_par_mes.csv.gz` | Unidades e ingresos por mes × tienda × producto |
| `precios_producto_mes.csv.gz` | Suma y número de precios por producto y mes |
| `productos.csv.gz` | ID, nombre y categoría de los productos vendidos o de `test.csv` |
| `tiendas.csv` | ID, nombre, ciudad y tipo de tienda |
| `categorias.csv` | ID, nombre, tipo y subtipo de categoría |
| `rangos.json` | Rango observado de precios (para los sliders) |

## Decisiones de diseño

- **Variables calculadas automáticamente.** El usuario elige mes, tienda, categoría y producto; la
  app calcula las 31 columnas del modelo (lags, promedios, precios, recencia) con el historial,
  reproduciendo exactamente la matriz del Proyecto #2 (se verificó con 900 filas: 0 diferencias).
  Así no hay que digitar valores que el usuario no conoce, y la fila enviada es coherente.
- **Variables derivadas en solo lectura.** Ciudad, tipo de tienda, tipo y subtipo de categoría,
  calendario, promedio móvil de 3 meses, cambio de precio y «producto nuevo» se derivan de otras
  columnas y se recalculan al editar (por ejemplo, `cnt_roll_mean_3` cambia al mover los lags).
- **Variables editables para escenarios.** Lags, promedios, precios y antigüedades se pueden
  modificar. Controles: continuas → *slider* con el rango observado; conteos → *number input*; IDs
  → *selectbox* con búsqueda que muestra el nombre y envía el ID. «No disponible» envía `null`.
- **Validaciones de coherencia** (el API no las hace): lags entre 0 y 20, precios mayores que 0,
  un producto sin ventas previas no puede tener ventas ni precios históricos, la recencia del par
  debe ser coherente con los lags y no mayor que la antigüedad del producto, etc.
- **Errores en español**: API apagado, tiempo de espera agotado, datos rechazados (422), errores
  internos (500) y modelo no cargado (503).
- **Tema claro y oscuro**: `.streamlit/config.toml` define ambos y los gráficos cambian su paleta
  según el tema activo (`st.context.theme.type`).
- Las categorías se muestran en español; tiendas y productos conservan su nombre ruso junto a su
  ID.

## Evidencias

Capturas en `docs/capturas/`:

| Captura | Muestra |
|---|---|
| `01_dashboard.png` | Dashboard sin filtros: KPIs y evolución mensual |
| `02_dashboard_filtros.png` | Dashboard con filtros (variación vs total) y gráficos |
| `03_prediccion_una.png` | Formulario de una combinación |
| `04_modal_una.png` | Modal con predicción, fecha y UUID |
| `05_prediccion_varias.png` | Matriz de varias combinaciones |
| `06_modal_varias.png` | Modal con la tabla de resultados |

## Convenciones

Código, comentarios e interfaz en español; PEP 8 (79 caracteres, revisado con `flake8`), type
hints y docstrings estilo Google; dependencias con versión fija.
