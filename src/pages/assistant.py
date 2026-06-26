"""Asisten page: type a prompt, Claude returns a chart specification, the app
renders it from the real sales data.

Design: Claude never returns code or numbers. It calls the ``render_chart`` tool
with a structured, enum-constrained spec (chart type, metric, grouping, filters);
the app validates that spec and builds the Plotly figure from ``load_sales()``.
This keeps the data server-side and immune to prompt injection — the model can
only pick from a fixed vocabulary.
"""

from __future__ import annotations

import os
from datetime import date

import dash
import dash_mantine_components as dmc
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, dcc
from dash_iconify import DashIconify

from config import Settings
from data.sales import PRODUCTS, PROVINCES, load_sales
from theme import apply_template

dash.register_page(__name__, path="/asisten", name="Asisten")

settings = Settings()

# Tool schema — enums constrain Claude to valid dimensions, so the returned spec
# is always safe to map directly onto the dataset.
RENDER_CHART_TOOL = {
    "name": "render_chart",
    "description": "Build a sales chart specification from the user's request.",
    "input_schema": {
        "type": "object",
        "properties": {
            "chart_type": {"type": "string", "enum": ["line", "bar", "pie"]},
            "metric": {"type": "string", "enum": ["units", "revenue"]},
            "group_by": {"type": "string", "enum": ["product", "province", "month"]},
            "provinces": {"type": "array", "items": {"type": "string", "enum": list(PROVINCES)}},
            "products": {"type": "array", "items": {"type": "string", "enum": list(PRODUCTS)}},
            "start_date": {"type": "string", "description": "YYYY-MM-DD, optional"},
            "end_date": {"type": "string", "description": "YYYY-MM-DD, optional"},
            "title": {"type": "string", "description": "Short chart title"},
        },
        "required": ["chart_type", "metric", "group_by"],
    },
}

SYSTEM_PROMPT = (
    "You translate Indonesian or English requests into a sales-chart specification "
    "by calling the render_chart tool. The dataset is daily motorcycle sales from "
    f"1 Jan 2021 to {date.today():%Y-%m-%d}.\n"
    f"Valid provinces: {', '.join(PROVINCES)}.\n"
    f"Valid products: {', '.join(PRODUCTS)}.\n"
    "Map the user's wording to the exact enum values (e.g. 'Mio Z' -> 'Alamaha Mio Z', "
    "'Jabar' -> 'Jawa Barat'). Leave a filter empty to mean 'all'. Pick the chart_type, "
    "metric, and group_by that best answer the request."
)

EXAMPLES = [
    "Tren penjualan Mio Z dan NMax Pro per bulan sejak 2023",
    "Pendapatan per wilayah dalam bentuk bar chart",
    "Pie chart pangsa unit per produk di Bali tahun 2024",
]

METRIC_LABELS = {"units": "Unit terjual", "revenue": "Pendapatan (jt Rp)"}


def _fmt_total(metric: str, total: float) -> str:
    if metric == "units":
        return f"{int(total):,} unit".replace(",", ".")
    return "Rp " + f"{total:,.0f}".replace(",", ".") + " jt"


def build_chart_from_spec(spec: dict, scheme: str | None = None):
    """Turn a validated chart spec into a Plotly figure + a grounded caption."""
    df = load_sales()
    mask = pd.Series(True, index=df.index)
    if spec.get("start_date"):
        mask &= df["date"] >= pd.Timestamp(spec["start_date"])
    if spec.get("end_date"):
        mask &= df["date"] <= pd.Timestamp(spec["end_date"])
    if spec.get("provinces"):
        mask &= df["province"].isin(spec["provinces"])
    if spec.get("products"):
        mask &= df["product"].isin(spec["products"])
    fdf = df[mask]
    if fdf.empty:
        raise ValueError("Tidak ada data yang cocok dengan permintaan tersebut.")

    metric = spec.get("metric", "units")
    group_by = spec.get("group_by", "product")
    chart_type = spec.get("chart_type", "bar")
    label = METRIC_LABELS[metric]
    title = spec.get("title") or f"{label} per {group_by}"
    labels = {metric: label, "date": "Tanggal", "product": "Produk", "province": "Provinsi"}

    if group_by == "month":
        grp = fdf.groupby(pd.Grouper(key="date", freq="MS"))[metric].sum().reset_index()
        if chart_type == "line":
            fig = px.line(grp, x="date", y=metric, markers=True, title=title, labels=labels)
        elif chart_type == "pie":
            grp["bulan"] = grp["date"].dt.strftime("%b %Y")
            fig = px.pie(grp, names="bulan", values=metric, title=title)
        else:
            fig = px.bar(grp, x="date", y=metric, title=title, labels=labels)
    else:
        if chart_type == "line":
            grp = (
                fdf.groupby([pd.Grouper(key="date", freq="MS"), group_by])[metric]
                .sum()
                .reset_index()
            )
            fig = px.line(
                grp, x="date", y=metric, color=group_by, markers=True, title=title, labels=labels
            )
        else:
            grp = (
                fdf.groupby(group_by)[metric]
                .sum()
                .reset_index()
                .sort_values(metric, ascending=False)
            )
            if chart_type == "pie":
                fig = px.pie(grp, names=group_by, values=metric, title=title)
            else:
                fig = px.bar(grp, x=group_by, y=metric, title=title, labels=labels)

    apply_template(fig, scheme)
    caption = (
        f"{label}: {_fmt_total(metric, fdf[metric].sum())} • {fdf['date'].nunique()} hari data"
    )
    return fig, caption


