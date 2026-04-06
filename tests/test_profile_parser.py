from src.profile_parser import parse_profile


def test_parse_profile_normalizes_synonyms_and_deduplicates():
    dataset = [
        {"name": "React", "category": "frontend", "weight": 1.2, "trend": 0.9},
        {"name": "JavaScript", "category": "languages", "weight": 1.2, "trend": 0.9},
        {"name": "TypeScript", "category": "languages", "weight": 1.2, "trend": 0.9},
        {"name": "Node.js", "category": "backend", "weight": 1.2, "trend": 0.9},
    ]
    text = "ReactJS developer with JS, TS and Node experience. Also React.js projects."

    parsed = parse_profile(text=text, dataset=dataset)

    assert "React" in parsed["skills"]
    assert "JavaScript" in parsed["skills"]
    assert "TypeScript" in parsed["skills"]
    assert "Node.js" in parsed["skills"]
    assert parsed["skills_count"] == 4
    assert parsed["skills_by_category"]["frontend"] == ["React"]
