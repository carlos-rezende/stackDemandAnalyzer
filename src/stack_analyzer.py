"""
Stack analyzer with weighted market alignment scoring.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import pandas as pd


def _normalize(value: str) -> str:
    return value.strip().lower()


_PROFILE_CLUSTERS = {
    "frontend_stack": {"frontend"},
    "backend_stack": {"backend", "databases"},
    "devops_stack": {"devops", "cloud"},
    "data_ai_stack": {"data_engineering", "ai_ml"},
}

_SKILL_COMBOS = {
    "React": "TypeScript",
    "Docker": "Kubernetes",
    "AWS": "Terraform",
    "Python": "FastAPI",
    "Node.js": "TypeScript",
}

_CAREER_PATHS = {
    "DevOps Engineer": ["Docker", "Kubernetes", "Terraform", "CI/CD", "AWS", "Linux"],
    "Backend Engineer": ["Python", "Node.js", "PostgreSQL", "REST", "Microservices", "Docker"],
    "Frontend Engineer": ["React", "TypeScript", "Next.js", "Tailwind CSS", "GraphQL", "Jest"],
    "Data Engineer": ["Python", "SQL", "Kafka", "Airflow", "dbt", "Spark"],
}

_FOCUS_TRACK_KEYWORDS = {
    "backend": ["backend", "api", "microservices", "python", "node.js", "django", "fastapi"],
    "fullstack": ["full stack", "fullstack", "react", "frontend", "backend"],
    "data_ai": [
        "data science",
        "artificial intelligence",
        "ai",
        "machine learning",
        "ml",
        "llm",
    ],
    "security": [
        "cybersecurity",
        "red team",
        "offensive security",
        "penetration testing",
        "pentest",
        "security",
    ],
    "devops": ["devops", "docker", "kubernetes", "terraform", "ci/cd", "cloud"],
}

_FOCUS_TRACK_ROADMAP = {
    "backend": {
        "label": "Backend Engineering",
        "skills": ["Python", "FastAPI", "REST", "PostgreSQL", "Docker", "Microservices"],
    },
    "fullstack": {
        "label": "Full Stack Engineering",
        "skills": ["React", "TypeScript", "Node.js", "REST", "PostgreSQL", "Docker"],
    },
    "data_ai": {
        "label": "Data / AI Engineering",
        "skills": ["Python", "SQL", "Machine Learning", "PyTorch", "MLOps", "Vector Database"],
    },
    "security": {
        "label": "Cybersecurity / Offensive",
        "skills": ["Security", "Linux", "Python", "Docker", "OWASP", "SIEM"],
    },
    "devops": {
        "label": "DevOps / Platform",
        "skills": ["Docker", "Kubernetes", "Terraform", "CI/CD", "AWS", "Linux"],
    },
}

_LEVEL_CATEGORY_MULTIPLIERS = {
    "Junior": {
        "frontend": 1.05,
        "backend": 1.0,
        "languages": 1.0,
        "devops": 0.95,
        "cloud": 0.95,
        "ai_ml": 0.95,
    },
    "Mid": {
        "frontend": 1.0,
        "backend": 1.05,
        "languages": 1.0,
        "devops": 1.0,
        "cloud": 1.0,
        "ai_ml": 1.0,
    },
    "Senior": {
        "frontend": 0.95,
        "backend": 1.08,
        "languages": 1.0,
        "devops": 1.12,
        "cloud": 1.1,
        "ai_ml": 1.06,
    },
}

_SENIOR_KEYWORDS = ("kubernetes", "terraform", "microservices", "mlops", "architecture")
_JUNIOR_KEYWORDS = ("html", "css", "bootstrap")


def _detect_profile_type(cluster_scores: dict[str, float]) -> str:
    frontend = cluster_scores.get("frontend_stack", 0.0)
    backend = cluster_scores.get("backend_stack", 0.0)
    devops = cluster_scores.get("devops_stack", 0.0)
    data_ai = cluster_scores.get("data_ai_stack", 0.0)

    if frontend >= 45 and backend >= 45:
        return "Fullstack Profile"
    if devops >= 50:
        return "DevOps Profile"
    if backend >= 50:
        return "Backend Profile"
    if frontend >= 50:
        return "Frontend Profile"
    if data_ai >= 45:
        return "Data/AI Profile"
    return "Generalist Profile"


def _detect_career_level(
    user_skill_count: int,
    covered_categories: int,
    matched_weight_sum: float,
) -> str:
    if user_skill_count >= 16 and covered_categories >= 5 and matched_weight_sum >= 12:
        return "Senior"
    if user_skill_count >= 8 and covered_categories >= 3 and matched_weight_sum >= 6:
        return "Mid"
    return "Junior"


def _effective_weight(row: dict[str, Any], level: str) -> float:
    category = str(row.get("category", "other")).lower()
    name = _normalize(str(row.get("name", "")))
    base_weight = float(row.get("weight", 1.0))
    multiplier = _LEVEL_CATEGORY_MULTIPLIERS.get(level, {}).get(category, 1.0)

    # Fine-grained adjustment so senior-heavy keywords are valued more at senior level.
    if level == "Senior" and any(key in name for key in _SENIOR_KEYWORDS):
        multiplier += 0.1
    if level == "Senior" and any(key in name for key in _JUNIOR_KEYWORDS):
        multiplier -= 0.08
    return max(0.1, base_weight * multiplier)


def _build_career_path_recommendation(
    profile_type: str,
    user_key_set: set[str],
    dataset: list[dict[str, Any]],
) -> dict[str, Any]:
    profile_to_path = {
        "DevOps Profile": "DevOps Engineer",
        "Backend Profile": "Backend Engineer",
        "Frontend Profile": "Frontend Engineer",
        "Data/AI Profile": "Data Engineer",
        "Fullstack Profile": "Backend Engineer",
    }
    target_path = profile_to_path.get(profile_type, "Backend Engineer")
    roadmap_skills = _CAREER_PATHS[target_path]
    dataset_by_name = {row["name"].lower(): row for row in dataset}

    missing = []
    for skill in roadmap_skills:
        if _normalize(skill) not in user_key_set:
            row = dataset_by_name.get(_normalize(skill), {})
            missing.append(
                {
                    "skill": skill,
                    "market_weight": float(row.get("weight", 0.8)),
                    "trend": float(row.get("trend", 0.6)),
                }
            )
    missing_sorted = sorted(
        missing,
        key=lambda item: item["market_weight"] * item["trend"],
        reverse=True,
    )

    return {
        "target_role": target_path,
        "roadmap_skills": roadmap_skills,
        "roadmap_missing": missing_sorted,
    }


def _infer_focus_tracks(profile_text: str, user_key_set: set[str]) -> list[str]:
    text = _normalize(profile_text or "")
    tracks: list[str] = []
    for track, keywords in _FOCUS_TRACK_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            tracks.append(track)
            continue
        # Secondary signal from skills
        if track == "backend" and any(skill in user_key_set for skill in {"python", "node.js", "fastapi", "django"}):
            tracks.append(track)
        elif track == "fullstack" and any(skill in user_key_set for skill in {"react", "typescript", "node.js"}):
            tracks.append(track)
        elif track == "data_ai" and any(skill in user_key_set for skill in {"machine learning", "pytorch", "tensorflow"}):
            tracks.append(track)
        elif track == "devops" and any(skill in user_key_set for skill in {"docker", "kubernetes", "terraform"}):
            tracks.append(track)
    return tracks


def _build_contextual_roadmap(
    profile_text: str,
    user_key_set: set[str],
    dataset: list[dict[str, Any]],
) -> dict[str, Any]:
    tracks = _infer_focus_tracks(profile_text, user_key_set)
    if not tracks:
        return {"tracks": [], "contextual_missing": [], "action_plan": []}

    dataset_index = {_normalize(row["name"]): row for row in dataset}
    track_sections = []
    missing_aggregate = []
    for track in tracks:
        config = _FOCUS_TRACK_ROADMAP.get(track, {})
        label = config.get("label", track)
        track_skills = config.get("skills", [])
        track_missing = []
        for skill in track_skills:
            if _normalize(skill) in user_key_set:
                continue
            row = dataset_index.get(_normalize(skill), {})
            entry = {
                "skill": skill,
                "weight": float(row.get("weight", 0.85)),
                "trend": float(row.get("trend", 0.75)),
                "track": label,
            }
            track_missing.append(entry)
            missing_aggregate.append(entry)
        track_missing.sort(key=lambda item: item["weight"] * item["trend"], reverse=True)
        track_sections.append(
            {
                "track": track,
                "label": label,
                "required_skills": track_skills,
                "missing_skills": [item["skill"] for item in track_missing],
            }
        )

    missing_aggregate.sort(key=lambda item: item["weight"] * item["trend"], reverse=True)
    top_missing = []
    seen = set()
    for item in missing_aggregate:
        key = _normalize(item["skill"])
        if key in seen:
            continue
        seen.add(key)
        top_missing.append(item["skill"])
        if len(top_missing) >= 12:
            break

    action_plan = [
        "Prioritize one focus track at a time and complete 2 portfolio projects per track.",
        "Add measurable outcomes for each implemented skill in your profile and resume.",
        "Re-run the analyzer after each project milestone to monitor progress.",
    ]
    return {
        "tracks": track_sections,
        "contextual_missing": top_missing,
        "action_plan": action_plan,
    }


def analyze_stack_fit(
    user_skills: list[str],
    dataset: list[dict[str, Any]],
    profile_text: str = "",
    top_market_limit: int = 80,
    recommended_limit: int = 15,
    critical_skills_limit: int = 12,
    critical_gap_penalty: float = 2.5,
    max_critical_penalty: float = 25.0,
) -> dict[str, Any]:
    """
    Score formula:
    score = (matched_weight_sum / total_market_weight) * 100
    """
    user_key_set = {_normalize(skill) for skill in user_skills if skill.strip()}
    raw_user_skill_count = len(user_key_set)

    ranked_market = sorted(
        dataset,
        key=lambda row: (float(row["weight"]) * float(row["trend"])),
        reverse=True,
    )[:top_market_limit]

    # Provisional level detection with original weights.
    provisional_matched_sum = sum(
        float(row["weight"])
        for row in ranked_market
        if _normalize(row["name"]) in user_key_set
    )
    provisional_categories = {
        row["category"]
        for row in ranked_market
        if _normalize(row["name"]) in user_key_set
    }
    provisional_level = _detect_career_level(
        user_skill_count=raw_user_skill_count,
        covered_categories=len(provisional_categories),
        matched_weight_sum=provisional_matched_sum,
    )

    weighted_market = []
    for row in ranked_market:
        weighted = dict(row)
        weighted["effective_weight"] = _effective_weight(row, provisional_level)
        weighted_market.append(weighted)

    total_market_weight = sum(float(row["effective_weight"]) for row in weighted_market) or 1.0
    matched_rows = [row for row in weighted_market if _normalize(row["name"]) in user_key_set]
    missing_rows = [row for row in weighted_market if _normalize(row["name"]) not in user_key_set]
    matched_weight_sum = sum(float(row["effective_weight"]) for row in matched_rows)

    base_score = (matched_weight_sum / total_market_weight) * 100.0

    strong_skills = sorted(
        matched_rows,
        key=lambda row: (float(row["effective_weight"]) * float(row["trend"])),
        reverse=True,
    )
    recommended = sorted(
        missing_rows,
        key=lambda row: (float(row["effective_weight"]) * float(row["trend"])),
        reverse=True,
    )[:recommended_limit]

    category_totals: dict[str, float] = defaultdict(float)
    category_matched: dict[str, float] = defaultdict(float)
    for row in weighted_market:
        category = row["category"]
        weight = float(row["effective_weight"])
        category_totals[category] += weight
        if _normalize(row["name"]) in user_key_set:
            category_matched[category] += weight

    category_score = {}
    for category, total_weight in category_totals.items():
        matched_weight = category_matched.get(category, 0.0)
        category_score[category] = round((matched_weight / total_weight) * 100.0, 2)

    covered_categories = sum(1 for value in category_score.values() if value > 0)
    total_categories = len(category_score) or 1
    category_coverage = (covered_categories / total_categories) * 100.0

    critical_market = weighted_market[:critical_skills_limit]
    missing_critical = [
        row["name"] for row in critical_market if _normalize(row["name"]) not in user_key_set
    ]

    raw_penalty = len(missing_critical) * critical_gap_penalty
    applied_penalty = min(raw_penalty, max_critical_penalty)
    final_score = (base_score * 0.8) + (category_coverage * 0.2) - applied_penalty
    final_score = min(100.0, max(0.0, final_score))

    cluster_totals: dict[str, float] = defaultdict(float)
    cluster_matches: dict[str, float] = defaultdict(float)
    for row in weighted_market:
        row_category = row["category"]
        row_weight = float(row["effective_weight"])
        for cluster_name, cluster_categories in _PROFILE_CLUSTERS.items():
            if row_category in cluster_categories:
                cluster_totals[cluster_name] += row_weight
                if _normalize(row["name"]) in user_key_set:
                    cluster_matches[cluster_name] += row_weight

    cluster_score = {}
    for cluster_name, total_weight in cluster_totals.items():
        matched_weight = cluster_matches.get(cluster_name, 0.0)
        cluster_score[cluster_name] = round((matched_weight / (total_weight or 1.0)) * 100.0, 2)

    profile_type = _detect_profile_type(cluster_score)
    career_level = _detect_career_level(
        user_skill_count=len(user_key_set),
        covered_categories=covered_categories,
        matched_weight_sum=matched_weight_sum,
    )
    missing_key_set = {_normalize(name) for name in [row["name"] for row in missing_rows]}
    combo_recommendations = []
    for source_skill, target_skill in _SKILL_COMBOS.items():
        if _normalize(source_skill) in user_key_set and _normalize(target_skill) in missing_key_set:
            combo_recommendations.append(
                {"because_you_have": source_skill, "recommended_next": target_skill}
            )
    career_path = _build_career_path_recommendation(
        profile_type=profile_type,
        user_key_set=user_key_set,
        dataset=dataset,
    )
    contextual = _build_contextual_roadmap(
        profile_text=profile_text,
        user_key_set=user_key_set,
        dataset=dataset,
    )
    contextual_missing = contextual.get("contextual_missing", [])
    if contextual_missing:
        recommended_output = contextual_missing[:recommended_limit]
    else:
        recommended_output = [row["name"] for row in recommended]

    return {
        "score": round(final_score, 2),
        "base_score": round(base_score, 2),
        "category_coverage": round(category_coverage, 2),
        "missing_critical_count": len(missing_critical),
        "missing_critical": missing_critical,
        "critical_penalty_applied": round(applied_penalty, 2),
        "matching": [row["name"] for row in strong_skills],
        "missing": [row["name"] for row in missing_rows],
        "recommended": recommended_output,
        "strong_skills": [row["name"] for row in strong_skills[:12]],
        "category_score": category_score,
        "cluster_score": cluster_score,
        "profile_type": profile_type,
        "career_level": career_level,
        "weight_model_level": provisional_level,
        "combo_recommendations": combo_recommendations,
        "career_path_recommendation": career_path,
        "contextual_roadmap": contextual,
        "matched_weight_sum": round(matched_weight_sum, 4),
        "total_market_weight": round(total_market_weight, 4),
    }


def analysis_dataframe(user_skills: list[str], dataset: list[dict[str, Any]]) -> pd.DataFrame:
    """Tabular view for UI and export."""
    user_key_set = {_normalize(skill) for skill in user_skills if skill.strip()}
    rows = []
    for row in dataset:
        rows.append(
            {
                "skill": row["name"],
                "category": row["category"],
                "weight": float(row["weight"]),
                "trend": float(row["trend"]),
                "in_profile": _normalize(row["name"]) in user_key_set,
            }
        )
    return pd.DataFrame(rows)


def analyze_job_fit(
    user_skills: list[str],
    job_skills: list[str],
    dataset: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Compare user profile against a specific job description skill set.
    """
    user_key_set = {_normalize(skill) for skill in user_skills if skill.strip()}
    job_key_set = {_normalize(skill) for skill in job_skills if skill.strip()}

    weight_by_skill = {_normalize(row["name"]): float(row["weight"]) for row in dataset}

    matching = sorted(
        [skill for skill in job_skills if _normalize(skill) in user_key_set],
        key=str.lower,
    )
    missing = sorted(
        [skill for skill in job_skills if _normalize(skill) not in user_key_set],
        key=str.lower,
    )

    total_job_weight = sum(weight_by_skill.get(key, 0.7) for key in job_key_set) or 1.0
    matched_weight = sum(
        weight_by_skill.get(_normalize(skill), 0.7)
        for skill in matching
    )
    fit_score = round((matched_weight / total_job_weight) * 100.0, 2)

    critical_missing = [
        skill
        for skill in missing
        if weight_by_skill.get(_normalize(skill), 0.7) >= 1.1
    ]

    impact_rows = []
    for skill in missing:
        skill_weight = weight_by_skill.get(_normalize(skill), 0.7)
        impact = round((skill_weight / total_job_weight) * 100.0, 2)
        projected = round(min(100.0, fit_score + impact), 2)
        impact_rows.append(
            {
                "skill": skill,
                "score_impact": impact,
                "projected_score_if_added": projected,
            }
        )
    impact_rows.sort(key=lambda row: row["score_impact"], reverse=True)

    explainability = {
        "score_drop_reasons": [
            f"Missing {row['skill']} reduces fit by ~{row['score_impact']} points."
            for row in impact_rows[:5]
        ],
        "highest_uplift_skills": impact_rows[:5],
    }

    return {
        "job_fit_score": fit_score,
        "job_matching_skills": matching,
        "job_missing_skills": missing,
        "job_missing_critical": critical_missing,
        "job_skills_count": len(job_key_set),
        "job_explainability": explainability,
    }
