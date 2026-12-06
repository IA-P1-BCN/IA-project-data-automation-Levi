"""Dashboard interactivo de Olist en Streamlit + Plotly (diseño ejecutivo Dark Mode)."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from pandas.io.formats.style import Styler
from plotly.subplots import make_subplots
from sqlalchemy.exc import SQLAlchemyError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_config, get_engine, test_connection  # noqa: E402
from src.olist_ETL import DATASET_SPECS, GrainValidationError, run_etl  # noqa: E402

st.set_page_config(
    page_title="Olist Analytics Dashboard",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Paleta ejecutiva Dark Mode (contraste sobrio y jerarquía clara)
PALETTE: dict[str, str] = {
    "bg": "#0B0F19",
    "surface": "#111827",
    "surface_alt": "#0F172A",
    "sidebar_bg": "#0D1321",
    "border": "#1F2937",
    "border_strong": "#334155",
    "grid": "#1F2937",
    "text": "#F1F5F9",
    "text_soft": "#CBD5E1",
    "muted": "#94A3B8",
    "primary": "#3B82F6",
    "primary_soft": "#60A5FA",
    "emerald": "#10B981",
    "cyan": "#06B6D4",
    "amber": "#F59E0B",
    "coral": "#EF4444",
    "land": "#1E293B",
}

FONT_FAMILY = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"

PLOTLY_CONFIG: dict[str, Any] = {
    "displayModeBar": False,
    "responsive": True,
}

PORTUGUESE_LOWER_WORDS = {"de", "da", "do", "das", "dos", "e", "em"}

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


def inject_executive_styles() -> None:
    """Inyecta CSS personalizado y responsive para Dark Mode, KPIs, pestañas y sidebar."""
    st.html(
        f"""
        <style>
        /* Superficie principal y tipografía tabular */
        [data-testid="stAppViewContainer"] {{
            background-color: {PALETTE["bg"]};
            color: {PALETTE["text"]};
            font-family: {FONT_FAMILY};
            overflow-x: hidden;
        }}
        [data-testid="stHeader"] {{
            background-color: rgba(11, 15, 25, 0.85);
            backdrop-filter: blur(8px);
        }}
        [data-testid="stMainBlockContainer"] {{
            gap: 0.5rem;
        }}

        /* Cabecera ejecutiva compacta para aprovechar el viewport */
        [data-testid="stMainBlockContainer"] h1 {{
            font-size: clamp(1.15rem, 1.55vw, 1.48rem);
            line-height: 1.2;
            margin: 0;
            letter-spacing: -0.02em;
        }}
        [data-testid="stMainBlockContainer"] > div > div > [data-testid="stCaptionContainer"] {{
            margin-top: -0.25rem;
            margin-bottom: 0.1rem;
        }}

        /* Barra lateral compacta y diferenciada */
        [data-testid="stSidebar"] {{
            background-color: {PALETTE["sidebar_bg"]};
            border-right: 1px solid {PALETTE["border"]};
        }}
        @media (min-width: 769px) {{
            [data-testid="stSidebar"] {{
                max-width: 268px;
            }}
        }}
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
            gap: 0.45rem;
        }}
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {{
            color: {PALETTE["text"]};
            letter-spacing: -0.01em;
            margin: 0;
        }}

        /* Tarjetas KPI compactas y responsivas */
        [data-testid="stMetric"],
        .st-key-kpi_row_primary [data-testid="stMetric"],
        .st-key-kpi_row_clients [data-testid="stMetric"] {{
            background: linear-gradient(180deg, #131C2E 0%, {PALETTE["surface"]} 100%);
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            /* `border=True` ya añade padding interior: aquí solo un margen fino */
            padding: 0.3rem 0.35rem;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.24);
            transition: border-color 0.18s ease, transform 0.18s ease;
            /* El valor escala con el ancho real de la tarjeta (unidades cqi), no con el viewport */
            container-type: inline-size;
        }}
        [data-testid="stMetric"]:hover {{
            border-color: {PALETTE["border_strong"]};
        }}
        [data-testid="stMetricLabel"] {{
            color: {PALETTE["muted"]};
            font-size: 0.71rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            /* Etiquetas largas en dos líneas en lugar de cortarse con "…" */
            white-space: normal;
            line-height: 1.25;
        }}
        [data-testid="stMetricLabel"] p {{
            white-space: normal;
            overflow: visible;
            text-overflow: clip;
        }}
        [data-testid="stMetricValue"] {{
            color: {PALETTE["text"]};
            font-size: clamp(0.92rem, 9.6cqi, 1.42rem);
            font-variant-numeric: tabular-nums;
            font-weight: 700;
            letter-spacing: -0.02em;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        /* Contenedores visuales para gráficos y tablas */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 0.45rem 0.6rem;
        }}

        /* Pestañas ejecutivas compactas con ajuste responsive */
        [data-baseweb="tab-list"] {{
            gap: 0.25rem;
            flex-wrap: wrap;
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 0.22rem;
            margin-bottom: 0.35rem;
        }}
        [data-baseweb="tab"] {{
            border-radius: 8px;
            padding: 0.36rem 0.82rem;
            color: {PALETTE["muted"]};
            font-size: 0.88rem;
            font-weight: 500;
            transition: background-color 0.15s ease, color 0.15s ease;
        }}
        [data-baseweb="tab"]:hover {{
            color: {PALETTE["text"]};
            background-color: rgba(59, 130, 246, 0.10);
        }}
        [data-baseweb="tab"][aria-selected="true"] {{
            background-color: rgba(59, 130, 246, 0.18);
            color: {PALETTE["text"]};
            font-weight: 600;
            border-bottom: 2px solid {PALETTE["primary"]};
        }}
        [data-baseweb="tab-highlight"] {{
            display: none;
        }}

        /* Tablas y números tabulares */
        [data-testid="stDataFrame"] {{
            font-variant-numeric: tabular-nums;
        }}

        /* Expander metodológico compacto */
        [data-testid="stExpander"] {{
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
        }}

        /* Ajustes responsivos para pantallas medianas y móviles */
        @media (max-width: 1280px) {{
            [data-testid="stMetric"] {{
                padding: 0.25rem 0.3rem;
            }}
            [data-baseweb="tab"] {{
                padding: 0.32rem 0.65rem;
                font-size: 0.83rem;
            }}
        }}
        @media (max-width: 768px) {{
            [data-testid="stVerticalBlockBorderWrapper"] {{
                padding: 0.35rem 0.45rem;
            }}
            [data-baseweb="tab-list"] {{
                gap: 0.2rem;
                padding: 0.2rem;
            }}
            [data-baseweb="tab"] {{
                padding: 0.3rem 0.55rem;
                font-size: 0.8rem;
            }}
        }}
        </style>
        """
    )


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


def format_brl_compact(value: float) -> str:
    """Formatea importes BRL de forma compacta para etiquetas directas sobre barras."""
    abs_val = abs(value)
    if abs_val >= 1_000_000:
        return f"R$ {value / 1_000_000:,.2f} M".replace(",", "X").replace(".", ",").replace("X", ".")
    if abs_val >= 1_000:
        return f"R$ {value / 1_000:,.1f} mil".replace(",", "X").replace(".", ",").replace("X", ".")
    return format_brl(value)


def format_int(value: int) -> str:
    """Formatea enteros con separador de miles '.'."""
    return f"{value:,}".replace(",", ".")


def format_pct(value: float) -> str:
    """Formatea porcentajes con 2 decimales y coma decimal."""
    return f"{value:.2f} %".replace(".", ",")


def format_score(value: float) -> str:
    """Formatea una reseña media sobre 5 con coma decimal (p. ej. `4,09 / 5,0`)."""
    return f"{value:.2f}".replace(".", ",") + " / 5,0"


def format_city_title(city: str) -> str:
    """Convierte nombres de ciudad en minúsculas a Title Case respetando preposiciones."""
    words = str(city).strip().split()
    formatted: list[str] = []
    for idx, word in enumerate(words):
        lower = word.lower()
        if idx > 0 and lower in PORTUGUESE_LOWER_WORDS:
            formatted.append(lower)
        else:
            formatted.append(lower.capitalize())
    return " ".join(formatted)


def format_category_label(category: str) -> str:
    """Convierte categorías `snake_case` a etiquetas legibles en Title Case."""
    words = str(category).strip().replace("_", " ").split()
    return " ".join(word.capitalize() for word in words)


COLORBAR_BOTTOM_MARGIN = 80


def horizontal_colorbar(title: str) -> dict[str, Any]:
    """Barra de color horizontal bajo el título del eje X (requiere `COLORBAR_BOTTOM_MARGIN`).

    En vertical, a la derecha, tapaba las etiquetas de valor de las barras en pantallas de 1366 px.
    """
    return dict(
        title=dict(text=title, side="right", font=dict(color=PALETTE["muted"], size=10)),
        orientation="h",
        # Longitud fija en píxeles: en barras horizontales el área de trazado es estrecha (las
        # etiquetas del eje Y ocupan la izquierda) y una fracción la dejaría ilegible
        x=0.5,
        xanchor="center",
        y=-0.19,
        yanchor="top",
        lenmode="pixels",
        len=150,
        thickness=8,
        tickfont=dict(color=PALETTE["muted"], size=9),
    )


def apply_executive_plotly_layout(
    fig: go.Figure,
    title: str,
    *,
    height: int = 380,
    show_legend: bool = False,
    legend_top_left: bool = False,
    margin: dict[str, int] | None = None,
) -> go.Figure:
    """Aplica la plantilla visual ejecutiva Dark Mode y autoajuste a cualquier figura Plotly."""
    # Con leyenda arriba, el margen superior aloja título (fila 1) y leyenda (fila 2) sin solaparse
    resolved_margin = margin or dict(l=12, r=16, t=68 if legend_top_left else 40, b=16)
    legend_cfg = (
        dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color=PALETTE["text_soft"]),
            title_text="",
        )
        if legend_top_left
        else dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color=PALETTE["text_soft"]),
            title_text="",
        )
    )

    fig.update_layout(
        template="plotly_dark",
        autosize=True,
        # Coma decimal y punto de miles en ejes y tooltips, igual que las tarjetas KPI (es-ES / pt-BR)
        separators=",.",
        title=dict(
            text=title,
            x=0,
            xanchor="left",
            # Título anclado al borde superior de la figura: la leyenda horizontal queda debajo
            yref="container",
            y=1.0,
            yanchor="top",
            pad=dict(t=10),
            font=dict(size=14, color=PALETTE["text"], family=FONT_FAMILY),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY, size=11, color=PALETTE["text_soft"]),
        height=height,
        margin=resolved_margin,
        showlegend=show_legend,
        legend=legend_cfg,
        hoverlabel=dict(
            bgcolor=PALETTE["surface_alt"],
            bordercolor=PALETTE["border_strong"],
            font=dict(color=PALETTE["text"], size=12, family=FONT_FAMILY),
        ),
    )
    fig.update_xaxes(
        gridcolor=PALETTE["grid"],
        linecolor=PALETTE["border_strong"],
        zeroline=False,
        tickfont=dict(color=PALETTE["muted"], size=10),
        title_font=dict(color=PALETTE["text_soft"], size=11),
    )
    fig.update_yaxes(
        gridcolor=PALETTE["grid"],
        linecolor=PALETTE["border_strong"],
        zeroline=False,
        automargin=True,
        tickfont=dict(color=PALETTE["muted"], size=10),
        title_font=dict(color=PALETTE["text_soft"], size=11),
    )
    return fig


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
# Un mes entra en las series temporales si tiene al menos este % del volumen mensual mediano
MIN_MONTH_VOLUME_SHARE = 0.05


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
    st.sidebar.markdown("### :material/tune: Filtros globales")
    st.sidebar.caption("Deja un filtro vacío para incluir todos los registros.")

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
        placeholder="Todos los años",
    )
    selected_states = st.sidebar.multiselect(
        "Estado (UF)",
        options=states_options,
        default=[],
        key="filter_states",
        placeholder="Todos los estados",
        help="Filtra pedidos y clientes por el estado del cliente, y vendedores por el estado del vendedor.",
    )
    selected_statuses = st.sidebar.multiselect(
        "Estado del pedido",
        options=status_options,
        default=[],
        key="filter_statuses",
        placeholder="Todos los estados",
    )
    selected_categories = st.sidebar.multiselect(
        "Categoría de producto",
        options=category_options,
        default=[],
        key="filter_categories",
        placeholder="Todas las categorías",
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### :material/sync: Automatización ETL")
    st.sidebar.caption("Extrae desde MySQL, valida el grano y actualiza los CSV.")
    if st.sidebar.button("Re-ejecutar ETL", icon=":material/refresh:", width="stretch", key="btn_rerun_etl"):
        with st.sidebar:
            with st.spinner("Ejecutando extracción y validación de grano desde MySQL..."):
                engine = None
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
                    duration = _format_decimal_es(report["duration_seconds"], 2)
                    st.session_state["etl_success_message"] = f"ETL actualizado en {duration} s."
                    st.rerun()
                finally:
                    # Cada clic crea un Engine nuevo: cerrar su pool evita acumular conexiones abiertas a MySQL
                    if engine is not None:
                        engine.dispose()

    with st.sidebar:
        render_methodology_expander()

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
    """Renderiza los 5 KPIs principales en una cuadrícula responsive `st.grid`."""
    kpi_grid = st.grid(5, min_column_width=165, gap="small", key="kpi_row_primary")
    kpi_grid.metric(
        "Facturación total",
        format_brl(float(kpis["facturacion_total"])),
        border=True,
        height="stretch",
        help="Pagos de pedidos no cancelados ni marcados como no disponibles.",
    )
    kpi_grid.metric(
        "Total de pedidos",
        format_int(int(kpis["total_pedidos"])),
        border=True,
        height="stretch",
        help="Conteo único de pedidos (`order_id`) tras aplicar filtros.",
    )
    kpi_grid.metric(
        "Ticket medio (AOV)",
        format_brl(float(kpis["ticket_medio"])),
        border=True,
        height="stretch",
        help="Facturación entre pedidos no cancelados ni no disponibles.",
    )
    kpi_grid.metric(
        "% Entregas con retraso",
        format_pct(float(kpis["pct_retraso"])),
        border=True,
        height="stretch",
        help="Pedidos entregados después de la fecha estimada sobre el total entregado con fechas completas.",
    )
    kpi_grid.metric(
        "Reseña media",
        format_score(float(kpis["review_score_medio"])),
        border=True,
        height="stretch",
        help="Promedio ponderado por `num_reviews` sobre pedidos evaluados.",
    )


def render_methodology_expander() -> None:
    """Agrupa las notas técnicas de grano y alcance de filtros en un expander discreto."""
    with st.expander("Notas metodológicas y granularidad", icon=":material/info:", expanded=False):
        st.markdown(
            "\n".join(
                [
                    "Cada pestaña respeta estrictamente el grano de su dataset procesado para evitar "
                    "inflación por cruces múltiples:",
                    "- **Pedidos (`entregas_retrasos.csv`, 1 fila = 1 `order_id`):** alimenta los 5 KPIs "
                    "globales, Geografía y Tiempo y Logística. Filtros activos: *Año de compra*, "
                    "*Estado (UF)* y *Estado del pedido*. Facturación y AOV excluyen `canceled` y `unavailable`.",
                    "- **Clientes (`clientes_actividad.csv`, 1 fila = 1 `customer_unique_id`):** alimenta "
                    "la pestaña Clientes. Filtros activos: *Año primera compra* y *Estado (UF)*.",
                    "- **Productos (`catalogo_productos.csv`, 1 fila = 1 `product_id`):** alimenta el "
                    "ranking de categorías (sin cruzar con `order_payments`). "
                    "Filtro activo: *Categoría de producto*.",
                    "- **Vendedores (`vendedores.csv`, 1 fila = 1 `seller_id`):** alimenta el desempeño de "
                    "vendedores (sin cruzar con `order_payments`). Filtro activo: *Estado (UF)*.",
                ]
            )
        )


def render_clients_tab(df_clients: pd.DataFrame) -> None:
    """Renderiza el eje 1: comportamiento y recurrencia de clientes."""
    if df_clients.empty:
        st.info("No hay datos de clientes para la combinación de filtros seleccionada.", icon=":material/info:")
        return

    total_clientes = int(len(df_clients))
    recurrentes = int((df_clients["es_cliente_recurrente"] == 1).sum())
    tasa_recurrencia = (recurrentes / total_clientes * 100.0) if total_clientes > 0 else 0.0
    gasto_series = df_clients["gasto_total"].fillna(0.0).astype(float)
    gasto_medio_cliente = float(gasto_series.mean())
    gasto_mediana_cliente = float(gasto_series.median())

    clients_kpi_grid = st.grid(3, min_column_width=170, gap="small", key="kpi_row_clients")
    clients_kpi_grid.metric("Clientes únicos", format_int(total_clientes), border=True, height="stretch")
    clients_kpi_grid.metric("Tasa de recurrencia", format_pct(tasa_recurrencia), border=True, height="stretch")
    clients_kpi_grid.metric("Gasto medio acumulado", format_brl(gasto_medio_cliente), border=True, height="stretch")

    charts_grid = st.grid(2, min_column_width=360, gap="small")
    with charts_grid.cell():
        with st.container(border=True, height="stretch"):
            rec_df = pd.DataFrame(
                {
                    "Segmento": ["Compra única (1 pedido)", "Recurrente (>1 pedido)"],
                    "Clientes": [total_clientes - recurrentes, recurrentes],
                }
            )
            rec_df["clientes_fmt"] = rec_df["Clientes"].astype(int).map(format_int)
            fig_rec = px.pie(
                rec_df,
                names="Segmento",
                values="Clientes",
                hole=0.64,
                custom_data=["clientes_fmt"],
                color="Segmento",
                color_discrete_map={
                    "Compra única (1 pedido)": PALETTE["primary"],
                    "Recurrente (>1 pedido)": PALETTE["emerald"],
                },
            )
            fig_rec.update_traces(
                textposition="inside",
                textinfo="percent",
                textfont=dict(size=11, color=PALETTE["text"]),
                marker=dict(line=dict(color=PALETTE["surface"], width=2)),
                hovertemplate=(
                    "<b>%{label}</b><br>Clientes: %{customdata[0]}<br>Participación: %{percent:.2%}<extra></extra>"
                ),
            )
            apply_executive_plotly_layout(
                fig_rec,
                "Clientes únicos vs recurrentes",
                height=355,
                show_legend=True,
                legend_top_left=True,
            )
            fig_rec.update_layout(
                annotations=[
                    dict(
                        text=(
                            f"<b>{format_int(total_clientes)}</b><br>"
                            f"<span style='font-size:11px;color:{PALETTE['muted']}'>"
                            f"100% ({tasa_recurrencia:.2f}% rec.)</span>"
                        ),
                        x=0.5,
                        y=0.5,
                        xref="paper",
                        yref="paper",
                        showarrow=False,
                        font=dict(size=16, color=PALETTE["text"], family=FONT_FAMILY),
                    )
                ]
            )
            st.plotly_chart(
                fig_rec,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt="Distribución de clientes únicos frente a clientes recurrentes",
            )

    with charts_grid.cell():
        with st.container(border=True, height="stretch"):
            gasto_p99 = float(gasto_series.quantile(0.99)) if total_clientes > 10 else float(gasto_series.max())
            df_hist = df_clients[gasto_series <= max(gasto_p99, 1.0)]
            fig_hist = px.histogram(
                df_hist,
                x="gasto_total",
                nbins=35,
                labels={"gasto_total": "Gasto acumulado por cliente (R$)", "count": "Clientes"},
                color_discrete_sequence=[PALETTE["primary"]],
            )
            fig_hist.update_traces(
                marker_line_color=PALETTE["bg"],
                marker_line_width=1,
                opacity=0.88,
                hovertemplate="Rango de gasto: R$ %{x:,.2f}<br>Clientes: %{y:,}<extra></extra>",
            )
            apply_executive_plotly_layout(
                fig_hist,
                "Gasto acumulado por cliente (hasta P99)",
                height=355,
            )
            fig_hist.update_layout(yaxis_title="Número de clientes", bargap=0.06)

            # Líneas de referencia ejecutivas: Media y Mediana
            mean_anchor = "left" if gasto_medio_cliente >= gasto_mediana_cliente else "right"
            median_anchor = "right" if mean_anchor == "left" else "left"
            fig_hist.add_vline(
                x=gasto_medio_cliente,
                line_dash="dash",
                line_color=PALETTE["emerald"],
                line_width=2,
            )
            fig_hist.add_annotation(
                x=gasto_medio_cliente,
                y=0.97,
                yref="paper",
                text=f"Media: {format_brl(gasto_medio_cliente)}",
                showarrow=False,
                xanchor=mean_anchor,
                xshift=6 if mean_anchor == "left" else -6,
                font=dict(size=11, color=PALETTE["emerald"], family=FONT_FAMILY),
                bgcolor="rgba(11, 15, 25, 0.78)",
                borderpad=3,
            )
            fig_hist.add_vline(
                x=gasto_mediana_cliente,
                line_dash="dot",
                line_color=PALETTE["amber"],
                line_width=2,
            )
            fig_hist.add_annotation(
                x=gasto_mediana_cliente,
                y=0.84,
                yref="paper",
                text=f"Mediana: {format_brl(gasto_mediana_cliente)}",
                showarrow=False,
                xanchor=median_anchor,
                xshift=6 if median_anchor == "left" else -6,
                font=dict(size=11, color=PALETTE["amber"], family=FONT_FAMILY),
                bgcolor="rgba(11, 15, 25, 0.78)",
                borderpad=3,
            )
            st.plotly_chart(
                fig_hist,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt="Histograma de gasto acumulado por cliente con líneas de media y mediana",
            )


def render_geography_tab(df_orders: pd.DataFrame) -> None:
    """Renderiza el eje 2: distribución geográfica + mapa Dark Mode de Brasil por estado."""
    if df_orders.empty:
        st.info(
            "No hay pedidos para mostrar la distribución geográfica con los filtros actuales.", icon=":material/info:"
        )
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

    geo_grid = st.grid(3, min_column_width=305, gap="small")
    with geo_grid.cell():
        with st.container(border=True, height="stretch"):
            top_states = state_summary.head(15).sort_values("facturacion", ascending=True).copy()
            top_states["facturacion_short"] = top_states["facturacion"].astype(float).map(format_brl_compact)
            top_states["facturacion_brl"] = top_states["facturacion"].astype(float).map(format_brl)
            top_states["pedidos_fmt"] = top_states["pedidos"].astype(int).map(format_int)
            top_states["pct_retraso_fmt"] = top_states["pct_retraso"].astype(float).map(format_pct)

            fig_states = px.bar(
                top_states,
                x="facturacion",
                y="customer_state",
                orientation="h",
                text="facturacion_short",
                color="pct_retraso",
                custom_data=["pedidos_fmt", "facturacion_brl", "pct_retraso_fmt"],
                color_continuous_scale=[PALETTE["emerald"], PALETTE["primary"], PALETTE["amber"], PALETTE["coral"]],
                labels={
                    "facturacion": "Facturación (R$)",
                    "customer_state": "Estado (UF)",
                    "pct_retraso": "% Retraso",
                },
            )
            fig_states.update_traces(
                textposition="outside",
                cliponaxis=False,
                textfont=dict(size=10, color=PALETTE["text_soft"]),
                hovertemplate=(
                    "<b>Estado: %{y}</b><br>"
                    "Facturación: %{customdata[1]}<br>"
                    "Pedidos: %{customdata[0]}<br>"
                    "% Retraso: %{customdata[2]}<extra></extra>"
                ),
            )
            max_state_rev = float(top_states["facturacion"].max()) if not top_states.empty else 1.0
            apply_executive_plotly_layout(
                fig_states,
                "Top 15 estados (UF) por facturación",
                height=410,
                margin=dict(l=8, r=56, t=42, b=16),
            )
            fig_states.update_xaxes(range=[0, max(max_state_rev * 1.24, 1.0)])
            fig_states.update_yaxes(showgrid=False, title_text="")
            fig_states.update_coloraxes(
                colorbar=dict(
                    title="% Ret.",
                    thickness=10,
                    len=0.68,
                    tickfont=dict(color=PALETTE["muted"], size=9),
                )
            )
            st.plotly_chart(
                fig_states,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt="Top 15 estados brasileños por facturación coloreados por porcentaje de retraso",
            )

    with geo_grid.cell():
        with st.container(border=True, height="stretch"):
            map_df = state_summary.copy()
            map_df["estado_nombre"] = map_df["customer_state"].map(
                lambda uf: BRAZIL_UF_COORDS.get(uf, (uf, None, None))[0]
            )
            map_df["lat"] = map_df["customer_state"].map(lambda uf: BRAZIL_UF_COORDS.get(uf, (uf, None, None))[1])
            map_df["lon"] = map_df["customer_state"].map(lambda uf: BRAZIL_UF_COORDS.get(uf, (uf, None, None))[2])
            map_df = map_df.dropna(subset=["lat", "lon"])

            map_df["facturacion_brl"] = map_df["facturacion"].astype(float).map(format_brl)
            map_df["pedidos_fmt"] = map_df["pedidos"].astype(int).map(format_int)
            map_df["pct_retraso_fmt"] = map_df["pct_retraso"].astype(float).map(format_pct)

            fig_map = px.scatter_geo(
                map_df,
                lat="lat",
                lon="lon",
                size="facturacion",
                color="facturacion",
                hover_name="estado_nombre",
                custom_data=["customer_state", "pedidos_fmt", "facturacion_brl", "pct_retraso_fmt"],
                color_continuous_scale=["#1E3A8A", "#2563EB", "#3B82F6", "#38BDF8", "#7DD3FC"],
                size_max=34,
            )
            fig_map.update_traces(
                marker=dict(line=dict(color=PALETTE["bg"], width=1.2), opacity=0.9),
                hovertemplate=(
                    "<b>%{hovertext}</b> (%{customdata[0]})<br>"
                    "Pedidos: %{customdata[1]}<br>"
                    "Facturación: %{customdata[2]}<br>"
                    "% Retraso: %{customdata[3]}<extra></extra>"
                ),
            )
            fig_map.update_geos(
                scope="south america",
                bgcolor="rgba(0,0,0,0)",
                showcountries=True,
                countrycolor="#334155",
                showsubunits=True,
                subunitcolor="#334155",
                showcoastlines=True,
                coastlinecolor="#334155",
                showland=True,
                landcolor="#1E293B",
                showocean=True,
                oceancolor="#0B0F19",
                showlakes=True,
                lakecolor="#0B0F19",
                framecolor=PALETTE["border"],
                framewidth=1,
                lataxis_range=[-34, 6],
                lonaxis_range=[-75, -32],
            )
            apply_executive_plotly_layout(
                fig_map,
                "Mapa: facturación por estado (UF)",
                height=410,
                margin=dict(l=6, r=6, t=42, b=6),
            )
            fig_map.update_coloraxes(
                colorbar=dict(
                    title="R$",
                    thickness=10,
                    len=0.68,
                    tickfont=dict(color=PALETTE["muted"], size=9),
                )
            )
            st.plotly_chart(
                fig_map,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt="Mapa de burbujas de Brasil en modo oscuro con facturación por estado",
            )

    with geo_grid.cell():
        with st.container(border=True, height="stretch"):
            city_summary = (
                orders_geo.groupby(["customer_city", "customer_state"], as_index=False)
                .agg(facturacion=("facturacion", "sum"), pedidos=("order_id", "count"))
                .sort_values("facturacion", ascending=False)
                .head(15)
            )
            city_summary["ciudad_uf"] = (
                city_summary["customer_city"].map(format_city_title) + " (" + city_summary["customer_state"] + ")"
            )
            city_plot = city_summary.sort_values("facturacion", ascending=True).copy()
            city_plot["facturacion_short"] = city_plot["facturacion"].astype(float).map(format_brl_compact)
            city_plot["facturacion_brl"] = city_plot["facturacion"].astype(float).map(format_brl)
            city_plot["pedidos_fmt"] = city_plot["pedidos"].astype(int).map(format_int)

            fig_cities = px.bar(
                city_plot,
                x="facturacion",
                y="ciudad_uf",
                orientation="h",
                text="facturacion_short",
                custom_data=["pedidos_fmt", "facturacion_brl"],
                labels={"facturacion": "Facturación (R$)", "ciudad_uf": "Ciudad (UF)"},
                color_discrete_sequence=[PALETTE["primary"]],
            )
            fig_cities.update_traces(
                textposition="outside",
                cliponaxis=False,
                textfont=dict(size=10, color=PALETTE["text_soft"]),
                hovertemplate=(
                    "<b>%{y}</b><br>Facturación: %{customdata[1]}<br>Pedidos: %{customdata[0]}<extra></extra>"
                ),
            )
            max_city_rev = float(city_plot["facturacion"].max()) if not city_plot.empty else 1.0
            apply_executive_plotly_layout(
                fig_cities,
                "Top 15 ciudades por facturación",
                height=410,
                margin=dict(l=8, r=62, t=42, b=16),
            )
            fig_cities.update_xaxes(range=[0, max(max_city_rev * 1.24, 1.0)])
            fig_cities.update_yaxes(showgrid=False, title_text="")
            st.plotly_chart(
                fig_cities,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt="Top 15 ciudades brasileñas por facturación con etiquetas directas",
            )


def render_time_tab(df_orders: pd.DataFrame) -> None:
    """Renderiza el eje 3: evolución temporal de pedidos, facturación y retrasos."""
    if df_orders.empty:
        st.info("No hay pedidos para construir la serie temporal con los filtros actuales.", icon=":material/info:")
        return

    monthly_orders = (
        with_billable_revenue(df_orders)
        .groupby("mes_compra", as_index=False)
        .agg(facturacion=("facturacion", "sum"), pedidos=("order_id", "count"))
        .sort_values("mes_compra")
    )
    # Los meses de arranque y cierre del dataset (sep–dic 2016, sep–oct 2018) tienen un puñado de
    # pedidos: su % de retraso salta a 0 % o 100 % y distorsiona la tendencia. Se ocultan los meses
    # con menos del 5 % del volumen mediano y se indica cuáles en una nota bajo los gráficos.
    min_orders = max(1.0, MIN_MONTH_VOLUME_SHARE * float(monthly_orders["pedidos"].median()))
    sparse_months = monthly_orders.loc[monthly_orders["pedidos"] < min_orders, "mes_compra"].tolist()
    monthly_orders = monthly_orders[~monthly_orders["mes_compra"].isin(sparse_months)]
    delivered_only = df_orders[_delivered_mask(df_orders) & ~df_orders["mes_compra"].isin(sparse_months)].copy()
    monthly_orders["facturacion_brl"] = monthly_orders["facturacion"].astype(float).map(format_brl)
    monthly_orders["pedidos_fmt"] = monthly_orders["pedidos"].astype(int).map(format_int)

    time_grid = st.grid(2, min_column_width=400, gap="small")
    with time_grid.cell():
        with st.container(border=True, height="stretch"):
            fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
            fig_trend.add_trace(
                go.Bar(
                    x=monthly_orders["mes_compra"],
                    y=monthly_orders["facturacion"],
                    name="Facturación (R$)",
                    marker=dict(color=PALETTE["primary"], line=dict(width=0)),
                    opacity=0.74,
                    customdata=monthly_orders[["facturacion_brl"]],
                    hovertemplate="Mes: %{x}<br>Facturación: %{customdata[0]}<extra></extra>",
                ),
                secondary_y=False,
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=monthly_orders["mes_compra"],
                    y=monthly_orders["pedidos"],
                    name="Total pedidos",
                    mode="lines+markers",
                    line=dict(color=PALETTE["emerald"], width=2.8, shape="spline"),
                    marker=dict(size=6, color=PALETTE["emerald"], line=dict(color=PALETTE["bg"], width=1.2)),
                    customdata=monthly_orders[["pedidos_fmt"]],
                    hovertemplate="Mes: %{x}<br>Pedidos: %{customdata[0]}<extra></extra>",
                ),
                secondary_y=True,
            )
            apply_executive_plotly_layout(
                fig_trend,
                "Facturación y pedidos por mes",
                height=410,
                show_legend=True,
                legend_top_left=True,
            )
            fig_trend.update_layout(xaxis_title="Mes de compra", hovermode="x unified")
            fig_trend.update_yaxes(title_text="Facturación (R$)", secondary_y=False)
            fig_trend.update_yaxes(title_text="Pedidos", secondary_y=True, showgrid=False)
            st.plotly_chart(
                fig_trend,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt="Serie temporal mensual de facturación en barras y volumen de pedidos en línea suavizada",
            )

    with time_grid.cell():
        with st.container(border=True, height="stretch"):
            if delivered_only.empty:
                st.info(
                    "No hay pedidos entregados con fechas completas para calcular retrasos mensuales.",
                    icon=":material/info:",
                )
            else:
                monthly_delay = (
                    delivered_only.groupby("mes_compra", as_index=False)
                    .agg(
                        pedidos_entregados=("order_id", "count"),
                        retrasados=("es_retraso", "sum"),
                        dias_entrega_real_medio=("dias_entrega_real", "mean"),
                    )
                    .sort_values("mes_compra")
                )
                monthly_delay["pct_retraso"] = (
                    monthly_delay["retrasados"] / monthly_delay["pedidos_entregados"] * 100.0
                ).round(2)
                monthly_delay["pct_retraso_fmt"] = monthly_delay["pct_retraso"].astype(float).map(format_pct)
                monthly_delay["entregados_fmt"] = monthly_delay["pedidos_entregados"].astype(int).map(format_int)

                fig_delay = make_subplots(specs=[[{"secondary_y": True}]])
                fig_delay.add_trace(
                    go.Scatter(
                        x=monthly_delay["mes_compra"],
                        y=monthly_delay["pct_retraso"],
                        name="% Entregas con retraso",
                        mode="lines+markers",
                        line=dict(color=PALETTE["coral"], width=2.8, shape="spline"),
                        marker=dict(size=6, color=PALETTE["coral"], line=dict(color=PALETTE["bg"], width=1.2)),
                        fill="tozeroy",
                        fillcolor="rgba(239, 68, 68, 0.08)",
                        customdata=monthly_delay[["pct_retraso_fmt", "entregados_fmt"]],
                        hovertemplate=(
                            "Mes: %{x}<br>Retraso: %{customdata[0]} (%{customdata[1]} entregados)<extra></extra>"
                        ),
                    ),
                    secondary_y=False,
                )
                fig_delay.add_trace(
                    go.Scatter(
                        x=monthly_delay["mes_compra"],
                        y=monthly_delay["dias_entrega_real_medio"],
                        name="Días entrega media",
                        mode="lines+markers",
                        line=dict(color=PALETTE["amber"], width=2.4, dash="dot", shape="spline"),
                        marker=dict(size=5, color=PALETTE["amber"], line=dict(color=PALETTE["bg"], width=1)),
                        hovertemplate="Mes: %{x}<br>Entrega media: %{y:.2f} días<extra></extra>",
                    ),
                    secondary_y=True,
                )
                apply_executive_plotly_layout(
                    fig_delay,
                    "Retrasos y días de entrega por mes",
                    height=410,
                    show_legend=True,
                    legend_top_left=True,
                )
                fig_delay.update_layout(xaxis_title="Mes de compra", hovermode="x unified")
                fig_delay.update_yaxes(title_text="% Retraso", secondary_y=False)
                fig_delay.update_yaxes(title_text="Días de entrega reales", secondary_y=True, showgrid=False)
                st.plotly_chart(
                    fig_delay,
                    width="stretch",
                    theme=None,
                    config=PLOTLY_CONFIG,
                    alt="Tendencia mensual del porcentaje de entregas con retraso y días medios de entrega",
                )

    if sparse_months:
        st.caption(
            f"Se ocultan {len(sparse_months)} meses con volumen residual (menos de {format_int(round(min_orders))} "
            f"pedidos): {', '.join(sparse_months)}. Siguen incluidos en los KPI y en la tabla resumen."
        )


def render_sellers_categories_tab(df_products: pd.DataFrame, df_sellers: pd.DataFrame) -> None:
    """Renderiza el eje 4: categorías de producto y vendedores clave."""
    active_sellers = (
        df_sellers[df_sellers["num_pedidos"] >= 5].dropna(subset=["pct_entregas_retraso"]).copy()
        if not df_sellers.empty
        else pd.DataFrame()
    )
    has_scatter = not active_sellers.empty
    sellers_grid = st.grid(3 if has_scatter else 2, min_column_width=305 if has_scatter else 340, gap="small")

    with sellers_grid.cell():
        with st.container(border=True, height="stretch"):
            if df_products.empty:
                st.info("No hay productos para la selección de categorías actual.", icon=":material/info:")
            else:
                cat_summary = df_products.groupby("categoria_en", as_index=False).agg(
                    ingresos_productos=("ingresos_productos", "sum"),
                    unidades_vendidas=("unidades_vendidas", "sum"),
                )
                cat_reviews = _group_weighted_mean(df_products, "categoria_en", "review_score_medio", "num_pedidos")
                cat_summary["review_score_medio"] = cat_summary["categoria_en"].map(cat_reviews).astype(float)
                cat_plot = (
                    cat_summary.sort_values("ingresos_productos", ascending=False)
                    .head(15)
                    .sort_values("ingresos_productos", ascending=True)
                    .copy()
                )
                cat_plot["categoria_label"] = cat_plot["categoria_en"].map(format_category_label)
                cat_plot["ingresos_short"] = cat_plot["ingresos_productos"].astype(float).map(format_brl_compact)
                cat_plot["ingresos_brl"] = cat_plot["ingresos_productos"].astype(float).map(format_brl)
                cat_plot["unidades_fmt"] = cat_plot["unidades_vendidas"].astype(int).map(format_int)

                fig_cat = px.bar(
                    cat_plot,
                    x="ingresos_productos",
                    y="categoria_en",
                    orientation="h",
                    text="ingresos_short",
                    color="review_score_medio",
                    custom_data=["categoria_label", "ingresos_brl", "unidades_fmt"],
                    color_continuous_scale=[PALETTE["coral"], PALETTE["amber"], PALETTE["emerald"], PALETTE["cyan"]],
                    labels={
                        "ingresos_productos": "Ingresos productos (R$)",
                        "categoria_en": "Categoría",
                        "review_score_medio": "Reseña media",
                    },
                )
                fig_cat.update_traces(
                    textposition="outside",
                    cliponaxis=False,
                    textfont=dict(size=10, color=PALETTE["text_soft"]),
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Ingresos: %{customdata[1]}<br>"
                        "Unidades: %{customdata[2]}<br>"
                        "Reseña media: %{marker.color:.2f} / 5,0<extra></extra>"
                    ),
                )
                max_cat_rev = float(cat_plot["ingresos_productos"].max()) if not cat_plot.empty else 1.0
                apply_executive_plotly_layout(
                    fig_cat,
                    "Top 15 categorías por ingresos",
                    height=410,
                    margin=dict(l=8, r=58, t=42, b=COLORBAR_BOTTOM_MARGIN),
                )
                fig_cat.update_xaxes(range=[0, max(max_cat_rev * 1.24, 1.0)])
                # Mantiene `categoria_en` como valor interno (compatibilidad de tests) y muestra Title Case sin `_`
                fig_cat.update_yaxes(
                    showgrid=False,
                    title_text="",
                    tickmode="array",
                    tickvals=cat_plot["categoria_en"].tolist(),
                    ticktext=cat_plot["categoria_label"].tolist(),
                )
                fig_cat.update_coloraxes(colorbar=horizontal_colorbar("Reseña"))
                st.plotly_chart(
                    fig_cat,
                    width="stretch",
                    theme=None,
                    config=PLOTLY_CONFIG,
                    alt="Top 15 categorías por ingresos de producto coloreadas por reseña media",
                )

    with sellers_grid.cell():
        with st.container(border=True, height="stretch"):
            if df_sellers.empty:
                st.info("No hay vendedores para el filtro de Estado (UF) seleccionado.", icon=":material/info:")
            else:
                top_sellers = (
                    df_sellers.sort_values("ingresos_productos", ascending=False)
                    .head(15)
                    .sort_values("ingresos_productos", ascending=True)
                    .copy()
                )
                top_sellers["vendedor_label"] = (
                    top_sellers["seller_id"].str.slice(0, 8) + " (" + top_sellers["seller_state"] + ")"
                )
                top_sellers["ingresos_short"] = top_sellers["ingresos_productos"].astype(float).map(format_brl_compact)
                top_sellers["ingresos_brl"] = top_sellers["ingresos_productos"].astype(float).map(format_brl)
                top_sellers["ciudad_title"] = top_sellers["seller_city"].fillna("").map(format_city_title)
                top_sellers["pedidos_fmt"] = top_sellers["num_pedidos"].astype(int).map(format_int)
                top_sellers["unidades_fmt"] = top_sellers["unidades_vendidas"].astype(int).map(format_int)
                top_sellers["pct_retraso_fmt"] = (
                    top_sellers["pct_entregas_retraso"].fillna(0.0).astype(float).map(format_pct)
                )

                fig_sel = px.bar(
                    top_sellers,
                    x="ingresos_productos",
                    y="vendedor_label",
                    orientation="h",
                    text="ingresos_short",
                    color="pct_entregas_retraso",
                    custom_data=[
                        "seller_id",
                        "ciudad_title",
                        "seller_state",
                        "ingresos_brl",
                        "pedidos_fmt",
                        "unidades_fmt",
                        "pct_retraso_fmt",
                    ],
                    color_continuous_scale=[PALETTE["emerald"], PALETTE["amber"], PALETTE["coral"]],
                    labels={
                        "ingresos_productos": "Ingresos productos (R$)",
                        "vendedor_label": "Vendedor (ID corto + UF)",
                        "pct_entregas_retraso": "% Retraso",
                    },
                )
                fig_sel.update_traces(
                    textposition="outside",
                    cliponaxis=False,
                    textfont=dict(size=10, color=PALETTE["text_soft"]),
                    hovertemplate=(
                        "<b>ID: %{customdata[0]}</b><br>"
                        "Ubicación: %{customdata[1]} (%{customdata[2]})<br>"
                        "Facturación productos: %{customdata[3]}<br>"
                        "Pedidos: %{customdata[4]} · Unidades: %{customdata[5]}<br>"
                        "% Retraso: %{customdata[6]}<extra></extra>"
                    ),
                )
                max_sel_rev = float(top_sellers["ingresos_productos"].max()) if not top_sellers.empty else 1.0
                apply_executive_plotly_layout(
                    fig_sel,
                    "Top 15 vendedores por ingresos",
                    height=410,
                    margin=dict(l=8, r=58, t=42, b=COLORBAR_BOTTOM_MARGIN),
                )
                fig_sel.update_xaxes(range=[0, max(max_sel_rev * 1.24, 1.0)])
                fig_sel.update_yaxes(showgrid=False, title_text="")
                fig_sel.update_coloraxes(colorbar=horizontal_colorbar("% Ret."))
                st.plotly_chart(
                    fig_sel,
                    width="stretch",
                    theme=None,
                    config=PLOTLY_CONFIG,
                    alt="Top 15 vendedores por ingresos de producto con tooltip completo",
                )

    if has_scatter:
        with sellers_grid.cell():
            with st.container(border=True, height="stretch"):
                active_sellers["ciudad_title"] = active_sellers["seller_city"].fillna("").map(format_city_title)
                active_sellers["ingresos_brl"] = active_sellers["ingresos_productos"].astype(float).map(format_brl)
                active_sellers["pedidos_fmt"] = active_sellers["num_pedidos"].astype(int).map(format_int)
                active_sellers["unidades_fmt"] = active_sellers["unidades_vendidas"].astype(int).map(format_int)
                active_sellers["pct_retraso_fmt"] = active_sellers["pct_entregas_retraso"].astype(float).map(format_pct)
                active_sellers["resena_fmt"] = active_sellers["review_score_medio"].map(
                    lambda v: format_score(float(v)) if pd.notna(v) else "Sin reseñas"
                )
                avg_seller_delay = float(active_sellers["pct_entregas_retraso"].mean())

                fig_scatter = px.scatter(
                    active_sellers,
                    x="num_pedidos",
                    y="pct_entregas_retraso",
                    size="ingresos_productos",
                    color="review_score_medio",
                    color_continuous_scale=[PALETTE["coral"], PALETTE["amber"], PALETTE["emerald"]],
                    size_max=30,
                    custom_data=[
                        "seller_id",
                        "ciudad_title",
                        "seller_state",
                        "pedidos_fmt",
                        "unidades_fmt",
                        "ingresos_brl",
                        "pct_retraso_fmt",
                        "resena_fmt",
                    ],
                    labels={
                        "num_pedidos": "Pedidos atendidos",
                        "pct_entregas_retraso": "% Entregas con retraso",
                        "review_score_medio": "Reseña media",
                    },
                )
                fig_scatter.update_traces(
                    marker=dict(opacity=0.72, line=dict(color=PALETTE["bg"], width=1), sizemin=5),
                    hovertemplate=(
                        "<b>Vendedor: %{customdata[0]}</b><br>"
                        "Ubicación: %{customdata[1]} (%{customdata[2]})<br>"
                        "Pedidos: %{customdata[3]} · Unidades: %{customdata[4]}<br>"
                        "Ingresos productos: %{customdata[5]}<br>"
                        "% Retraso: %{customdata[6]} · Reseña: %{customdata[7]}<extra></extra>"
                    ),
                )
                apply_executive_plotly_layout(
                    fig_scatter,
                    "Volumen vs % retraso (≥ 5 pedidos)",
                    height=410,
                    margin=dict(l=10, r=14, t=42, b=COLORBAR_BOTTOM_MARGIN),
                )
                fig_scatter.add_hline(
                    y=avg_seller_delay,
                    line_dash="dash",
                    line_color=PALETTE["amber"],
                    line_width=1.8,
                )
                fig_scatter.add_annotation(
                    x=0.99,
                    xref="paper",
                    y=avg_seller_delay,
                    yref="y",
                    text=f"Promedio retraso: {format_pct(avg_seller_delay)}",
                    showarrow=False,
                    xanchor="right",
                    yanchor="bottom",
                    yshift=6,
                    font=dict(size=10, color=PALETTE["amber"], family=FONT_FAMILY),
                    bgcolor="rgba(11, 15, 25, 0.80)",
                    borderpad=3,
                )
                fig_scatter.update_coloraxes(colorbar=horizontal_colorbar("Reseña"))
                st.plotly_chart(
                    fig_scatter,
                    width="stretch",
                    theme=None,
                    config=PLOTLY_CONFIG,
                    alt="Gráfico de dispersión del desempeño de vendedores con línea promedio de retraso",
                )


def _build_summary_column_config(view_choice: str) -> dict[str, Any]:
    """Construye la configuración ejecutiva de columnas (`st.column_config`) por vista."""
    if view_choice == "Resumen por Estado (UF)":
        return {
            "customer_state": st.column_config.TextColumn("Estado (UF)", width="small"),
            "pedidos": st.column_config.NumberColumn("Pedidos", format="%,d"),
            "pedidos_facturables": st.column_config.NumberColumn("Pedidos facturables", format="%,d"),
            "facturacion_total": st.column_config.NumberColumn("Facturación total", format="R$ %,.2f"),
            "ticket_medio": st.column_config.NumberColumn("Ticket medio", format="R$ %,.2f"),
            "retrasos": st.column_config.NumberColumn("Retrasos", format="%,d"),
            "resena_media": st.column_config.NumberColumn("Reseña media", format="%.2f / 5"),
        }
    if view_choice == "Resumen por Categoría":
        return {
            "categoria_en": st.column_config.TextColumn("Categoría", width="medium"),
            "productos_catalogo": st.column_config.NumberColumn("Productos catálogo", format="%,d"),
            "unidades_vendidas": st.column_config.NumberColumn("Unidades vendidas", format="%,d"),
            "ingresos_productos": st.column_config.NumberColumn("Ingresos productos", format="R$ %,.2f"),
            "ingresos_flete": st.column_config.NumberColumn("Ingresos flete", format="R$ %,.2f"),
            "resena_media": st.column_config.NumberColumn("Reseña media", format="%.2f / 5"),
        }
    if view_choice == "Top Vendedores":
        return {
            "seller_id": st.column_config.TextColumn("ID Vendedor", width="medium"),
            "seller_city": st.column_config.TextColumn("Ciudad"),
            "seller_state": st.column_config.TextColumn("Estado (UF)", width="small"),
            "num_pedidos": st.column_config.NumberColumn("Pedidos", format="%,d"),
            "unidades_vendidas": st.column_config.NumberColumn("Unidades", format="%,d"),
            "num_productos_distintos": st.column_config.NumberColumn("Productos distintos", format="%,d"),
            "ingresos_productos": st.column_config.NumberColumn("Ingresos productos", format="R$ %,.2f"),
            "ingresos_flete": st.column_config.NumberColumn("Ingresos flete", format="R$ %,.2f"),
            "ingresos_totales": st.column_config.NumberColumn("Ingresos totales", format="R$ %,.2f"),
            "precio_medio_item": st.column_config.NumberColumn("Precio medio ítem", format="R$ %,.2f"),
            "pct_entregas_retraso": st.column_config.NumberColumn("% Retraso", format="%.2f %%"),
            "review_score_medio": st.column_config.NumberColumn("Reseña media", format="%.2f / 5"),
            "primera_venta": st.column_config.DatetimeColumn("Primera venta", format="DD/MM/YYYY"),
            "ultima_venta": st.column_config.DatetimeColumn("Última venta", format="DD/MM/YYYY"),
        }
    return {
        "order_id": st.column_config.TextColumn("ID Pedido", width="medium"),
        "customer_unique_id": st.column_config.TextColumn("ID Cliente único", width="medium"),
        "customer_city": st.column_config.TextColumn("Ciudad"),
        "customer_state": st.column_config.TextColumn("Estado (UF)", width="small"),
        "order_status": st.column_config.TextColumn("Estado pedido"),
        "order_purchase_timestamp": st.column_config.DatetimeColumn("Fecha compra", format="DD/MM/YYYY HH:mm"),
        "anio_compra": st.column_config.NumberColumn("Año", format="%d"),
        "mes_compra": st.column_config.TextColumn("Mes"),
        "order_delivered_customer_date": st.column_config.DatetimeColumn("Fecha entrega", format="DD/MM/YYYY HH:mm"),
        "order_estimated_delivery_date": st.column_config.DatetimeColumn("Entrega estimada", format="DD/MM/YYYY"),
        "dias_entrega_real": st.column_config.NumberColumn("Días reales", format="%.1f"),
        "dias_entrega_estimada": st.column_config.NumberColumn("Días estimados", format="%.1f"),
        "dias_retraso": st.column_config.NumberColumn("Días diferencia", format="%d"),
        "es_retraso": st.column_config.NumberColumn("Retraso (0/1)", format="%d"),
        "num_items": st.column_config.NumberColumn("Ítems", format="%,d"),
        "importe_productos": st.column_config.NumberColumn("Importe productos", format="R$ %,.2f"),
        "importe_flete": st.column_config.NumberColumn("Importe flete", format="R$ %,.2f"),
        "num_pagos": st.column_config.NumberColumn("Pagos", format="%,d"),
        "total_pagado": st.column_config.NumberColumn("Total pagado", format="R$ %,.2f"),
        "metodo_pago_principal": st.column_config.TextColumn("Método pago"),
        "max_cuotas": st.column_config.NumberColumn("Máx. cuotas", format="%d"),
        "num_reviews": st.column_config.NumberColumn("Reseñas", format="%,d"),
        "review_score_medio": st.column_config.NumberColumn("Reseña media", format="%.2f / 5"),
    }


def _format_decimal_es(value: float, decimals: int) -> str:
    """Formatea un decimal con separador de miles `.` y decimal `,`."""
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


# printf (sprintf-js) de `column_config` → formateador con convenciones españolas
_SPANISH_PRINTF_FORMATTERS: dict[str, Callable[[float], str]] = {
    "%,d": lambda v: format_int(int(v)),
    "%d": lambda v: str(int(v)),
    "%.1f": lambda v: _format_decimal_es(v, 1),
    "R$ %,.2f": format_brl,
    "%.2f / 5": lambda v: _format_decimal_es(v, 2) + " / 5",
    "%.2f %%": lambda v: _format_decimal_es(v, 2) + " %",
}


def localize_summary_table(summary_df: pd.DataFrame, column_config: dict[str, Any]) -> tuple[Styler, dict[str, Any]]:
    """Aplica separadores españoles a las columnas numéricas de la tabla resumen.

    `st.column_config` solo admite printf con separadores anglosajones (`1,234.56`) o el locale
    del navegador. Para mostrar `1.234,56` sin perder la ordenación numérica, el texto se genera
    con un `Styler` y se retira el `format` de la columna (que tendría prioridad sobre él).
    """
    localized_config: dict[str, Any] = {}
    formatters: dict[str, Callable[[float], str]] = {}
    for column, config in column_config.items():
        type_config = config.get("type_config", {})
        formatter = _SPANISH_PRINTF_FORMATTERS.get(type_config.get("format") or "")
        if column in summary_df.columns and formatter is not None:
            formatters[column] = formatter
            config = {**config, "type_config": {**type_config, "format": None}}
        localized_config[column] = config
    styler = summary_df.style.format(formatters, na_rep="—")
    return styler, localized_config


def render_summary_table_tab(
    df_orders: pd.DataFrame,
    df_products: pd.DataFrame,
    df_sellers: pd.DataFrame,
) -> None:
    """Renderiza el Extra P2: tabla resumen ordenable y descargable en CSV."""
    with st.container(border=True):
        col_sel, col_btn = st.columns([3, 1], vertical_alignment="bottom")
        with col_sel:
            view_choice = st.selectbox(
                "Vista resumen a inspeccionar y descargar:",
                options=[
                    "Resumen por Estado (UF)",
                    "Resumen por Categoría",
                    "Top Vendedores",
                    "Detalle de Pedidos (muestra hasta 5.000 filas)",
                ],
                key="summary_view_selector",
            )

        if view_choice == "Resumen por Estado (UF)":
            orders_rev = with_billable_revenue(df_orders).assign(
                es_facturable=_billable_mask(df_orders).astype("int64")
            )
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

        with col_btn:
            st.download_button(
                label="Descargar CSV",
                icon=":material/download:",
                data=summary_df.to_csv(index=False).encode("utf-8"),
                file_name=file_name,
                mime="text/csv",
                width="stretch",
            )

        styled_df, column_config = localize_summary_table(summary_df, _build_summary_column_config(view_choice))
        st.dataframe(
            styled_df,
            column_config=column_config,
            width="stretch",
            height=360,
            hide_index=True,
            alt=f"Tabla ejecutiva interactiva: {view_choice}",
        )


def main() -> None:
    """Punto de entrada principal de la aplicación Streamlit."""
    inject_executive_styles()

    st.title("Olist E-Commerce — Dashboard Analítico Automatizado", anchor=False)
    st.caption("Inteligencia comercial y logística de pedidos, clientes, geografía, categorías y vendedores.")

    output_dir = resolve_output_dir()
    missing_csvs = [spec.output_file for spec in DATASET_SPECS.values() if not (output_dir / spec.output_file).exists()]
    if missing_csvs:
        st.warning(
            "Faltan archivos CSV procesados en "
            f"`{output_dir}` ({', '.join(missing_csvs)}). "
            "Ejecuta primero `python main.py` para extraer y validar los datos desde MySQL.",
            icon=":material/warning:",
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

    tab_clients, tab_geo, tab_time, tab_sellers, tab_table = st.tabs(
        [
            ":material/group: Clientes",
            ":material/public: Geografía",
            ":material/schedule: Tiempo y Logística",
            ":material/storefront: Vendedores y Categorías",
            ":material/table_chart: Tabla Resumen",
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
