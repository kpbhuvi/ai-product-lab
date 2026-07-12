"""
AI Product Requirements (PRD) Generator — core logic.

Turns a rough feature idea + research notes into a structured PRD, then
runs a second pass that critiques and scores its own draft. UI code
(Streamlit) lives in pages/1_PRD_Generator.py and should not contain any
prompt-building or parsing logic — that all lives here so it can be
unit tested without a running app.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from common.llm import chat_completion
from common.json_utils import extract_json

LLMFn = Callable[[str, str], str]

PRD_SYSTEM_PROMPT = """You are a senior AI product manager writing precise, \
implementation-ready Product Requirements Documents (PRDs). Write in clear, \
concrete prose. Avoid vague filler like "leverage synergies". Every \
requirement should be specific enough for an engineer to estimate and an \
analyst to test against."""

CRITIQUE_SYSTEM_PROMPT = """You are a skeptical, experienced Head of Product \
reviewing a draft PRD before it goes to engineering. You look for missing \
edge cases, vague success metrics, scope creep, and unstated assumptions. \
You respond ONLY with valid JSON, no commentary outside the JSON."""


@dataclass
class PRDResult:
    prd_markdown: str
    critique_score: int
    critique_summary: str
    critique_issues: list[str]
    critique_strengths: list[str]


def _build_prd_prompt(feature_idea: str, research_notes: str, audience: str, constraints: str) -> str:
    parts = [
        f"Feature idea:\n{feature_idea.strip()}\n",
    ]
    if research_notes.strip():
        parts.append(f"Research / discovery notes:\n{research_notes.strip()}\n")
    if audience.strip():
        parts.append(f"Target audience / users:\n{audience.strip()}\n")
    if constraints.strip():
        parts.append(f"Known constraints (technical, timeline, budget, compliance):\n{constraints.strip()}\n")

    parts.append(
        "Write a full PRD in markdown with these sections, in this order:\n"
        "# <Feature Name>\n"
        "## Problem Statement\n"
        "## Goals & Success Metrics (specific, measurable)\n"
        "## Non-Goals\n"
        "## User Stories (as a table: As a / I want / So that)\n"
        "## Functional Requirements (numbered list, specific enough to estimate)\n"
        "## Edge Cases & Error States\n"
        "## Dependencies & Risks\n"
        "## Rollout Plan (phased if appropriate)\n"
        "## Open Questions\n"
    )
    return "\n".join(parts)


def generate_prd(feature_idea: str, research_notes: str = "", audience: str = "",
                  constraints: str = "", llm_fn: Optional[LLMFn] = None) -> str:
    """Returns the PRD as a markdown string."""
    if not feature_idea.strip():
        raise ValueError("feature_idea is required")

    llm_fn = llm_fn or chat_completion
    user_prompt = _build_prd_prompt(feature_idea, research_notes, audience, constraints)
    return llm_fn(PRD_SYSTEM_PROMPT, user_prompt).strip()


def critique_prd(prd_markdown: str, llm_fn: Optional[LLMFn] = None) -> dict:
    """Asks the model to score and critique a PRD draft. Returns a dict with
    keys: score (1-10 int), summary (str), issues (list[str]), strengths (list[str])."""
    if not prd_markdown.strip():
        raise ValueError("prd_markdown is required")

    llm_fn = llm_fn or chat_completion
    user_prompt = (
        "Review this PRD draft and respond with ONLY a JSON object shaped exactly like:\n"
        '{"score": <int 1-10>, "summary": "<one sentence verdict>", '
        '"issues": ["<specific gap or risk>", ...], '
        '"strengths": ["<what is genuinely solid>", ...]}\n\n'
        f"PRD DRAFT:\n{prd_markdown}"
    )
    raw = llm_fn(CRITIQUE_SYSTEM_PROMPT, user_prompt)
    data = extract_json(raw)

    return {
        "score": int(data.get("score", 0)),
        "summary": str(data.get("summary", "")),
        "issues": list(data.get("issues", [])),
        "strengths": list(data.get("strengths", [])),
    }


def generate_and_critique(feature_idea: str, research_notes: str = "", audience: str = "",
                           constraints: str = "", llm_fn: Optional[LLMFn] = None) -> PRDResult:
    prd = generate_prd(feature_idea, research_notes, audience, constraints, llm_fn=llm_fn)
    critique = critique_prd(prd, llm_fn=llm_fn)
    return PRDResult(
        prd_markdown=prd,
        critique_score=critique["score"],
        critique_summary=critique["summary"],
        critique_issues=critique["issues"],
        critique_strengths=critique["strengths"],
    )
