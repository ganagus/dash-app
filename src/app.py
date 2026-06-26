"""Dash application entrypoint.

The module-level ``server`` object is the WSGI callable used by gunicorn in
production (see ``gunicorn.conf.py``). Running this file directly starts the
Dash development server with hot-reloading for local work.

This app uses Dash Pages (each route lives under ``pages/``) and is themed with
Dash Mantine Components, which requires React 18 and the Mantine CSS bundle.
"""

from __future__ import annotations

import os

import dash
import dash_mantine_components as dmc
from dash import Dash, _dash_renderer

from config import Settings
from layout import build_shell

# Dash Mantine Components 2.x (Mantine v7) requires React 18.
_dash_renderer._set_react_version("18.2.0")

# Register "mantine_light" / "mantine_dark" Plotly templates so charts match the UI.
dmc.add_figure_templates(default="mantine_light")

settings = Settings()

app: Dash = dash.Dash(
    __name__,
    use_pages=True,
    title=settings.app_title,
    update_title=None,
    suppress_callback_exceptions=True,
    external_stylesheets=dmc.styles.ALL,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)

# WSGI entrypoint for gunicorn: `gunicorn app:server`
server = app.server

app.layout = build_shell(settings)


if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8050")),
        debug=settings.debug,
    )
