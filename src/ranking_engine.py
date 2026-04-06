"""
Ranking engine for demanded stacks.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from typing import Any


def _min_max_normalize(value: float, min_value: float, max_value: float) -> float:
    if max_value <= min_value:
        return 100.0
    return ((value - min_value) / (max_value - min_value)) * 100.0


def _compute_user_ranking(
    history_payloads: list[dict[str, Any]],
    market_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    profile_counter: Counter[str] = Counter()
    valid_profiles = 0

    for payload in history_payloads:
        parsed = payload.get("parsed", {}) if isinstance(payload, dict) else {}
        skills = parsed.get("skills", []) if isinstance(parsed, dict) else []
        unique_skills = {str(skill).strip() for skill in skills if str(skill).strip()}
        if not unique_skills:
            continue
        valid_profiles += 1
        profile_counter.update(unique_skills)

    user_top = []
    if valid_profiles > 0:
        for name, count in profile_counter.most_common(20):
            user_top.append(
                {
                    "name": name,
                    "profiles_count": count,
                    "profile_ratio": round((count / valid_profiles) * 100.0, 2),
                }
            )

    user_ratio_by_skill = {
        row["name"]: row["profile_ratio"] for row in user_top
    }
    market_vs_users = []
    for row in sorted(market_rows, key=lambda r: r["weight"], reverse=True)[:20]:
        market_vs_users.append(
            {
                "name": row["name"],
                "category": row["category"],
                "market_weight": row["weight"],
                "market_trend": row["trend"],
                "user_profile_ratio": user_ratio_by_skill.get(row["name"], 0.0),
            }
        )

    return {
        "total_profiles_analyzed": valid_profiles,
        "real_profile_top_20": user_top,
        "market_vs_users": market_vs_users,
    }


def _compute_real_weekly_trend(history_entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    weekly_skill_counts: dict[str, Counter[str]] = defaultdict(Counter)
    weekly_profile_counts: Counter[str] = Counter()

    for entry in history_entries:
        created_at = str(entry.get("created_at", "")).strip()
        payload = entry.get("payload", {}) if isinstance(entry, dict) else {}
        parsed = payload.get("parsed", {}) if isinstance(payload, dict) else {}
        skills = parsed.get("skills", []) if isinstance(parsed, dict) else []
        unique_skills = {str(skill).strip() for skill in skills if str(skill).strip()}
        if not created_at or not unique_skills:
            continue
        try:
            dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            continue
        week_key = f"{dt.isocalendar().year}-W{dt.isocalendar().week:02d}"
        weekly_profile_counts[week_key] += 1
        weekly_skill_counts[week_key].update(unique_skills)

    weeks = sorted(weekly_profile_counts.keys())
    if len(weeks) < 2:
        return []

    current_week = weeks[-1]
    previous_week = weeks[-2]
    current_profiles = weekly_profile_counts[current_week] or 1
    previous_profiles = weekly_profile_counts[previous_week] or 1

    all_skills = set(weekly_skill_counts[current_week].keys()) | set(
        weekly_skill_counts[previous_week].keys()
    )
    trend_rows = []
    for skill in all_skills:
        current_ratio = (weekly_skill_counts[current_week][skill] / current_profiles) * 100.0
        previous_ratio = (weekly_skill_counts[previous_week][skill] / previous_profiles) * 100.0
        growth = current_ratio - previous_ratio
        trend_rows.append(
            {
                "skill": skill,
                "current_week": current_week,
                "previous_week": previous_week,
                "current_ratio": round(current_ratio, 2),
                "previous_ratio": round(previous_ratio, 2),
                "growth_weekly": round(growth, 2),
            }
        )

    trend_rows.sort(key=lambda row: row["growth_weekly"], reverse=True)
    return trend_rows[:15]


def compute_ranking(
    dataset: list[dict[str, Any]],
    history_payloads: list[dict[str, Any]] | None = None,
    history_entries: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Compute:
    - top_10 by weight
    - by_category aggregation
    - trending by (weight * trend)
    """
    clean_rows = []
    for row in dataset:
        name = str(row.get("name", "")).strip()
        if not name:
            continue
        category = str(row.get("category", "other")).strip().lower() or "other"
        weight = float(row.get("weight", 1.0) or 1.0)
        trend = float(row.get("trend", 0.5) or 0.5)
        clean_rows.append(
            {
                "name": name,
                "category": category,
                "weight": weight,
                "trend": trend,
                "trend_score": round(weight * trend, 4),
            }
        )

    if clean_rows:
        weight_values = [row["weight"] for row in clean_rows]
        trend_score_values = [row["trend_score"] for row in clean_rows]
        weight_min, weight_max = min(weight_values), max(weight_values)
        trend_min, trend_max = min(trend_score_values), max(trend_score_values)
        for row in clean_rows:
            row["weight_pct"] = round(
                _min_max_normalize(row["weight"], weight_min, weight_max),
                2,
            )
            row["trend_score_pct"] = round(
                _min_max_normalize(row["trend_score"], trend_min, trend_max),
                2,
            )
    else:
        weight_min = weight_max = 0.0
        trend_min = trend_max = 0.0

    top_10 = sorted(clean_rows, key=lambda r: r["weight"], reverse=True)[:10]
    trending = sorted(clean_rows, key=lambda r: r["trend_score"], reverse=True)[:15]

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in clean_rows:
        buckets[row["category"]].append(row)

    by_category: dict[str, dict[str, Any]] = {}
    for category, rows in buckets.items():
        rows_sorted = sorted(rows, key=lambda r: r["weight"], reverse=True)
        avg_weight = sum(r["weight"] for r in rows) / len(rows)
        avg_trend = sum(r["trend"] for r in rows) / len(rows)
        by_category[category] = {
            "count": len(rows),
            "avg_weight": round(avg_weight, 4),
            "avg_trend": round(avg_trend, 4),
            "top_skills": [r["name"] for r in rows_sorted[:5]],
        }
    if by_category:
        avg_weight_values = [item["avg_weight"] for item in by_category.values()]
        avg_min, avg_max = min(avg_weight_values), max(avg_weight_values)
        for item in by_category.values():
            item["avg_weight_pct"] = round(
                _min_max_normalize(item["avg_weight"], avg_min, avg_max),
                2,
            )
    else:
        avg_min = avg_max = 0.0

    response = {
        "top_10": top_10,
        "by_category": by_category,
        "trending": trending,
        "ranking_meta": {
            "normalization": "min_max_0_100",
            "weight_min": round(weight_min, 4),
            "weight_max": round(weight_max, 4),
            "trend_score_min": round(trend_min, 4),
            "trend_score_max": round(trend_max, 4),
            "category_avg_weight_min": round(avg_min, 4),
            "category_avg_weight_max": round(avg_max, 4),
        },
    }
    if history_payloads is not None:
        response["user_insights"] = _compute_user_ranking(
            history_payloads=history_payloads,
            market_rows=clean_rows,
        )
    if history_entries is not None:
        response["real_weekly_trend"] = _compute_real_weekly_trend(history_entries)
    return response
