# Dash Sample

A [Plotly Dash](https://dash.plotly.com/) application scaffolded for containerized
deployment. Themed with [Dash Mantine Components](https://www.dash-mantine-components.com/)
(Mantine v7) for a modern look, with a light/dark toggle. Served by **gunicorn** in
production, with a hot-reload mode for local development — both inside and outside Docker.

> Mantine 2.x requires React 18; `app.py` sets this via `_dash_renderer._set_react_version`
> and loads the Mantine CSS bundle through `external_stylesheets=dmc.styles.ALL`. Charts use
> the `mantine_light` Plotly template so they match the UI.

## Project layout

```
.
├── src/
│   ├── app.py             # Dash app + callbacks; exposes `server` (WSGI) for gunicorn
│   ├── config.py          # Settings from environment variables / .env
│   ├── layout.py          # App shell (Mantine theme, nav, dark/light toggle)
│   ├── gunicorn.conf.py   # Production server config
│   ├── data/
│   │   └── sales.py       # Seeded synthetic sales dataset (province × product × date)
│   └── pages/             # Dash Pages: home, hello-world, penjualan, asisten (Claude-powered)
├── tests/
│   └── test_app.py        # Smoke tests
├── Dockerfile             # Multi-stage, non-root, healthcheck
├── docker-compose.yml     # `web` (prod) + `dev` (hot-reload) services
├── requirements.txt       # Runtime deps
├── requirements-dev.txt   # + lint/test tooling
├── pyproject.toml         # ruff / black / pytest config
└── .env.example           # Copy to .env
```

## Local development (no Docker)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell:  .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env

python src/app.py               # http://localhost:8050 (hot-reload via DEBUG=true)
```

Run tests / lint:

```bash
pytest
ruff check .
black --check .
```

## Run with Docker

Production-style (gunicorn):

```bash
docker compose up --build web        # http://localhost:8050
```

Development (live source mount + Dash hot-reload):

```bash
docker compose --profile dev up dev
```

Build / run the image directly:

```bash
docker build -t dash-sample .
docker run --rm -p 8050:8050 --env-file .env dash-sample
```

## Configuration

All config comes from environment variables (see `.env.example`):

| Variable          | Default       | Purpose                                  |
| ----------------- | ------------- | ---------------------------------------- |
| `APP_TITLE`       | `Dash Sample` | Browser title / heading                  |
| `ENVIRONMENT`     | `production`  | Shown in UI; label your environment      |
| `DEBUG`           | `false`       | Dash dev server + hot-reload when `true` |
| `PORT`            | `8050`        | Listen port                              |
| `WEB_CONCURRENCY` | CPU-derived   | gunicorn worker count                    |
| `LOG_LEVEL`       | `info`        | gunicorn log level                       |
| `ANTHROPIC_API_KEY` | _(unset)_   | Claude API key — enables the `/asisten` chart assistant |
| `ANTHROPIC_MODEL` | `claude-opus-4-8` | Model used by `/asisten`             |

### Asisten page (Claude API)

`/asisten` lets you type a request in plain language ("tren penjualan Mio Z per bulan")
and Claude returns a **chart specification** via tool use; the app builds the Plotly
figure from the real dataset. Claude only picks from an enum-constrained vocabulary —
it never returns code or numbers, so the data stays server-side and prompt-injection-safe.

Set `ANTHROPIC_API_KEY` (get one at <https://console.anthropic.com/>) to enable it.
Without a key the page loads and shows a friendly notice instead of crashing. In
production, inject the key via a secrets manager rather than a plain env var.

## Deployment notes

- The container runs as a non-root user (`appuser`) and exposes a `HEALTHCHECK`.
- `app:server` is the WSGI entrypoint — point any orchestrator's gunicorn command at it.
- Keep `DEBUG=false` in production; the Dash dev server is single-process and not for prod.
