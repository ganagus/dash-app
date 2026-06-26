"""Application configuration loaded from environment variables.

Values are read once at import time. ``python-dotenv`` loads a local ``.env``
file when present (development); in containers the values come from the real
environment / compose ``environment`` block.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_title: str = os.getenv("APP_TITLE", "Dash Sample")
    debug: bool = _as_bool(os.getenv("DEBUG"), default=False)
    environment: str = os.getenv("ENVIRONMENT", "production")
    # Claude API model for the Asisten page (the key itself is read by the SDK
    # from ANTHROPIC_API_KEY at call time — never store it here).
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-opus-4-8")
