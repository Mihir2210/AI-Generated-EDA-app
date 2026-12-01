"""
config.py – Centralised configuration for the EDA Streamlit app.

Resolution order for every setting:
  1.  st.secrets  (Streamlit Community Cloud / local secrets.toml)
  2.  os.environ  (populated from .env via python-dotenv at import time)
  3.  Hard-coded default (only for model names – never for the API key)
"""

from __future__ import annotations

import os
from dotenv import load_dotenv

# Load .env file for local development (no-op in Streamlit Cloud)
load_dotenv()


# Values containing these tokens are treated as unfilled placeholders, so a
# placeholder in one source never hides a real key in another source.
_PLACEHOLDER_TOKENS = (
    "YOUR_KEY",
    "YOUR-API-KEY",
    "YOUR_API_KEY",
    "PASTE_YOUR",
    "PASTE-YOUR",
)


def _is_placeholder(value: str) -> bool:
    """True for empty strings and obvious template values."""
    upper = value.strip().upper()
    return not upper or any(token in upper for token in _PLACEHOLDER_TOKENS)


def _get_secret(key: str, default: str | None = None) -> str | None:
    """
    Return a config value by checking st.secrets first, then os.environ,
    then the provided default.  Works identically on Streamlit Cloud and
    locally without code changes.
    """
    # 1. Try Streamlit secrets (gracefully handle import / key errors)
    try:
        import streamlit as st
        value = st.secrets.get(key)
        if value is not None and not _is_placeholder(str(value)):
            return str(value).strip()
    except Exception:  # noqa: BLE001 – st.secrets may not exist yet
        pass

    # 2. Fall back to environment variable
    value = os.getenv(key)
    if value is not None and not _is_placeholder(value):
        return value.strip()

    # 3. Fall back to hard-coded default (if any)
    return default


# ── Public constants ─────────────────────────────────────────────────────────

# Google Gemini API (https://ai.google.dev/gemini-api/docs)
GEMINI_API_KEY: str | None = _get_secret("GEMINI_API_KEY")
GEMINI_BASE_URL: str = (
    _get_secret("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta")
    or "https://generativelanguage.googleapis.com/v1beta"
)

# Model names change over time. These are current, generally available IDs and
# can be overridden from st.secrets or environment variables without editing
# this file. Image generation requires a paid Gemini API tier.
GEMINI_TEXT_MODEL: str = (
    _get_secret("GEMINI_TEXT_MODEL", "gemini-3.5-flash-lite")
    or "gemini-3.5-flash-lite"
)
GEMINI_IMAGE_MODEL: str = (
    _get_secret("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
    or "gemini-3.1-flash-image"
)
