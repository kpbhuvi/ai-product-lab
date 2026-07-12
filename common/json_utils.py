"""
Robust JSON extraction from LLM text output.

Models occasionally wrap JSON in markdown code fences or add a stray
sentence before/after the JSON object despite being told not to. This
strips that noise before parsing so callers (critique_prd, generate_stories)
don't have to.
"""
from __future__ import annotations

import json
import re

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)


def extract_json(raw: str):
    """Parses raw model output into a Python object (dict or list).

    Tries a direct json.loads first; if that fails, strips markdown code
    fences and/or extracts the first balanced {...} or [...] block and
    tries again. Raises ValueError with the offending text if all of that
    still doesn't parse.
    """
    if raw is None:
        raise ValueError("No text to parse as JSON.")

    text = raw.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    cleaned = _FENCE_RE.sub("", text).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse JSON from model output:\n{raw[:500]}")
