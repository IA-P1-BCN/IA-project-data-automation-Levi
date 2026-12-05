"""Dashboard interactivo de Olist en Streamlit + Plotly."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots
from sqlalchemy.exc import SQLAlchemyError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_config, get_engine, test_connection  # noqa: E402
from src.olist_ETL import DATASET_SPECS, GrainValidationError, run_etl  # noqa: E402

st.set_page_config(
    page_title="Olist Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Coordenadas aproximadas de capital/centroide de los 27 estados (UF) de Brasil (100% offline)
BRAZIL_UF_COORDS: dict[str, tuple[str, float, float]] = {
    "AC": ("Acre", -9.0238, -70.8120),
    "AL": ("Alagoas", -9.5713, -36.7820),
    "AM": ("Amazonas", -3.4168, -65.8561),
    "AP": ("Amapá", 1.4144, -51.7860),
    "BA": ("Bahia", -12.5797, -41.7007),
    "CE": ("Ceará", -5.4984, -39.3206),
    "DF": ("Distrito Federal", -15.7998, -47.8645),
    "ES": ("Espírito Santo", -19.1834, -40.3089),
    "GO": ("Goiás", -15.8270, -49.8362),
    "MA": ("Maranhão", -4.9609, -45.2744),
    "MG": ("Minas Gerais", -18.5122, -44.5550),
    "MS": ("Mato Grosso do Sul", -20.7722, -54.7852),
    "MT": ("Mato Grosso", -12.6819, -56.9211),
    "PA": ("Pará", -3.4168, -52.2166),
    "PB": ("Paraíba", -7.2400, -36.7820),
    "PE": ("Pernambuco", -8.8137, -36.9541),
    "PI": ("Piauí", -7.7183, -42.7289),
    "PR": ("Paraná", -24.8932, -51.5549),
    "RJ": ("Rio de Janeiro", -22.9068, -43.1729),
    "RN": ("Rio Grande do Norte", -5.4026, -36.9541),
    "RO": ("Rondônia", -10.8300, -63.3400),
    "RR": ("Roraima", 2.7376, -62.0751),
    "RS": ("Rio Grande do Sul", -30.0346, -53.2177),
    "SC": ("Santa Catarina", -27.2423, -50.2189),
    "SE": ("Sergipe", -10.5741, -37.3857),
    "SP": ("São Paulo", -23.5505, -46.6333),
    "TO": ("Tocantins", -10.1753, -48.2982),
}


def resolve_output_dir() -> Path:
    """Resuelve el directorio de salida `output/` respetando `.env` si existe."""
    dotenv_file = PROJECT_ROOT / ".env"
    if dotenv_file.exists():
        load_dotenv(dotenv_path=dotenv_file, override=False)

    raw_output = (os.getenv("OUTPUT_DIR") or "output").strip()
    candidate = Path(raw_output)
    return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate


def format_brl(value: float) -> str:
    """Formatea un importe en reales brasileños con separador de miles '.' y decimal ','."""
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def format_int(value: int) -> str:
    """Formatea enteros con separador de miles '.'."""
    return f"{value:,}".replace(",", ".")


def csv_fingerprint(output_dir: Path) -> tuple[int, ...]:
    """Huella (mtime en ns) de los 4 CSV: cambia cada vez que el ETL los regenera."""
    return tuple((output_dir / spec.output_file).stat().st_mtime_ns for spec in DATASET_SPECS.values())


@st.cache_data(show_spinner="Cargando datasets procesados...")
def load_csv_datasets(output_dir_str: str, fingerprint: tuple[int, ...]) -> dict[str, pd.DataFrame]:
    """Carga los 4 CSV generados por el ETL con tipado de fechas.

    `fingerprint` solo forma parte de la clave de caché: si `python main.py` reescribe los CSV
    con el dashboard abierto, la huella cambia y los datos se recargan.
    """
    output_dir = Path(output_dir_str)
    loaded: dict[str, pd.DataFrame] = {}

    for name, spec in DATASET_SPECS.items():
        csv_path = output_dir / spec.output_file
        parse_dates = [col for col in spec.datetime_cols]
        df = pd.read_csv(csv_path, parse_dates=parse_dates)
        loaded[name] = df

    return loaded


def _delivered_mask(df_orders: pd.DataFrame) -> pd.Series:
    """Pedidos entregados con fechas completas: denominador común de todos los % de retraso."""
    return (
        (df_orders["order_status"] == "delivered")
        & df_orders["order_delivered_customer_date"].notna()
        & df_orders["order_estimated_delivery_date"].notna()
    )


NON_BILLABLE_STATUSES = ("canceled", "unavailable")


def _billable_mask(df_orders: pd.DataFrame) -> pd.Series:
    """Pedidos que cuentan como facturación: se excluyen los cancelados y no disponibles."""
    return ~df_orders["order_status"].isin(NON_BILLABLE_STATUSES)


def with_billable_revenue(df_orders: pd.DataFrame) -> pd.DataFrame:
    """Añade `facturacion` = total_pagado de pedidos facturables (0 en cancelados/no disponibles)."""
    return df_orders.assign(facturacion=df_orders["total_pagado"].fillna(0.0).where(_billable_mask(df_orders), 0.0))


def _weighted_mean(values: pd.Series, weights: pd.Series) -> float:
    """Calcula la media ponderada ignorando nulos o pesos <= 0, con respaldo a media simple."""
    v_num = pd.to_numeric(values, errors="coerce").astype(float)
    w_num = pd.to_numeric(weights, errors="coerce").astype(float)
    valid = v_num.notna() & w_num.notna() & (w_num > 0)
    if bool(valid.any()):
        w = w_num.loc[valid]
        total_weight = float(w.sum())
        if total_weight > 0:
            v = v_num.loc[valid]
            return float((v * w).sum() / total_weight)
    non_null = v_num.dropna()
    return float(non_null.mean()) if not non_null.empty else 0.0


def _group_weighted_mean(
    df: pd.DataFrame,
    group_col: str,
    value_col: str,
    weight_col: str,
) -> dict[object, float]:
    """Calcula `_weighted_mean` por grupo sobre `df`, con respaldo si falta `weight_col`."""
    has_weight = weight_col in df.columns
    grouped_means: dict[object, float] = {}
    for key, group in df.groupby(group_col, sort=False):
        weights = group[weight_col] if has_weight else pd.Series(1.0, index=group.index)
        grouped_means[key] = _weighted_mean(group[value_col], weights)
    return grouped_means


def compute_order_kpis(df_orders: pd.DataFrame) -> dict[str, float | int]:
    """Calcula los 5 KPIs principales sobre el dataset de grano pedido."""
    total_pedidos = int(len(df_orders))
    billable = _billable_mask(df_orders)
    pedidos_facturables = int(billable.sum())
    facturacion_total = float(df_orders.loc[billable, "total_pagado"].fillna(0.0).sum())
    ticket_medio = facturacion_total / pedidos_facturables if pedidos_facturables > 0 else 0.0

    delivered_mask = _delivered_mask(df_orders)
    delivered_count = int(delivered_mask.sum())
    delayed_count = int((df_orders.loc[delivered_mask, "es_retraso"] == 1).sum()) if delivered_count > 0 else 0
    pct_retraso = (delayed_count / delivered_count * 100.0) if delivered_count > 0 else 0.0

    if "num_reviews" in df_orders.columns:
        review_score_medio = _weighted_mean(df_orders["review_score_medio"], df_orders["num_reviews"])
    else:
        reviews = df_orders["review_score_medio"].dropna()
        review_score_medio = float(reviews.mean()) if not reviews.empty else 0.0

    return {
        "facturacion_total": facturacion_total,
        "total_pedidos": total_pedidos,
        "ticket_medio": ticket_medio,
        "pct_retraso": pct_retraso,
        "review_score_medio": review_score_medio,
    }


def render_sidebar_controls(
    df_orders: pd.DataFrame,
    df_products: pd.DataFrame,
    df_sellers: pd.DataFrame,
) -> tuple[list[int], list[str], list[str], list[str]]:
    """Renderiza filtros globales y el botón opcional de re-ejecución del ETL."""
    st.sidebar.header("🔎 Filtros interactivos")
    st.sidebar.caption("Deja un filtro vacío para incluir todos los valores.")

    years_options = sorted(df_orders["anio_compra"].dropna().astype(int).unique().tolist())
    # El filtro UF se aplica a clientes (customer_state) y a vendedores (seller_state):
    # las opciones deben cubrir ambos, o un estado con solo vendedores no sería seleccionable.
    states_options = sorted(
        set(df_orders["customer_state"].dropna().astype(str)) | set(df_sellers["seller_state"].dropna().astype(str))
    )
    status_options = sorted(df_orders["order_status"].dropna().astype(str).unique().tolist())
    category_options = sorted(df_products["categoria_en"].dropna().astype(str).unique().tolist())

    selected_years = st.sidebar.multiselect(
        "Año de compra",
        options=years_options,
        default=[],
        key="filter_years",
    )
    selected_states = st.sidebar.multiselect(
        "Estado (UF)",
        options=states_options,
        default=[],
        key="filter_states",
        help="Filtra pedidos y clientes por el estado del cliente, y vendedores por el estado del vendedor.",
    )
    selected_statuses = st.sidebar.multiselect(
        "Estado del pedido",
        options=status_options,
        default=[],
        key="filter_statuses",
    )
    selected_categories = st.sidebar.multiselect(
        "Categoría de producto",
        options=category_options,
        default=[],
        key="filter_categories",
    )

    st.sidebar.divider()
    st.sidebar.subheader("⚙️ Automatización ETL")
    if st.sidebar.button("🔄 Re-ejecutar ETL", width="stretch", key="btn_rerun_etl"):
        with st.sidebar:
            with st.spinner("Ejecutando extracción y validación de grano desde MySQL..."):
                try:
                    config = get_config()
                    engine = get_engine(config)
                    test_connection(engine)
                    report = run_etl(config=config, engine=engine)
                except (ValueError, GrainValidationError, SQLAlchemyError, FileNotFoundError) as exc:
                    st.error(f"No se pudo completar el ETL: {exc}")
                except Exception as exc:
                    st.error(f"Error inesperado en ETL: {exc}")
                else:
                    st.cache_data.clear()
                    # st.rerun() descarta lo renderizado: el mensaje se muestra en la siguiente ejecución
                    st.session_state["etl_success_message"] = f"ETL actualizado en {report['duration_seconds']:.2f} s."
                    st.rerun()

    return selected_years, selected_states, selected_statuses, selected_categories


def apply_order_filters(
    df_orders: pd.DataFrame,
    years: list[int],
    states: list[str],
    statuses: list[str],
) -> pd.DataFrame:
    """Aplica los filtros globales al dataset de grano pedido."""
    filtered = df_orders.copy()
    if years:
        filtered = filtered[filtered["anio_compra"].isin(years)]
    if states:
        filtered = filtered[filtered["customer_state"].isin(states)]
    if statuses:
        filtered = filtered[filtered["order_status"].isin(statuses)]
    return filtered


def apply_client_filters(
    df_clients: pd.DataFrame,
    years: list[int],
    states: list[str],
) -> pd.DataFrame:
    """Aplica filtros compatibles al dataset de grano cliente único."""
    filtered = df_clients.copy()
    if years:
        filtered = filtered[filtered["anio_primera_compra"].isin(years)]
    if states:
        filtered = filtered[filtered["customer_state"].isin(states)]
    return filtered


def apply_product_filters(df_products: pd.DataFrame, categories: list[str]) -> pd.DataFrame:
    """Filtra el catálogo de productos por categoría en inglés."""
    if not categories:
        return df_products.copy()
    return df_products[df_products["categoria_en"].isin(categories)].copy()


def apply_seller_filters(df_sellers: pd.DataFrame, states: list[str]) -> pd.DataFrame:
    """Filtra vendedores por estado (UF)."""
    if not states:
        return df_sellers.copy()
    return df_sellers[df_sellers["seller_state"].isin(states)].copy()


def render_kpi_row(kpis: dict[str, float | int]) -> None:
    """Renderiza los 5 KPIs principales en tarjetas `st.metric`."""
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric(
        "Facturación total",
        format_brl(float(kpis["facturacion_total"])),
        help="Pagos de pedidos no cancelados ni marcados como no disponibles.",
    )
    col2.metric("Total de pedidos", format_int(int(kpis["total_pedidos"])))
    col3.metric(
        "Ticket medio (AOV)",
        format_brl(float(kpis["ticket_medio"])),
        help="Facturación entre pedidos no cancelados ni no disponibles.",
    )
    col4.metric("% Entregas con retraso", f"{float(kpis['pct_retraso']):.2f} %")
    col5.metric("Reseña media", f"{float(kpis['review_score_medio']):.2f} / 5,0")


def render_clients_tab(df_clients: pd.DataFrame) -> None:
    """Renderiza el eje 1: comportamiento y recurrencia de clientes."""
    st.caption(
        "Grano del dataset: 1 fila = 1 persona cliente única (`customer_unique_id`). "
        "Filtros activos: Año primera compra y Estado (UF)."
    )
    if df_clients.empty:
        st.info("No hay datos de clientes para la combinación de filtros seleccionada.")
        return

    total_clientes = int(len(df_clients))
    recurrentes = int((df_clients["es_cliente_recurrente"] == 1).sum())
    tasa_recurrencia = (recurrentes / total_clientes * 100.0) if total_clientes > 0 else 0.0
    gasto_medio_cliente = float(df_clients["gasto_total"].fillna(0.0).mean())

    c1, c2, c3 = st.columns(3)
    c1.metric("Clientes únicos", format_int(total_clientes))
    c2.metric("Tasa de recurrencia", f"{tasa_recurrencia:.2f} %")
    c3.metric("Gasto medio acumulado", format_brl(gasto_medio_cliente))

    left, right = st.columns(2)
    with left:
        rec_df = pd.DataFrame(
            {
                "Segmento": ["Compra única (1 pedido)", "Recurrente (>1 pedido)"],
                "Clientes": [total_clientes - recurrentes, recurrentes],
            }
        )
        fig_rec = px.pie(
            rec_df,
            names="Segmento",
            values="Clientes",
            hole=0.45,
            title="Clientes únicos vs recurrentes",
            color_discrete_sequence=["#2563EB", "#10B981"],
        )
        fig_rec.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_rec, width="stretch")

    with right:
        gasto_p99 = (
            float(df_clients["gasto_total"].quantile(0.99))
            if total_clientes > 10
            else float(df_clients["gasto_total"].max())
        )
        df_hist = df_clients[df_clients["gasto_total"] <= max(gasto_p99, 1.0)]
        fig_hist = px.histogram(
            df_hist,
            x="gasto_total",
            nbins=35,
            title="Distribución de gasto acumulado por cliente (hasta P99)",
            labels={"gasto_total": "Gasto total (R$)", "count": "Clientes"},
            color_discrete_sequence=["#0EA5E9"],
        )
        fig_hist.update_layout(yaxis_title="Número de clientes")
        st.plotly_chart(fig_hist, width="stretch")


def render_geography_tab(df_orders: pd.DataFrame) -> None:
    """Renderiza el eje 2: distribución geográfica + mapa de Brasil por estado."""
    st.caption(
        "Grano del dataset: 1 fila = 1 pedido (`order_id`). Filtros activos: Año, Estado (UF) y Estado del pedido."
    )
    if df_orders.empty:
        st.info("No hay pedidos para mostrar la distribución geográfica con los filtros actuales.")
        return

    # Mismo denominador que el KPI global: solo pedidos entregados con fechas completas
    orders_geo = with_billable_revenue(df_orders).assign(es_entregado=_delivered_mask(df_orders).astype("int64"))
    state_summary = (
        orders_geo.groupby("customer_state", as_index=False)
        .agg(
            facturacion=("facturacion", "sum"),
            pedidos=("order_id", "count"),
            entregados=("es_entregado", "sum"),
            retrasos=("es_retraso", "sum"),
        )
        .sort_values("facturacion", ascending=False)
    )
    state_summary["pct_retraso"] = (
        # where() deja NaN (float) donde no hay entregados: con pd.NA y todo a 0 astype(float) fallaba
        (state_summary["retrasos"] / state_summary["entregados"].where(state_summary["entregados"] > 0) * 100.0)
        .fillna(0.0)
        .round(2)
    )

    col_bar, col_map = st.columns(2)
    with col_bar:
        top_states = state_summary.head(15).sort_values("facturacion", ascending=True)
        fig_states = px.bar(
            top_states,
            x="facturacion",
            y="customer_state",
            orientation="h",
            text_auto=".2s",
            color="pct_retraso",
            color_continuous_scale="YlOrRd",
            title="Top 15 estados (UF) por facturación",
            labels={
                "facturacion": "Facturación (R$)",
                "customer_state": "Estado (UF)",
                "pct_retraso": "% Retraso",
            },
        )
        st.plotly_chart(fig_states, width="stretch")

    with col_map:
        map_df = state_summary.copy()
        map_df["estado_nombre"] = map_df["customer_state"].map(lambda uf: BRAZIL_UF_COORDS.get(uf, (uf, None, None))[0])
        map_df["lat"] = map_df["customer_state"].map(lambda uf: BRAZIL_UF_COORDS.get(uf, (uf, None, None))[1])
        map_df["lon"] = map_df["customer_state"].map(lambda uf: BRAZIL_UF_COORDS.get(uf, (uf, None, None))[2])
        map_df = map_df.dropna(subset=["lat", "lon"])

        map_df["facturacion_brl"] = map_df["facturacion"].astype(float).map(format_brl)
        map_df["pedidos_fmt"] = map_df["pedidos"].astype(int).map(format_int)
        map_df["pct_retraso_fmt"] = map_df["pct_retraso"].astype(float).map(lambda v: f"{v:.2f} %".replace(".", ","))

        fig_map = px.scatter_geo(
            map_df,
            lat="lat",
            lon="lon",
            size="facturacion",
            color="facturacion",
            hover_name="estado_nombre",
            custom_data=["customer_state", "pedidos_fmt", "facturacion_brl", "pct_retraso_fmt"],
            color_continuous_scale="Blues",
            size_max=40,
            title="Mapa de Brasil: facturación por estado (UF)",
        )
        fig_map.update_traces(
            hovertemplate=(
                "<b>%{hovertext}</b> (%{customdata[0]})<br>"
                "Pedidos: %{customdata[1]}<br>"
                "Facturación: %{customdata[2]}<br>"
                "% Retraso: %{customdata[3]}<extra></extra>"
            )
        )
        fig_map.update_geos(
            scope="south america",
            showcountries=True,
            countrycolor="#CBD5E1",
            showland=True,
            landcolor="#F8FAFC",
            lataxis_range=[-34, 6],
            lonaxis_range=[-75, -32],
        )
        st.plotly_chart(fig_map, width="stretch")

    city_summary = (
        orders_geo.groupby(["customer_city", "customer_state"], as_index=False)
        .agg(facturacion=("facturacion", "sum"), pedidos=("order_id", "count"))
        .sort_values("facturacion", ascending=False)
        .head(15)
    )
    city_summary["ciudad_uf"] = city_summary["customer_city"] + " (" + city_summary["customer_state"] + ")"
    fig_cities = px.bar(
        city_summary.sort_values("facturacion", ascending=True),
        x="facturacion",
        y="ciudad_uf",
        orientation="h",
        title="Top 15 ciudades por facturación",
        labels={"facturacion": "Facturación (R$)", "ciudad_uf": "Ciudad (UF)"},
        color_discrete_sequence=["#1D4ED8"],
    )
    st.plotly_chart(fig_cities, width="stretch")


def render_time_tab(df_orders: pd.DataFrame) -> None:
    """Renderiza el eje 3: evolución temporal de pedidos, facturación y retrasos."""
    st.caption(
        "Grano del dataset: 1 fila = 1 pedido (`order_id`). Filtros activos: Año, Estado (UF) y Estado del pedido."
    )
    if df_orders.empty:
        st.info("No hay pedidos para construir la serie temporal con los filtros actuales.")
        return

    delivered_only = df_orders[_delivered_mask(df_orders)].copy()

    monthly_orders = (
        with_billable_revenue(df_orders)
        .groupby("mes_compra", as_index=False)
        .agg(facturacion=("facturacion", "sum"), pedidos=("order_id", "count"))
        .sort_values("mes_compra")
    )

    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_trace(
        go.Bar(
            x=monthly_orders["mes_compra"],
            y=monthly_orders["facturacion"],
            name="Facturación (R$)",
            marker_color="#3B82F6",
            opacity=0.82,
        ),
        secondary_y=False,
    )
    fig_trend.add_trace(
        go.Scatter(
            x=monthly_orders["mes_compra"],
            y=monthly_orders["pedidos"],
            name="Total pedidos",
            mode="lines+markers",
            line=dict(color="#F97316", width=2.5),
        ),
        secondary_y=True,
    )
    fig_trend.update_layout(
        title="Evolución mensual de facturación y volumen de pedidos",
        xaxis_title="Mes de compra",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_trend.update_yaxes(title_text="Facturación (R$)", secondary_y=False)
    fig_trend.update_yaxes(title_text="Pedidos", secondary_y=True)
    st.plotly_chart(fig_trend, width="stretch")

    if delivered_only.empty:
        st.info("No hay pedidos entregados con fechas completas para calcular retrasos mensuales.")
        return

    monthly_delay = (
        delivered_only.groupby("mes_compra", as_index=False)
        .agg(
            pedidos_entregados=("order_id", "count"),
            retrasados=("es_retraso", "sum"),
            dias_entrega_real_medio=("dias_entrega_real", "mean"),
        )
        .sort_values("mes_compra")
    )
    monthly_delay["pct_retraso"] = (monthly_delay["retrasados"] / monthly_delay["pedidos_entregados"] * 100.0).round(2)

    fig_delay = make_subplots(specs=[[{"secondary_y": True}]])
    fig_delay.add_trace(
        go.Scatter(
            x=monthly_delay["mes_compra"],
            y=monthly_delay["pct_retraso"],
            name="% Entregas con retraso",
            mode="lines+markers",
            line=dict(color="#EF4444", width=2.5),
        ),
        secondary_y=False,
    )
    fig_delay.add_trace(
        go.Scatter(
            x=monthly_delay["mes_compra"],
            y=monthly_delay["dias_entrega_real_medio"],
            name="Días entrega media",
            mode="lines+markers",
            line=dict(color="#0F766E", width=2, dash="dot"),
        ),
        secondary_y=True,
    )
    fig_delay.update_layout(
        title="Tendencia mensual de retrasos y tiempo medio de entrega",
        xaxis_title="Mes de compra",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_delay.update_yaxes(title_text="% Retraso", secondary_y=False)
    fig_delay.update_yaxes(title_text="Días de entrega reales", secondary_y=True)
    st.plotly_chart(fig_delay, width="stretch")


def render_sellers_categories_tab(df_products: pd.DataFrame, df_sellers: pd.DataFrame) -> None:
    """Renderiza el eje 4: categorías de producto y vendedores clave."""
    st.caption(
        "Grano respetado: `catalogo_productos.csv` (1 fila = 1 producto, filtro por Categoría) y "
        "`vendedores.csv` (1 fila = 1 vendedor, filtro por Estado UF)."
    )

    col_cat, col_sel = st.columns(2)

    with col_cat:
        if df_products.empty:
            st.info("No hay productos para la selección de categorías actual.")
        else:
            cat_summary = df_products.groupby("categoria_en", as_index=False).agg(
                ingresos_productos=("ingresos_productos", "sum"),
                unidades_vendidas=("unidades_vendidas", "sum"),
            )
            cat_reviews = _group_weighted_mean(df_products, "categoria_en", "review_score_medio", "num_pedidos")
            cat_summary["review_score_medio"] = cat_summary["categoria_en"].map(cat_reviews).astype(float)
            cat_summary = cat_summary.sort_values("ingresos_productos", ascending=False).head(15)
            fig_cat = px.bar(
                cat_summary.sort_values("ingresos_productos", ascending=True),
                x="ingresos_productos",
                y="categoria_en",
                orientation="h",
                color="review_score_medio",
                color_continuous_scale="Tealgrn",
                title="Top 15 categorías por ingresos de producto",
                labels={
                    "ingresos_productos": "Ingresos productos (R$)",
                    "categoria_en": "Categoría",
                    "review_score_medio": "Reseña media",
                },
            )
            st.plotly_chart(fig_cat, width="stretch")

    with col_sel:
        if df_sellers.empty:
            st.info("No hay vendedores para el filtro de Estado (UF) seleccionado.")
        else:
            top_sellers = df_sellers.sort_values("ingresos_productos", ascending=False).head(15).copy()
            top_sellers["vendedor_label"] = (
                top_sellers["seller_id"].str.slice(0, 8) + " (" + top_sellers["seller_state"] + ")"
            )
            fig_sel = px.bar(
                top_sellers.sort_values("ingresos_productos", ascending=True),
                x="ingresos_productos",
                y="vendedor_label",
                orientation="h",
                color="pct_entregas_retraso",
                color_continuous_scale="OrRd",
                title="Top 15 vendedores por ingresos de producto",
                labels={
                    "ingresos_productos": "Ingresos productos (R$)",
                    "vendedor_label": "Vendedor (ID corto + UF)",
                    "pct_entregas_retraso": "% Retraso",
                },
            )
            st.plotly_chart(fig_sel, width="stretch")

    if not df_sellers.empty:
        active_sellers = df_sellers[df_sellers["num_pedidos"] >= 5].dropna(subset=["pct_entregas_retraso"])
        if not active_sellers.empty:
            fig_scatter = px.scatter(
                active_sellers,
                x="num_pedidos",
                y="pct_entregas_retraso",
                size="ingresos_productos",
                color="review_score_medio",
                color_continuous_scale="RdYlGn",
                hover_data=["seller_id", "seller_city", "seller_state", "unidades_vendidas"],
                title="Desempeño de vendedores (>= 5 pedidos): volumen vs % de retraso",
                labels={
                    "num_pedidos": "Pedidos atendidos",
                    "pct_entregas_retraso": "% Entregas con retraso",
                    "review_score_medio": "Reseña media",
                },
            )
            st.plotly_chart(fig_scatter, width="stretch")


def render_summary_table_tab(
    df_orders: pd.DataFrame,
    df_products: pd.DataFrame,
    df_sellers: pd.DataFrame,
) -> None:
    """Renderiza el Extra P2: tabla resumen ordenable y descargable en CSV."""
    view_choice = st.selectbox(
        "Selecciona la vista resumen a inspeccionar y descargar:",
        options=[
            "Resumen por Estado (UF)",
            "Resumen por Categoría",
            "Top Vendedores",
            "Detalle de Pedidos (muestra hasta 5.000 filas)",
        ],
        key="summary_view_selector",
    )

    if view_choice == "Resumen por Estado (UF)":
        orders_rev = with_billable_revenue(df_orders).assign(es_facturable=_billable_mask(df_orders).astype("int64"))
        summary_df = (
            orders_rev.groupby("customer_state", as_index=False)
            .agg(
                pedidos=("order_id", "count"),
                pedidos_facturables=("es_facturable", "sum"),
                facturacion_total=("facturacion", "sum"),
                retrasos=("es_retraso", "sum"),
            )
            .sort_values("facturacion_total", ascending=False)
        )
        state_reviews = _group_weighted_mean(orders_rev, "customer_state", "review_score_medio", "num_reviews")
        summary_df["resena_media"] = summary_df["customer_state"].map(state_reviews).astype(float)
        summary_df.insert(
            4,
            "ticket_medio",
            (
                summary_df["facturacion_total"]
                / summary_df["pedidos_facturables"].where(summary_df["pedidos_facturables"] > 0)
            ).round(2),
        )
        file_name = "olist_resumen_estados.csv"
    elif view_choice == "Resumen por Categoría":
        summary_df = (
            df_products.groupby("categoria_en", as_index=False)
            .agg(
                productos_catalogo=("product_id", "count"),
                unidades_vendidas=("unidades_vendidas", "sum"),
                ingresos_productos=("ingresos_productos", "sum"),
                ingresos_flete=("ingresos_flete", "sum"),
            )
            .sort_values("ingresos_productos", ascending=False)
        )
        cat_reviews = _group_weighted_mean(df_products, "categoria_en", "review_score_medio", "num_pedidos")
        summary_df["resena_media"] = summary_df["categoria_en"].map(cat_reviews).astype(float)
        file_name = "olist_resumen_categorias.csv"
    elif view_choice == "Top Vendedores":
        summary_df = df_sellers.sort_values("ingresos_productos", ascending=False).head(500).copy()
        file_name = "olist_resumen_vendedores.csv"
    else:
        summary_df = df_orders.sort_values("order_purchase_timestamp", ascending=False).head(5000).copy()
        file_name = "olist_detalle_pedidos_filtrado.csv"

    st.dataframe(summary_df, width="stretch", hide_index=True)
    st.download_button(
        label="⬇️ Descargar tabla en CSV",
        data=summary_df.to_csv(index=False).encode("utf-8"),
        file_name=file_name,
        mime="text/csv",
    )


def main() -> None:
    """Punto de entrada principal de la aplicación Streamlit."""
    st.title("📊 Olist E-Commerce — Dashboard Analítico Automatizado")
    st.markdown(
        "Panel interactivo conectado a los CSV generados por `python main.py` "
        "(respetando el grano de cada dataset y sin inflación por cruces múltiples)."
    )

    output_dir = resolve_output_dir()
    missing_csvs = [spec.output_file for spec in DATASET_SPECS.values() if not (output_dir / spec.output_file).exists()]
    if missing_csvs:
        st.warning(
            "Faltan archivos CSV procesados en "
            f"`{output_dir}` ({', '.join(missing_csvs)}). "
            "Ejecuta primero `python main.py` para extraer y validar los datos desde MySQL."
        )
        st.stop()

    datasets = load_csv_datasets(str(output_dir), csv_fingerprint(output_dir))

    etl_message = st.session_state.pop("etl_success_message", None)
    if etl_message:
        st.sidebar.success(etl_message)
    df_orders = datasets["entregas_retrasos"]
    df_clients = datasets["clientes_actividad"]
    df_products = datasets["catalogo_productos"]
    df_sellers = datasets["vendedores"]

    selected_years, selected_states, selected_statuses, selected_categories = render_sidebar_controls(
        df_orders=df_orders,
        df_products=df_products,
        df_sellers=df_sellers,
    )

    df_orders_filt = apply_order_filters(df_orders, selected_years, selected_states, selected_statuses)
    df_clients_filt = apply_client_filters(df_clients, selected_years, selected_states)
    df_products_filt = apply_product_filters(df_products, selected_categories)
    df_sellers_filt = apply_seller_filters(df_sellers, selected_states)

    kpis = compute_order_kpis(df_orders_filt)
    render_kpi_row(kpis)
    st.divider()

    tab_clients, tab_geo, tab_time, tab_sellers, tab_table = st.tabs(
        [
            "👥 Clientes",
            "🗺️ Geografía",
            "⏱️ Tiempo y Logística",
            "🏪 Vendedores y Categorías",
            "📥 Tabla Resumen",
        ]
    )

    with tab_clients:
        render_clients_tab(df_clients_filt)
    with tab_geo:
        render_geography_tab(df_orders_filt)
    with tab_time:
        render_time_tab(df_orders_filt)
    with tab_sellers:
        render_sellers_categories_tab(df_products_filt, df_sellers_filt)
    with tab_table:
        render_summary_table_tab(df_orders_filt, df_products_filt, df_sellers_filt)


if __name__ == "__main__":
    main()
