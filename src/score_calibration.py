"""
Score calibration helpers based on analysis history payloads.
"""

from __future__ import annotations

from statistics import mean
from typing import Any


def summarize_score_distribution(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {
            "count": 0,
            "avg_score": 0.0,
            "min_score": 0.0,
            "max_score": 0.0,
            "zero_score_ratio": 0.0,
        }

    scores = [float(row.get("score", 0.0) or 0.0) for row in rows]
    zero_count = sum(1 for value in scores if value <= 0.0001)
    return {
        "count": len(scores),
        "avg_score": round(mean(scores), 2),
        "min_score": round(min(scores), 2),
        "max_score": round(max(scores), 2),
        "zero_score_ratio": round((zero_count / len(scores)) * 100.0, 2),
    }


def calibrate_preview_from_history(history_payloads: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Build aggregate metrics from persisted analysis payloads.
    Used to monitor if scoring is too harsh.
    """
    analysis_rows = []
    for payload in history_payloads:
        analysis = payload.get("analysis", {}) if isinstance(payload, dict) else {}
        if not isinstance(analysis, dict):
            continue
        analysis_rows.append(
            {
                "score": analysis.get("score", 0.0),
                "base_score": analysis.get("base_score", 0.0),
                "missing_critical_count": analysis.get("missing_critical_count", 0),
                "critical_penalty_applied": analysis.get("critical_penalty_applied", 0.0),
            }
        )

    score_stats = summarize_score_distribution(analysis_rows)
    if not analysis_rows:
        return {"score_stats": score_stats, "penalty_stats": {}}

    avg_missing_critical = mean(float(r["missing_critical_count"]) for r in analysis_rows)
    avg_penalty = mean(float(r["critical_penalty_applied"]) for r in analysis_rows)

    return {
        "score_stats": score_stats,
        "penalty_stats": {
            "avg_missing_critical": round(avg_missing_critical, 2),
            "avg_penalty_applied": round(avg_penalty, 2),
        },
    }
