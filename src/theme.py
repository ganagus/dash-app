"""Shared theming helpers.

The Mantine figure templates ("mantine_light" / "mantine_dark") are registered
once in ``app.py`` via ``dmc.add_figure_templates``. These helpers pick the right
one based on the current UI color scheme so Plotly charts match light/dark mode.
"""

from __future__ import annotations


def figure_template(scheme: str | None) -> str:
    return "mantine_dark" if scheme == "dark" else "mantine_light"


def apply_template(fig, scheme: str | None):
    """Set the Mantine template on a Plotly figure and return it."""
    fig.update_layout(template=figure_template(scheme))
    return fig
