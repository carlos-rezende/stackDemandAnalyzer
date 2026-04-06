from src.score_calibration import calibrate_preview_from_history


def test_calibrate_preview_from_history_returns_metrics():
    history_payloads = [
        {
            "analysis": {
                "score": 40.0,
                "base_score": 55.0,
                "missing_critical_count": 3,
                "critical_penalty_applied": 7.5,
            }
        },
        {
            "analysis": {
                "score": 0.0,
                "base_score": 12.0,
                "missing_critical_count": 8,
                "critical_penalty_applied": 20.0,
            }
        },
    ]

    result = calibrate_preview_from_history(history_payloads)
    assert result["score_stats"]["count"] == 2
    assert "zero_score_ratio" in result["score_stats"]
    assert result["penalty_stats"]["avg_penalty_applied"] > 0
