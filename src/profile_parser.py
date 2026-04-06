"""
Profile parser:
- extract skills with keyword matching
- normalize synonyms
- remove duplicates
- return structured JSON-like dict
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

SYNONYM_MAP = {
    "reactjs": "react",
    "react.js": "react",
    "node": "node.js",
    "nodejs": "node.js",
    "js": "javascript",
    "ts": "typescript",
}


def _normalize_token(token: str) -> str:
    value = token.strip().lower()
    value = re.sub(r"\s+", " ", value)
    return SYNONYM_MAP.get(value, value)


def _build_pattern(skill_name: str) -> re.Pattern[str]:
    escaped = re.escape(skill_name)
    return re.compile(rf"(?<![\w#+.-]){escaped}(?![\w#+.-])", re.IGNORECASE)


def extract_skills(text: str, skill_names: list[str]) -> list[str]:
    """Return deduplicated canonical skills found in text."""
    if not text or not text.strip():
        return []

    normalized_skill_index: dict[str, str] = {}
    for name in skill_names:
        normalized_skill_index[_normalize_token(name)] = name

    found: dict[str, str] = {}
    for skill_name in skill_names:
        pattern = _build_pattern(skill_name)
        if pattern.search(text):
            normalized = _normalize_token(skill_name)
            canonical = normalized_skill_index.get(normalized, skill_name)
            found[normalized] = canonical

    # Explicit synonym checks for short aliases like "js" and "ts".
    lowered = text.lower()
    alias_patterns = {
        "js": r"(?<![a-z0-9])js(?![a-z0-9])",
        "ts": r"(?<![a-z0-9])ts(?![a-z0-9])",
        "node": r"(?<![a-z0-9])node(?![a-z0-9])",
        "reactjs": r"(?<![a-z0-9])reactjs(?![a-z0-9])",
        "nodejs": r"(?<![a-z0-9])nodejs(?![a-z0-9])",
    }
    for alias, pattern in alias_patterns.items():
        if re.search(pattern, lowered):
            normalized = _normalize_token(alias)
            if normalized in normalized_skill_index:
                found[normalized] = normalized_skill_index[normalized]

    return sorted(found.values(), key=str.lower)


def parse_profile(text: str, dataset: list[dict[str, Any]]) -> dict[str, Any]:
    """Extract profile skills and return structured parser output."""
    skills = extract_skills(text=text, skill_names=[row["name"] for row in dataset])

    by_category: dict[str, list[str]] = defaultdict(list)
    category_by_skill = {row["name"].lower(): row["category"] for row in dataset}
    for skill in skills:
        category = category_by_skill.get(skill.lower(), "other")
        by_category[category].append(skill)

    return {
        "skills": skills,
        "skills_count": len(skills),
        "skills_by_category": dict(by_category),
        "raw_text_length": len(text or ""),
    }
