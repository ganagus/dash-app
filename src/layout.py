"""App shell: Mantine-themed header, navigation, and page container.

Wraps the whole app in a ``MantineProvider`` so every page inherits the theme.
Individual page content lives under ``pages/`` and renders into
``dash.page_container``.
"""

from __future__ import annotations

import dash
import dash_mantine_components as dmc
from dash import ALL, Input, Output, State, ctx, dcc
from dash.exceptions import PreventUpdate
from dash_iconify import DashIconify

from config import Settings

DEFAULT_PRIMARY = "violet"

# Mantine theme overrides shared across the app.
THEME = {
    "primaryColor": DEFAULT_PRIMARY,
    "defaultRadius": "md",
    "fontFamily": "Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
    "headings": {"fontWeight": "600"},
}

# Selectable accent colors (Mantine color names) -> representative hex (shade 6),
# used both for the header color picker and the accent-tinted content gradient.
PRIMARY_COLORS: dict[str, str] = {
    "violet": "#7048e8",
    "indigo": "#4263eb",
    "blue": "#228be6",
    "cyan": "#15aabf",
    "teal": "#12b886",
    "green": "#40c057",
    "grape": "#be4bdb",
    "pink": "#e64980",
    "orange": "#fd7e14",
    "red": "#fa5252",
}


def _accent_gradient(color: str, scheme: str | None) -> str:
    """A soft, pena.id-style accent glow spread evenly across the top of the content."""
    hex_value = PRIMARY_COLORS.get(color, PRIMARY_COLORS[DEFAULT_PRIMARY]).lstrip("#")
    r, g, b = (int(hex_value[i : i + 2], 16) for i in (0, 2, 4))
    # Two balanced left/right glows (same position/alpha) plus a faint full-width band
    # so the tint reads evenly from both top corners, not just the right.
    glow, band = (0.20, 0.08) if scheme == "dark" else (0.15, 0.05)
    return (
        f"radial-gradient(850px 420px at 8% 0%, rgba({r},{g},{b},{glow}), transparent 60%),"
        f"radial-gradient(850px 420px at 92% 0%, rgba({r},{g},{b},{glow}), transparent 60%),"
        f"linear-gradient(180deg, rgba({r},{g},{b},{band}), transparent 45%)"
    )


def _nav_links() -> list:
    return [
        dmc.Anchor(
            page["name"],
            href=page["relative_path"],
            fw=500,
            c="inherit",
            underline="never",
        )
        for page in dash.page_registry.values()
    ]


def _theme_toggle() -> dmc.ActionIcon:
    return dmc.ActionIcon(
        DashIconify(icon="radix-icons:moon", width=18, id="theme-toggle-icon"),
        id="theme-toggle",
        variant="default",
        size="lg",
        n_clicks=0,
    )


def _color_picker() -> dmc.Menu:
    swatches = [
        dmc.Tooltip(
            label=color,
            withArrow=True,
            children=dmc.ActionIcon(
                id={"type": "primary-swatch", "color": color},
                color=color,
                variant="filled",
                size="md",
                radius="xl",
                n_clicks=0,
            ),
        )
        for color in PRIMARY_COLORS
    ]
    return dmc.Menu(
        position="bottom-end",
        trigger="click",
        children=[
            dmc.MenuTarget(
                dmc.ActionIcon(
                    DashIconify(icon="tabler:palette", width=18),
                    id="color-picker-target",
                    variant="default",
                    size="lg",
                )
            ),
            dmc.MenuDropdown(
                [
                    dmc.Text("Warna tema", size="xs", c="dimmed", mb=8, px=4),
                    dmc.SimpleGrid(swatches, cols=5, spacing="xs", p=4),
                ]
            ),
        ],
    )


def build_shell(settings: Settings) -> dmc.MantineProvider:
    header = dmc.AppShellHeader(
        dmc.Group(
            [
                dmc.Group(
                    [
                        DashIconify(icon="tabler:chart-bar", width=26),
                        dmc.Title(settings.app_title, order=4),
                        dmc.Badge(settings.environment, variant="light", size="sm"),
                    ],
                    gap="sm",
                ),
                dmc.Group(_nav_links() + [_color_picker(), _theme_toggle()], gap="lg"),
            ],
            h="100%",
            px="lg",
            justify="space-between",
        )
    )

    shell = dmc.AppShell(
        [
            header,
            dmc.AppShellMain(
                dmc.Container(dash.page_container, size="md", py="lg"),
                id="app-main",
            ),
        ],
        header={"height": 60},
        padding="md",
    )

    return dmc.MantineProvider(
        [
            shell,
            dcc.Store(id="color-scheme", data="light"),
            dcc.Store(id="primary-color", data=DEFAULT_PRIMARY),
        ],
        id="mantine-provider",
        forceColorScheme="light",
        theme=THEME,
    )


@dash.callback(
    Output("mantine-provider", "theme"),
    Output("primary-color", "data"),
    Input({"type": "primary-swatch", "color": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def set_primary_color(_clicks):
    triggered = ctx.triggered_id
    if not triggered:
        raise PreventUpdate
    color = triggered["color"]
    return {**THEME, "primaryColor": color}, color


@dash.callback(
    Output("app-main", "style"),
    Input("primary-color", "data"),
    Input("color-scheme", "data"),
)
def content_gradient(color: str | None, scheme: str | None) -> dict:
    return {"backgroundImage": _accent_gradient(color or DEFAULT_PRIMARY, scheme)}


@dash.callback(
    Output("mantine-provider", "forceColorScheme"),
    Output("theme-toggle-icon", "icon"),
    Output("color-scheme", "data"),
    Input("theme-toggle", "n_clicks"),
    State("mantine-provider", "forceColorScheme"),
    prevent_initial_call=True,
)
def toggle_color_scheme(_n_clicks: int, current: str) -> tuple[str, str, str]:
    if current == "dark":
        return "light", "radix-icons:moon", "light"
    return "dark", "radix-icons:sun", "dark"
