from src.ranking_engine import compute_ranking


def test_compute_ranking_returns_expected_structure():
    dataset = [
        {"name": "A", "category": "cat1", "weight": 2.0, "trend": 0.8},
        {"name": "B", "category": "cat1", "weight": 1.0, "trend": 1.0},
        {"name": "C", "category": "cat2", "weight": 1.5, "trend": 0.9},
    ]

    result = compute_ranking(dataset=dataset)

    assert "top_10" in result
    assert "by_category" in result
    assert "trending" in result
    assert result["top_10"][0]["name"] == "A"
    assert "cat1" in result["by_category"]
    assert result["by_category"]["cat1"]["count"] == 2


def test_compute_ranking_includes_user_insights():
    dataset = [
        {"name": "React", "category": "frontend", "weight": 2.0, "trend": 0.9},
        {"name": "Python", "category": "languages", "weight": 1.8, "trend": 0.95},
    ]
    history_payloads = [
        {"parsed": {"skills": ["React", "Python"]}},
        {"parsed": {"skills": ["React"]}},
    ]

    result = compute_ranking(dataset=dataset, history_payloads=history_payloads)

    assert "user_insights" in result
    assert result["user_insights"]["total_profiles_analyzed"] == 2
    assert result["user_insights"]["real_profile_top_20"][0]["name"] == "React"


def test_compute_ranking_includes_real_weekly_trend():
    dataset = [
        {"name": "Terraform", "category": "devops", "weight": 1.2, "trend": 1.0},
        {"name": "React", "category": "frontend", "weight": 1.1, "trend": 0.9},
    ]
    history_entries = [
        {
            "created_at": "2026-03-18T10:00:00+00:00",
            "payload": {"parsed": {"skills": ["React"]}},
        },
        {
            "created_at": "2026-03-25T10:00:00+00:00",
            "payload": {"parsed": {"skills": ["React", "Terraform"]}},
        },
    ]

    result = compute_ranking(dataset=dataset, history_entries=history_entries)
    assert "real_weekly_trend" in result
    assert any(row["skill"] == "Terraform" for row in result["real_weekly_trend"])
