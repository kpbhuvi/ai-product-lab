"""
Small Streamlit UI helpers shared by every page: a banner showing which LLM
provider/model is configured, and a wrapper that turns any exception raised
by a logic-layer call into a friendly st.error instead of a stack trace.
"""
from __future__ import annotations

from typing import Callable, TypeVar

import streamlit as st

from common.llm import get_provider_info

T = TypeVar("T")


def render_provider_banner() -> None:
    """Shows a small caption indicating which model will be used, or a
    warning if no API key is configured yet."""
    info = get_provider_info()
    if info["configured"]:
        st.caption(f"⚡ Powered by {info['provider']} · `{info['model']}`")
    else:
        st.warning(
            "No ANTHROPIC_API_KEY configured yet. Add it to "
            "`.streamlit/secrets.toml` locally, or in your Streamlit Cloud "
            "app's **Settings → Secrets** once deployed, then rerun.",
            icon="🔑",
        )


def run_with_error_handling(fn: Callable[..., T], *args, **kwargs) -> T | None:
    """Calls fn(*args, **kwargs) and returns its result. On any exception,
    shows a readable st.error and returns None instead of crashing the page."""
    try:
        return fn(*args, **kwargs)
    except RuntimeError as e:
        # Typically our own "API key not set" message from common.llm
        st.error(str(e))
        return None
    except ValueError as e:
        st.error(f"Couldn't complete that request: {e}")
        return None
    except Exception as e:  # noqa: BLE001 - deliberately broad, this is a UI boundary
        st.error(f"Something went wrong: {e}")
        return None
