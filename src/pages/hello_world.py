"""Hello World page: a bar chart built from random data.

Click "Regenerate" to draw a fresh set of random values.
"""

from __future__ import annotations

import random
import time

import dash
import dash_mantine_components as dmc
import plotly.graph_objects as go
from dash import Input, Output, dcc
from dash_iconify import DashIconify

from theme import apply_template

dash.register_page(__name__, path="/hello-world", name="Hello World")

CATEGORIES = ["A", "B", "C", "D", "E", "F"]


def random_bar_figure() -> go.Figure:
    values = [random.randint(1, 100) for _ in CATEGORIES]
    figure = go.Figure(data=[go.Bar(x=CATEGORIES, y=values)])
    figure.update_layout(
        title="Random bar chart",
        xaxis_title="Category",
        yaxis_title="Value",
        margin={"t": 50, "r": 20, "b": 40, "l": 40},
    )
    return figure


def layout() -> dmc.Stack:
    return dmc.Stack(
        gap="lg",
        children=[
            dmc.Group(
                justify="space-between",
                align="center",
                children=[
                    dmc.Stack(
                        gap=2,
                        children=[
                            dmc.Title("Hello World 👋", order=2),
                            dmc.Text(
                                "A bar chart of randomly generated values.",
                                c="dimmed",
                                size="sm",
                            ),
                        ],
                    ),
                    dmc.Button(
                        "Regenerate",
                        id="regenerate-btn",
                        n_clicks=0,
                        leftSection=DashIconify(icon="tabler:refresh", width=18),
                        variant="filled",
                    ),
                ],
            ),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dcc.Loading(
                    type="default",
                    children=dcc.Graph(id="random-bar-graph", figure=random_bar_figure()),
                ),
            ),
        ],
    )


@dash.callback(
    Output("random-bar-graph", "figure"),
    Input("regenerate-btn", "n_clicks"),
    Input("color-scheme", "data"),
)
def regenerate(_n_clicks: int, scheme: str | None) -> go.Figure:
    # Hard-coded heavy-computation simulation.
    time.sleep(3)
    return apply_template(random_bar_figure(), scheme)
