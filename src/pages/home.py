"""Home page: greeting input + a sample Iris scatter plot."""

from __future__ import annotations

import dash
import dash_mantine_components as dmc
import plotly.express as px
from dash import Input, Output, dcc

from theme import apply_template

dash.register_page(__name__, path="/", name="Home")


def _iris_figure(scheme: str | None = None):
    df = px.data.iris()
    figure = px.scatter(
        df,
        x="sepal_width",
        y="sepal_length",
        color="species",
        title="Iris sample",
    )
    return apply_template(figure, scheme)


def layout() -> dmc.Stack:
    return dmc.Stack(
        gap="lg",
        children=[
            dmc.Title("Home", order=2),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dmc.Stack(
                    gap="sm",
                    children=[
                        dmc.TextInput(
                            id="name-input",
                            label="Your name",
                            placeholder="Type your name…",
                            debounce=True,
                        ),
                        dmc.Text(id="output-greeting", fw=500),
                    ],
                ),
            ),
            dmc.Card(
                withBorder=True,
                shadow="sm",
                padding="lg",
                children=dcc.Graph(id="iris-graph"),
            ),
        ],
    )


@dash.callback(
    Output("iris-graph", "figure"),
    Input("color-scheme", "data"),
)
def render_iris(scheme: str | None):
    return _iris_figure(scheme)


@dash.callback(
    Output("output-greeting", "children"),
    Input("name-input", "value"),
)
def greet(name: str | None) -> str:
    name = (name or "").strip()
    return f"Hello, {name}!" if name else "Type your name above 👆"