def layout() -> dmc.Stack:
    return dmc.Stack(
        gap="lg",
        children=[
            dmc.Group(
                gap="sm",
                children=[
                    dmc.ThemeIcon(
                        DashIconify(icon="tabler:sparkles", width=24),
                        size="xl",
                        radius="md",
                        variant="filled",
                    ),
                    dmc.Stack(
                        gap=0,
                        children=[
                            dmc.Title("Asisten Grafik", order=2),
                            dmc.Text(
                                "Ketik permintaan dalam bahasa biasa — Claude memilih grafiknya, "
                                "data diambil dari dataset penjualan.",
                                c="dimmed",
                                size="sm",
                            ),
                        ],
                    ),
                ],
            ),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dmc.Stack(
                    gap="sm",
                    children=[
                        dmc.Textarea(
                            id="asisten-prompt",
                            label="Permintaan Anda",
                            placeholder="mis. Tren penjualan Mio Z di Bali per bulan tahun 2023",
                            autosize=True,
                            minRows=2,
                            maxRows=4,
                        ),
                        dmc.Group(
                            [
                                dmc.Button(
                                    "Generate",
                                    id="asisten-generate",
                                    n_clicks=0,
                                    leftSection=DashIconify(icon="tabler:wand", width=18),
                                ),
                                dmc.Text(
                                    "Contoh: " + "  •  ".join(EXAMPLES),
                                    size="xs",
                                    c="dimmed",
                                ),
                            ],
                            justify="space-between",
                            align="center",
                        ),
                    ],
                ),
            ),
            dmc.Box(id="asisten-status"),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dmc.Stack(
                    gap="sm",
                    children=[
                        dmc.Text(id="asisten-caption", c="dimmed", size="sm"),
                        dcc.Loading(type="default", children=dcc.Graph(id="asisten-graph")),
                    ],
                ),
            ),
            dcc.Store(id="asisten-spec"),
        ],
    )


def _alert(message: str, color: str = "red") -> dmc.Alert:
    return dmc.Alert(message, color=color, variant="light", title="Tidak bisa membuat grafik")


@dash.callback(
    Output("asisten-spec", "data"),
    Output("asisten-status", "children"),
    Input("asisten-generate", "n_clicks"),
    State("asisten-prompt", "value"),
    prevent_initial_call=True,
)
def request_chart(_n_clicks: int, prompt: str | None):
    prompt = (prompt or "").strip()
    if not prompt:
        return None, _alert("Tulis permintaan terlebih dahulu.", color="yellow")
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None, _alert(
            "ANTHROPIC_API_KEY belum diset. Tambahkan ke .env atau environment container."
        )

    import anthropic  # imported lazily so the page loads even without the key

    try:
        client = anthropic.Anthropic()
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=[RENDER_CHART_TOOL],
            tool_choice={"type": "tool", "name": "render_chart"},
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIError as exc:
        return None, _alert(f"Panggilan Claude API gagal: {exc}")
    except Exception as exc:  # noqa: BLE001 - surface any client/setup error to the user
        return None, _alert(f"Terjadi kesalahan: {exc}")

    spec = next((b.input for b in response.content if b.type == "tool_use"), None)
    if spec is None:
        return None, _alert("Claude tidak mengembalikan spesifikasi grafik. Coba ubah kalimatnya.")

    # Validate by building once; report friendly errors instead of crashing.
    try:
        build_chart_from_spec(spec)
    except ValueError as exc:
        return None, _alert(str(exc), color="yellow")

    return spec, None


@dash.callback(
    Output("asisten-graph", "figure"),
    Output("asisten-caption", "children"),
    Input("asisten-spec", "data"),
    Input("color-scheme", "data"),
)
def render_chart(spec: dict | None, scheme: str | None):
    if not spec:
        placeholder = apply_template(
            px.scatter(title="Ketik permintaan lalu klik Generate"), scheme
        )
        return placeholder, ""
    fig, caption = build_chart_from_spec(spec, scheme)
    return fig, caption
