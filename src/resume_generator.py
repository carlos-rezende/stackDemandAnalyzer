"""
ATS resume generator (HTML + PDF).
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from xhtml2pdf import pisa

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE_DIR = PROJECT_ROOT / "templates"
DEFAULT_TEMPLATE_NAME = "resume_ats.html"


def _first_non_empty_line(text: str, fallback: str) -> str:
    for line in text.splitlines():
        clean = line.strip()
        if clean:
            return clean[:120]
    return fallback


def _split_candidate_bullets(text: str, limit: int = 6) -> list[str]:
    chunks = [part.strip() for part in re.split(r"[\n.;]", text or "") if part.strip()]
    return chunks[:limit]


def _build_experience_points(profile_text: str) -> list[str]:
    points = _split_candidate_bullets(profile_text, limit=7)
    if not points:
        return ["Experience details were not provided."]
    return points


def _build_project_points(matching: list[str]) -> list[str]:
    if not matching:
        return ["Build one portfolio project aligned with top demanded technologies."]
    project_line = ", ".join(matching[:6])
    return [
        f"Portfolio project focused on {project_line}.",
        "Documented architecture, APIs, and deployment decisions with measurable outcomes.",
    ]


def build_resume_context(
    profile_text: str,
    analysis: dict[str, Any],
    job_analysis: dict[str, Any] | None = None,
    full_name: str | None = None,
    headline: str | None = None,
    email: str | None = None,
    location: str | None = None,
) -> dict[str, Any]:
    matching = analysis.get("matching") or []
    missing = analysis.get("missing") or []
    recommended = analysis.get("recommended") or []
    score = float(analysis.get("score", 0.0))

    summary = [
        f"Technology professional with market alignment score of {score:.1f}%.",
        f"Strong coverage in {len(matching)} demanded skills, including {', '.join(matching[:5]) or 'core technologies'}.",
        "Focus on scalable systems, clean architecture, and continuous improvement.",
    ]

    skills_points = matching[:20]
    recommendation_points = [
        f"Prioritize these missing high-impact skills: {', '.join(recommended[:8]) or ', '.join(missing[:8]) or 'No critical gaps found'}.",
        "Target projects where required technologies appear together with delivery metrics.",
        "Use keywords from demanded stacks directly in role descriptions and achievements.",
    ]
    job_targeting_points: list[str] = []

    if job_analysis:
        job_fit_score = float(job_analysis.get("job_fit_score", 0.0))
        job_matching = job_analysis.get("job_matching_skills", []) or []
        job_missing = job_analysis.get("job_missing_skills", []) or []
        summary.insert(0, f"Resume tailored for target role with job fit score of {job_fit_score:.1f}%.")
        skills_points = (job_matching + skills_points)[:20]
        job_targeting_points = [
            f"Prioritize adding these job-critical skills: {', '.join(job_missing[:8]) or 'No missing requirements detected'}.",
            f"Highlight these direct matches in experience bullets: {', '.join(job_matching[:8]) or 'No direct matches found'}.",
        ]
        recommendation_points.insert(
            0,
            f"Role tailoring gap list: {', '.join(job_missing[:10]) or 'No relevant gaps found'}.",
        )

    return {
        "full_name": (full_name or "").strip() or _first_non_empty_line(profile_text, "Professional Candidate"),
        "headline": (headline or "").strip() or "Software Engineer",
        "email": (email or "").strip(),
        "location": (location or "").strip(),
        "summary_points": summary,
        "skills_points": skills_points,
        "experience_points": _build_experience_points(profile_text),
        "project_points": _build_project_points(matching),
        "recommendation_points": recommendation_points,
        "job_targeting_points": job_targeting_points,
    }


def render_resume_html(context: dict[str, Any], template_dir: Path | None = None) -> str:
    template_base = template_dir or DEFAULT_TEMPLATE_DIR
    env = Environment(
        loader=FileSystemLoader(str(template_base)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template(DEFAULT_TEMPLATE_NAME)
    return template.render(**context)


def html_to_pdf_bytes(html_string: str) -> bytes:
    output = BytesIO()
    result = pisa.CreatePDF(src=html_string, dest=output, encoding="utf-8")
    if result.err:
        raise RuntimeError(f"PDF generation failed with {result.err} error(s)")
    return output.getvalue()


def generate_resume_pdf(
    profile_text: str,
    analysis: dict[str, Any],
    job_analysis: dict[str, Any] | None = None,
    full_name: str | None = None,
    headline: str | None = None,
    email: str | None = None,
    location: str | None = None,
    template_dir: Path | None = None,
) -> bytes:
    context = build_resume_context(
        profile_text=profile_text,
        analysis=analysis,
        job_analysis=job_analysis,
        full_name=full_name,
        headline=headline,
        email=email,
        location=location,
    )
    html = render_resume_html(context=context, template_dir=template_dir)
    return html_to_pdf_bytes(html)
