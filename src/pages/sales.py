"""Penjualan page: filterable imaginary sales dashboard.

Dimensions:
- Wilayah (provinsi Indonesia)
- Produk (8 motor merek "Alamaha")
- Tanggal (1 Jan 2021 s/d hari ini)

Layout is an elegant, Mantine-native dashboard: KPI cards with trend deltas and
sparklines, a violet-themed trend chart, a per-region progress panel, a top-products
list, and a detail table. All of it reacts to the filter controls and to dark mode.
"""

from __future__ import annotations

import time
from datetime import date

import dash
import dash_mantine_components as dmc
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, dash_table, dcc
from dash_iconify import DashIconify

from data.sales import PRODUCTS, PROVINCES, START_DATE, load_sales
from theme import apply_template

dash.register_page(__name__, path="/penjualan", name="Penjualan")

GRANULARITY = {"Harian": "D", "Bulanan": "MS", "Tahunan": "YS"}
METRIC_LABELS = {"units": "Unit terjual", "revenue": "Pendapatan (juta Rp)"}

# Cohesive cool/violet palette for the multi-series trend chart (on-brand yet
# distinguishable across the 8 products).
COOL_SEQUENCE = [
    "#7048e8",
    "#9775fa",
    "#ae3ec9",
    "#da77f2",
    "#4263eb",
    "#5c7cfa",
    "#1971c2",
    "#3bc9db",
]

# Table columns, in display order: id -> header label. Single source of truth for
# both the DataTable columns and the "show columns" selector.
TABLE_COLUMNS = {
    "province": "Provinsi",
    "product": "Produk",
    "units": "Unit terjual",
    "revenue": "Pendapatan (jt Rp)",
}


# --------------------------------------------------------------------------- #
# Formatting helpers (Indonesian number style: "." thousands, "," decimal).
# --------------------------------------------------------------------------- #
def _fmt_units(n: float) -> str:
    return f"{int(round(n)):,}".replace(",", ".")


def _fmt_rupiah(juta: float) -> str:
    triliun = juta / 1_000_000
    if triliun >= 1:
        return f"Rp {triliun:.1f} T".replace(".", ",")
    miliar = juta / 1_000
    if miliar >= 1:
        return f"Rp {miliar:.1f} M".replace(".", ",")
    return "Rp " + f"{juta:,.0f}".replace(",", ".") + " jt"


def _fmt_pct(p: float) -> str:
    return f"{p:+.1f}%".replace(".", ",")


def _delta_pct(values) -> float:
    """Percent change of the second half vs the first half of an ordered series."""
    n = len(values)
    if n < 2:
        return 0.0
    mid = n // 2
    prev = float(values[:mid].sum())
    recent = float(values[mid:].sum())
    return (recent - prev) / prev * 100 if prev else 0.0


def _spark(series) -> list[int]:
    values = [int(round(x)) for x in series.values][-12:]
    return values if len(values) >= 2 else (values + [0, 0])[:2]


# --------------------------------------------------------------------------- #
# Layout building blocks
# --------------------------------------------------------------------------- #
def _select_data(options: dict) -> list[dict]:
    return [{"value": key, "label": key} for key in options]


def _header() -> dmc.Group:
    return dmc.Group(
        gap="sm",
        children=[
            dmc.ThemeIcon(
                DashIconify(icon="tabler:motorbike", width=24),
                size="xl",
                radius="md",
                variant="filled",
            ),
            dmc.Stack(
                gap=0,
                children=[
                    dmc.Title("Penjualan Motor Alamaha", order=2),
                    dmc.Text(
                        f"Data imajiner • 1 Jan 2021 – {date.today():%d %b %Y}",
                        c="dimmed",
                        size="sm",
                    ),
                ],
            ),
        ],
    )


