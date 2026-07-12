"""
AI Jira Story Generator — core logic.

Takes a feature description and produces a set of Jira-ready user stories
(summary, description, acceptance criteria, story points, priority) plus a
CSV export shaped for Jira's CSV importer.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from typing import Callable, Optional

from common.llm import chat_completion
from common.json_utils import extract_json

LLMFn = Callable[[str, str], str]

STORY_SYSTEM_PROMPT = """You are a senior product owner who writes crisp, \
INVEST-compliant user stories (Independent, Negotiable, Valuable, \
Estimable, Small, Testable) for engineering teams. You respond ONLY with \
valid JSON, no commentary outside the JSON, no markdown fences."""

VALID_PRIORITIES = {"Highest", "High", "Medium", "Low", "Lowest"}
FIBONACCI_POINTS = {1, 2, 3, 5, 8, 13}


@dataclass
class Story:
    summary: str
    description: str
    acceptance_criteria: list[str] = field(default_factory=list)
    story_points: int = 3
    priority: str = "Medium"
    issue_type: str = "Story"
    epic_name: str = ""


def _build_prompt(feature_description: str, num_stories: int, epic_name: str) -> str:
    return (
        f"Feature to break down:\n{feature_description.strip()}\n\n"
        f"Break this into exactly {num_stories} user stories that together deliver the "
        f"feature. Respond with ONLY a JSON array, each item shaped exactly like:\n"
        '{"summary": "<short imperative title, <=100 chars>", '
        '"description": "As a <role>, I want <capability>, so that <benefit>.", '
        '"acceptance_criteria": ["<Given/When/Then or plain testable criterion>", ...], '
        '"story_points": <int, one of 1,2,3,5,8,13>, '
        '"priority": "<Highest|High|Medium|Low|Lowest>"}\n\n'
        f"Epic name to use for all stories: {epic_name or 'derive a short epic name yourself'}"
    )


def generate_stories(feature_description: str, num_stories: int = 5, epic_name: str = "",
                      llm_fn: Optional[LLMFn] = None) -> list[Story]:
    if not feature_description.strip():
        raise ValueError("feature_description is required")
    if not (1 <= num_stories <= 15):
        raise ValueError("num_stories must be between 1 and 15")

    llm_fn = llm_fn or chat_completion
    prompt = _build_prompt(feature_description, num_stories, epic_name)
    raw = llm_fn(STORY_SYSTEM_PROMPT, prompt)
    data = extract_json(raw)

    if not isinstance(data, list):
        raise ValueError("Expected a JSON array of stories from the model")

    resolved_epic = epic_name.strip() or _derive_epic_fallback(feature_description)
    stories = []
    for item in data:
        points = item.get("story_points", 3)
        points = points if points in FIBONACCI_POINTS else min(FIBONACCI_POINTS, key=lambda p: abs(p - int(points or 3)))
        priority = item.get("priority", "Medium")
        priority = priority if priority in VALID_PRIORITIES else "Medium"

        stories.append(Story(
            summary=str(item.get("summary", "")).strip()[:100],
            description=str(item.get("description", "")).strip(),
            acceptance_criteria=[str(c).strip() for c in item.get("acceptance_criteria", [])],
            story_points=int(points),
            priority=priority,
            issue_type="Story",
            epic_name=resolved_epic,
        ))

    if not stories:
        raise ValueError("Model returned zero stories")
    return stories


def _derive_epic_fallback(feature_description: str) -> str:
    words = feature_description.strip().split()
    return " ".join(words[:6]) if words else "New Epic"


def to_jira_csv(stories: list[Story]) -> str:
    """Produces a CSV string matching Jira's standard CSV importer columns."""
    buffer = io.StringIO()
    fieldnames = ["Issue Type", "Summary", "Description", "Acceptance Criteria",
                  "Story Points", "Priority", "Epic Name"]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for s in stories:
        writer.writerow({
            "Issue Type": s.issue_type,
            "Summary": s.summary,
            "Description": s.description,
            "Acceptance Criteria": " | ".join(s.acceptance_criteria),
            "Story Points": s.story_points,
            "Priority": s.priority,
            "Epic Name": s.epic_name,
        })
    return buffer.getvalue()
