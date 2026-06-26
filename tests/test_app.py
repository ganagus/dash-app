"""Smoke tests for the Dash app."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from datetime import date  # noqa: E402

from app import server  # noqa: E402
from data.sales import PRODUCTS, PROVINCES, START_DATE, load_sales  # noqa: E402
from pages.hello_world import CATEGORIES, random_bar_figure  # noqa: E402
from pages.home import greet  # noqa: E402


def test_server_is_flask():
    # gunicorn serves `server`; it must be a WSGI/Flask app.
    assert callable(server)
    assert server.name


def test_greet_with_name():
    assert greet("  Agus ") == "Hello, Agus!"


def test_greet_empty():
    assert greet("") == "Type your name above 👆"
    assert greet(None) == "Type your name above 👆"


def test_random_bar_figure():
    fig = random_bar_figure()
    bar = fig.data[0]
    assert tuple(bar.x) == tuple(CATEGORIES)
    assert len(bar.y) == len(CATEGORIES)
    assert all(1 <= v <= 100 for v in bar.y)


def test_sales_dataset_shape():
    df = load_sales()
    assert set(df.columns) == {"date", "province", "product", "units", "revenue"}
    assert set(df["product"].unique()) == set(PRODUCTS)
    assert set(df["province"].unique()) == set(PROVINCES)
    assert len(PRODUCTS) == 8


def test_sales_date_range():
    df = load_sales()
    assert df["date"].min().date() == START_DATE
    assert df["date"].max().date() == date.today()
    assert (df["units"] >= 0).all()


def test_sales_is_deterministic():
    # Seeded generation must be stable across calls.
    assert int(load_sales()["units"].sum()) == int(load_sales()["units"].sum())


def test_assistant_build_chart_from_spec():
    # The chart builder is pure (no API call) — verify it maps a spec to a figure.
    from pages.assistant import build_chart_from_spec

    spec = {
        "chart_type": "bar",
        "metric": "units",
        "group_by": "province",
        "provinces": ["Bali"],
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
    }
    fig, caption = build_chart_from_spec(spec)
    assert fig.data  # at least one trace
    assert "unit" in caption


def test_assistant_build_chart_empty_raises():
    from pages.assistant import build_chart_from_spec

    spec = {
        "chart_type": "bar",
        "metric": "units",
        "group_by": "product",
        "start_date": "1999-01-01",
        "end_date": "1999-12-31",
    }
    try:
        build_chart_from_spec(spec)
        raise AssertionError("expected ValueError for empty data")
    except ValueError:
        pass