def _filters() -> dmc.Card:
    return dmc.Card(
        withBorder=True,
        shadow="sm",
        padding="lg",
        children=dmc.Grid(
            gutter="md",
            children=[
                dmc.GridCol(
                    span={"base": 12, "sm": 6, "md": 4},
                    children=dmc.DatePickerInput(
                        id="sales-daterange",
                        label="Rentang tanggal",
                        type="range",
                        value=[START_DATE.isoformat(), date.today().isoformat()],
                        minDate=START_DATE.isoformat(),
                        maxDate=date.today().isoformat(),
                        valueFormat="DD MMM YYYY",
                        w="100%",
                    ),
                ),
                dmc.GridCol(
                    span={"base": 12, "sm": 6, "md": 4},
                    children=dmc.MultiSelect(
                        id="sales-provinces",
                        label="Wilayah (provinsi)",
                        placeholder="Semua provinsi",
                        data=_select_data(PROVINCES),
                        clearable=True,
                        searchable=True,
                        w="100%",
                    ),
                ),
                dmc.GridCol(
                    span={"base": 12, "sm": 6, "md": 4},
                    children=dmc.MultiSelect(
                        id="sales-products",
                        label="Produk (Alamaha)",
                        placeholder="Semua produk",
                        data=_select_data(PRODUCTS),
                        clearable=True,
                        searchable=True,
                        w="100%",
                    ),
                ),
                dmc.GridCol(
                    span={"base": 12, "sm": 6, "md": 4},
                    children=dmc.Stack(
                        gap=4,
                        children=[
                            dmc.Text("Metrik", size="sm", fw=500),
                            dmc.SegmentedControl(
                                id="sales-metric",
                                value="units",
                                data=[
                                    {"value": "units", "label": "Unit"},
                                    {"value": "revenue", "label": "Pendapatan"},
                                ],
                                fullWidth=True,
                            ),
                        ],
                    ),
                ),
                dmc.GridCol(
                    span={"base": 12, "sm": 6, "md": 4},
                    children=dmc.Stack(
                        gap=4,
                        children=[
                            dmc.Text("Granularitas", size="sm", fw=500),
                            dmc.SegmentedControl(
                                id="sales-granularity",
                                value="Bulanan",
                                data=list(GRANULARITY),
                                fullWidth=True,
                            ),
                        ],
                    ),
                ),
                dmc.GridCol(
                    span={"base": 12, "sm": 6, "md": 4},
                    children=dmc.Stack(
                        gap=4,
                        children=[
                            dmc.Text("Simulasi komputasi berat (ms)", size="sm", fw=500),
                            dmc.Slider(
                                id="sales-delay",
                                value=800,
                                min=0,
                                max=3000,
                                step=100,
                                marks=[
                                    {"value": 0, "label": "0"},
                                    {"value": 1500, "label": "1.5s"},
                                    {"value": 3000, "label": "3s"},
                                ],
                                mb="sm",
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )


def _kpi_card(icon: str, label: str, body_id: str) -> dmc.Card:
    return dmc.Card(
        withBorder=True,
        shadow="sm",
        padding="lg",
        children=dmc.Stack(
            gap="xs",
            children=[
                dmc.Group(
                    gap=8,
                    children=[
                        dmc.ThemeIcon(
                            DashIconify(icon=icon, width=16),
                            size="md",
                            radius="md",
                            variant="light",
                        ),
                        dmc.Text(label, size="sm", c="dimmed"),
                    ],
                ),
                dmc.Box(id=body_id),
            ],
        ),
    )


def build_kpi_body(value: str, delta: float, spark: list[int], accent: str) -> dmc.Stack:
    if delta > 0.5:
        color, icon = "green", "tabler:trending-up"
    elif delta < -0.5:
        color, icon = "red", "tabler:trending-down"
    else:
        color, icon = "gray", "tabler:minus"

    return dmc.Stack(
        gap=6,
        children=[
            dmc.Text(value, fw=700, fz=26),
            dmc.Group(
                justify="space-between",
                align="center",
                gap="xs",
                children=[
                    dmc.Badge(
                        _fmt_pct(delta),
                        color=color,
                        variant="light",
                        size="sm",
                        leftSection=DashIconify(icon=icon, width=12),
                    ),
                    dmc.Sparkline(
                        data=spark,
                        w=96,
                        h=34,
                        color=accent,
                        curveType="natural",
                        strokeWidth=2,
                        fillOpacity=0.15,
                    ),
                ],
            ),
        ],
    )


def build_region_panel(filtered: pd.DataFrame, metric: str) -> dmc.Stack:
    grouped = filtered.groupby("province")[metric].sum().sort_values(ascending=False)
    if grouped.empty:
        return dmc.Text("Tidak ada data", c="dimmed", size="sm")
    fmt = _fmt_units if metric == "units" else _fmt_rupiah
    top = grouped.max()
    rows = [
        dmc.Stack(
            gap=4,
            children=[
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text(prov, size="sm", c="dimmed"),
                        dmc.Text(fmt(val), size="sm", fw=500),
                    ],
                ),
                dmc.Progress(value=float(val / top * 100), size="sm", radius="xl"),
            ],
        )
        for prov, val in grouped.items()
    ]
    return dmc.Stack(rows, gap="sm")


def build_top_products(filtered: pd.DataFrame, metric: str, n: int = 5) -> dmc.Stack:
    grouped = filtered.groupby("product")[metric].sum().sort_values(ascending=False).head(n)
    if grouped.empty:
        return dmc.Text("Tidak ada data", c="dimmed", size="sm")
    fmt = _fmt_units if metric == "units" else _fmt_rupiah
    rows = [
        dmc.Group(
            gap="sm",
            children=[
                dmc.ThemeIcon(
                    str(rank),
                    size="sm",
                    radius="md",
                    variant="light" if rank <= 2 else "default",
                    **({} if rank <= 2 else {"color": "gray"}),
                ),
                dmc.Text(prod.replace("Alamaha ", ""), size="sm"),
                dmc.Text(fmt(val), size="sm", c="dimmed", style={"marginLeft": "auto"}),
            ],
        )
        for rank, (prod, val) in enumerate(grouped.items(), start=1)
    ]
    return dmc.Stack(rows, gap="sm")


def _panel(title: str, body_id: str) -> dmc.Card:
    return dmc.Card(
        withBorder=True,
        shadow="sm",
        padding="lg",
        children=dmc.Stack(
            gap="md",
            children=[
                dmc.Text(title, fw=600),
                dcc.Loading(type="default", children=dmc.Box(id=body_id)),
            ],
        ),
    )


def layout() -> dmc.Stack:
    return dmc.Stack(
        gap="lg",
        children=[
            _header(),
            _filters(),
            dmc.SimpleGrid(
                cols={"base": 1, "sm": 3},
                spacing="md",
                children=[
                    _kpi_card("tabler:package", "Total unit", "kpi-units"),
                    _kpi_card("tabler:cash", "Total pendapatan", "kpi-revenue"),
                    _kpi_card("tabler:calendar-stats", "Rata-rata unit / hari", "kpi-avg"),
                ],
            ),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dcc.Loading(
                    type="default",
                    children=dcc.Graph(id="sales-trend-graph"),
                ),
            ),
            dmc.SimpleGrid(
                cols={"base": 1, "sm": 2},
                spacing="md",
                children=[
                    _panel("Unit per wilayah", "sales-region-panel"),
                    _panel("Produk teratas", "sales-top-products"),
                ],
            ),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dmc.Stack(
                    gap="sm",
                    children=[
                        dmc.Group(
                            justify="space-between",
                            align="flex-end",
                            children=[
                                dmc.Text("Rincian per wilayah & produk", fw=600),
                                dmc.MultiSelect(
                                    id="sales-visible-columns",
                                    label="Tampilkan kolom",
                                    data=[
                                        {"value": cid, "label": label}
                                        for cid, label in TABLE_COLUMNS.items()
                                    ],
                                    value=list(TABLE_COLUMNS),
                                    clearable=False,
                                    w=320,
                                ),
                            ],
                        ),
                        dcc.Loading(
                            type="default",
                            children=dash_table.DataTable(
                                id="sales-table",
                                sort_action="native",
                                filter_action="native",
                                page_size=12,
                                export_format="csv",
                                hidden_columns=[],
                                style_as_list_view=True,
                                style_table={"overflowX": "auto"},
                                style_header={"fontWeight": "600"},
                                style_cell={
                                    "fontFamily": "Inter, system-ui, sans-serif",
                                    "padding": "8px 12px",
                                    "border": "none",
                                },
                                style_data={"borderBottom": "1px solid #e9ecef"},
                                style_cell_conditional=[
                                    {"if": {"column_id": c}, "textAlign": "right"}
                                    for c in ("units", "revenue")
                                ],
                            ),
                        ),
                    ],
                ),
            ),
        ],
    )


# --------------------------------------------------------------------------- #
# Data + callbacks
# --------------------------------------------------------------------------- #
def _apply_filters(start: str | None, end: str | None, provinces, products) -> pd.DataFrame:
    df = load_sales()
    start_ts = pd.Timestamp(start) if start else df["date"].min()
    end_ts = pd.Timestamp(end) if end else df["date"].max()
    mask = (df["date"] >= start_ts) & (df["date"] <= end_ts)
    if provinces:
        mask &= df["province"].isin(provinces)
    if products:
        mask &= df["product"].isin(products)
    return df[mask]


def _table_columns() -> list[dict]:
    money = dash_table.FormatTemplate.money(0)
    fmt = {
        "units": {"type": "numeric", "format": {"specifier": ",d"}},
        "revenue": {"type": "numeric", "format": money},
    }
    return [{"name": label, "id": cid, **fmt.get(cid, {})} for cid, label in TABLE_COLUMNS.items()]


@dash.callback(
    Output("sales-table", "hidden_columns"),
    Input("sales-visible-columns", "value"),
)
def toggle_columns(visible: list[str] | None) -> list[str]:
    visible = visible or []
    # Anything not selected gets hidden; column order/labels stay intact.
    return [cid for cid in TABLE_COLUMNS if cid not in visible]


@dash.callback(
    Output("sales-table", "style_header"),
    Output("sales-table", "style_data"),
    Output("sales-table", "style_cell"),
    Output("sales-table", "style_filter"),
    Input("color-scheme", "data"),
)
def style_table(scheme: str | None):
    # DataTable isn't a Mantine component, so it needs explicit dark/light styling.
    # Transparent backgrounds let it blend into the surrounding card.
    dark = scheme == "dark"
    text = "#c1c2c5" if dark else "#212529"
    border = "#373a40" if dark else "#e9ecef"
    filter_bg = "#2c2e33" if dark else "#f8f9fa"

    header = {
        "fontWeight": "600",
        "backgroundColor": "transparent",
        "color": text,
        "borderBottom": f"1px solid {border}",
    }
    data = {"backgroundColor": "transparent", "color": text, "borderBottom": f"1px solid {border}"}
    cell = {
        "fontFamily": "Inter, system-ui, sans-serif",
        "padding": "8px 12px",
        "border": "none",
        "backgroundColor": "transparent",
        "color": text,
    }
    table_filter = {"backgroundColor": filter_bg, "color": text, "border": f"1px solid {border}"}
    return header, data, cell, table_filter


@dash.callback(
    Output("sales-top-products", "children"),
    Input("sales-daterange", "value"),
    Input("sales-provinces", "value"),
    State("sales-delay", "value"),
)
def update_top_products(date_range, provinces, delay_ms):
    # Deliberately independent of the Produk filter: this widget only re-renders when the
    # date range or Wilayah changes — demonstrating that Dash updates just the components
    # whose inputs changed. The delay is read as State (not Input) so moving the slider
    # doesn't trigger this callback, but the simulated delay still applies when it runs.
    if delay_ms:
        time.sleep(delay_ms / 1000)

    start, end = date_range or [None, None]
    filtered = _apply_filters(start, end, provinces, None)
    if filtered.empty:
        return dmc.Text("Tidak ada data", c="dimmed", size="sm")
    return build_top_products(filtered, "units")


@dash.callback(
    Output("sales-trend-graph", "figure"),
    Output("sales-region-panel", "children"),
    Output("sales-table", "data"),
    Output("sales-table", "columns"),
    Output("kpi-units", "children"),
    Output("kpi-revenue", "children"),
    Output("kpi-avg", "children"),
    Input("sales-daterange", "value"),
    Input("sales-provinces", "value"),
    Input("sales-products", "value"),
    Input("sales-metric", "value"),
    Input("sales-granularity", "value"),
    Input("sales-delay", "value"),
    Input("color-scheme", "data"),
    Input("primary-color", "data"),
)
def update_dashboard(
    date_range, provinces, products, metric, granularity, delay_ms, scheme, accent
):
    # Simulated heavy computation to observe the loading/render effect.
    if delay_ms:
        time.sleep(delay_ms / 1000)

    start, end = date_range or [None, None]
    filtered = _apply_filters(start, end, provinces, products)
    metric_label = METRIC_LABELS[metric]
    columns = _table_columns()

    if filtered.empty:
        empty = apply_template(px.line(title="Tidak ada data untuk filter ini"), scheme)
        nodata = dmc.Text("Tidak ada data", c="dimmed", size="sm")
        zero = build_kpi_body("0", 0.0, [0, 0], accent)
        zero_rev = build_kpi_body("Rp 0", 0.0, [0, 0], accent)
        return empty, nodata, [], columns, zero, zero_rev, zero

    # Trend over time, split by product (violet-leaning palette).
    freq = GRANULARITY[granularity]
    trend = (
        filtered.groupby([pd.Grouper(key="date", freq=freq), "product"])[metric].sum().reset_index()
    )
    trend_fig = px.line(
        trend,
        x="date",
        y=metric,
        color="product",
        markers=granularity != "Harian",
        title=f"Tren {metric_label.lower()} per produk",
        labels={"date": "Tanggal", metric: metric_label, "product": "Produk"},
        color_discrete_sequence=COOL_SEQUENCE,
    )
    trend_fig.update_layout(legend_title_text="Produk", hovermode="x unified")
    apply_template(trend_fig, scheme)

    region_panel = build_region_panel(filtered, metric)

    # Detail table: aggregate by province × product, sorted by the chosen metric.
    table = (
        filtered.groupby(["province", "product"], as_index=False)
        .agg(units=("units", "sum"), revenue=("revenue", "sum"))
        .sort_values(metric, ascending=False)
    )
    table["revenue"] = table["revenue"].round(0)
    table_data = table.to_dict("records")

    # KPI metrics + deltas (second-half vs first-half) + monthly sparklines.
    total_units = int(filtered["units"].sum())
    total_revenue = filtered["revenue"].sum()
    n_days = filtered["date"].nunique()
    avg_units = total_units / n_days if n_days else 0

    units_daily = filtered.groupby("date")["units"].sum().sort_index()
    revenue_daily = filtered.groupby("date")["revenue"].sum().sort_index()
    units_delta = _delta_pct(units_daily.values)
    revenue_delta = _delta_pct(revenue_daily.values)

    monthly = filtered.groupby(pd.Grouper(key="date", freq="MS"))
    units_spark = _spark(monthly["units"].sum())
    revenue_spark = _spark(monthly["revenue"].sum() / 1_000)  # miliar Rp

    kpi_units = build_kpi_body(_fmt_units(total_units), units_delta, units_spark, accent)
    kpi_revenue = build_kpi_body(_fmt_rupiah(total_revenue), revenue_delta, revenue_spark, accent)
    kpi_avg = build_kpi_body(_fmt_units(avg_units), units_delta, units_spark, accent)

    return (
        trend_fig,
        region_panel,
        table_data,
        columns,
        kpi_units,
        kpi_revenue,
        kpi_avg,
    )
