from src.stack_analyzer import analyze_job_fit, analyze_stack_fit


def test_analyze_stack_fit_weighted_score_and_recommendations():
    dataset = [
        {"name": "Python", "category": "languages", "weight": 2.0, "trend": 1.0},
        {"name": "React", "category": "frontend", "weight": 1.0, "trend": 0.9},
        {"name": "Docker", "category": "devops", "weight": 1.0, "trend": 0.8},
        {"name": "Kubernetes", "category": "devops", "weight": 1.0, "trend": 1.0},
    ]
    user_skills = ["Python", "Docker"]

    result = analyze_stack_fit(user_skills=user_skills, dataset=dataset, top_market_limit=4)

    assert result["base_score"] > 50.0
    assert result["score"] <= result["base_score"]
    assert result["critical_penalty_applied"] <= 25.0
    assert "Python" in result["matching"]
    assert "Docker" in result["matching"]
    assert "React" in result["missing"]
    assert result["recommended"]
    assert result["category_score"]["languages"] == 100.0
    assert result["category_score"]["frontend"] == 0.0
    assert result["career_level"] in {"Junior", "Mid", "Senior"}
    assert "profile_type" in result
    assert any(
        combo["recommended_next"] == "Kubernetes"
        for combo in result["combo_recommendations"]
    )
    assert "career_path_recommendation" in result
    assert result["career_path_recommendation"]["target_role"]


def test_analyze_job_fit_returns_job_specific_gaps():
    dataset = [
        {"name": "React", "category": "frontend", "weight": 1.2, "trend": 0.9},
        {"name": "TypeScript", "category": "languages", "weight": 1.25, "trend": 1.0},
        {"name": "Docker", "category": "devops", "weight": 1.1, "trend": 0.9},
    ]

    result = analyze_job_fit(
        user_skills=["React"],
        job_skills=["React", "TypeScript", "Docker"],
        dataset=dataset,
    )

    assert result["job_fit_score"] > 0
    assert "React" in result["job_matching_skills"]
    assert "TypeScript" in result["job_missing_skills"]
    assert "TypeScript" in result["job_missing_critical"]
    assert "job_explainability" in result
    assert result["job_explainability"]["highest_uplift_skills"]


def test_analyze_stack_fit_builds_contextual_roadmap():
    dataset = [
        {"name": "Python", "category": "languages", "weight": 1.2, "trend": 1.0},
        {"name": "FastAPI", "category": "backend", "weight": 1.1, "trend": 1.0},
        {"name": "REST", "category": "backend", "weight": 1.0, "trend": 0.9},
        {"name": "Docker", "category": "devops", "weight": 1.1, "trend": 0.9},
        {"name": "Microservices", "category": "backend", "weight": 1.0, "trend": 0.9},
    ]
    text = "Software Engineer | Backend Developer | Python | APIs"
    result = analyze_stack_fit(
        user_skills=["Python"],
        dataset=dataset,
        profile_text=text,
        top_market_limit=5,
    )
    roadmap = result["contextual_roadmap"]
    assert roadmap["tracks"]
    assert "FastAPI" in result["recommended"]
