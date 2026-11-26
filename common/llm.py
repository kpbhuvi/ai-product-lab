"""
Thin LLM client wrapper shared by every logic module.

Every tool in this app (PRD generator, Jira story generator, RAG assistant)
calls chat_completion(system_prompt, user_prompt) -> str. Keeping the actual
provider call in one place means the logic modules never touch API keys or
SDK details directly, and swapping providers later only means editing this
file.

Reads configuration from Streamlit secrets first (st.secrets), falling back
to plain environment variables so this also works outside of Streamlit
(e.g. in unit tests) as long as the env vars are set.
"""
from __future__ import annotations

import os

try:
    import streamlit as st
except ImportError:  # pragma: no cover - allows import outside Streamlit
    st = None

DEFAULT_MODEL = "claude-sonnet-4-5-20250929"


def _get_config(key: str, default: str | None = None) -> str | None:
    if st is not None:
        try:
            if key in st.secrets:
                return st.secrets[key]
        except Exception:
            pass
    return os.environ.get(key, default)


def get_provider_info() -> dict:
    """Used by common.ui.render_provider_banner to show what's configured."""
    return {
        "provider": "Anthropic",
        "model": _get_config("ANTHROPIC_MODEL", DEFAULT_MODEL),
        "configured": bool(_get_config("ANTHROPIC_API_KEY")),
    }


def chat_completion(system_prompt: str, user_prompt: str, max_tokens: int = 3000,
                     temperature: float = 0.4) -> str:
    """Sends a single-turn prompt to Claude and returns the raw text reply."""
    api_key = _get_config("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add it to .streamlit/secrets.toml "
            "(local) or your Streamlit Cloud app's Secrets settings (deployed)."
        )

    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    model = _get_config("ANTHROPIC_MODEL", DEFAULT_MODEL)

    # `temperature` is accepted by chat_completion() for API compatibility but is
    # not forwarded: current Anthropic SDK versions reject it on messages.create().
    message = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return "".join(
        block.text for block in message.content if getattr(block, "type", None) == "text"
    ).strip()
