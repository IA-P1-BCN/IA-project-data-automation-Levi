# 📊 Guía del Dashboard — Olist Analytics (`dashboard/app.py`)

## Requisitos previos
Antes de abrir el dashboard debes haber generado los 4 CSV procesados en `output/` ejecutando el ETL desde la raíz del repositorio:

```bash
python main.py
```

## Cómo ejecutar el dashboard
Desde la raíz del proyecto (con el entorno virtual activado):

```bash
streamlit run dashboard/app.py
```

Streamlit leerá automáticamente los archivos CSV ubicados en `output/` (o en la ruta definida en `OUTPUT_DIR` dentro de `.env`) usando `@st.cache_data`.

## Qué incluye el dashboard
- **Panel superior de 5 KPIs (`st.metric`):**
  1. **Facturación total (`R$`)**
  2. **Total de pedidos**
  3. **Ticket medio / AOV (`R$`)**
  4. **% Entregas con retraso**
  5. **Puntuación media de reseñas (`X,XX / 5,0`)**
- **Barra lateral con 4 filtros interactivos:**
  - `Año de compra`
  - `Estado (UF)`
  - `Estado del pedido`
  - `Categoría de producto`
- **4 ejes analíticos en Plotly:**
  1. **Clientes (`clientes_actividad.csv`):** proporción de clientes únicos vs recurrentes, tasa de recurrencia y distribución de gasto acumulado.
  2. **Geografía (`entregas_retrasos.csv`):** Top 15 estados (`UF`), mapa interactivo de Brasil por facturación y Top 15 ciudades.
  3. **Tiempo y Logística (`entregas_retrasos.csv`):** evolución mensual de facturación/pedidos y tendencia mensual de `% de retraso` y días reales de entrega.
  4. **Vendedores y Categorías (`catalogo_productos.csv`, `vendedores.csv`):** Top 15 categorías por ingresos, Top 15 vendedores y dispersión volumen vs `% de retraso`.
- **Funcionalidades extra implementadas:**
  - Mapa geográfico de Brasil por estado (`UF`) sin dependencias externas de GeoJSON.
  - Pestaña **Tabla Resumen** con selector de vista, ordenación interactiva y descarga en CSV.
  - Botón **🔄 Re-ejecutar ETL** en la barra lateral que vuelve a lanzar `run_etl()`, limpia `@st.cache_data` y refresca el panel.
