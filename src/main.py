"""
Main FastAPI application for Stack Career Analyzer.
"""

from __future__ import annotations

import os
import re
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pypdf import PdfReader

from src.database import (
    DEFAULT_STACKS_JSON,
    ensure_db_ready,
    get_analysis_export,
    get_dataset,
    get_history_entries,
    get_history_payloads,
    get_score_history,
    save_analysis_history,
)
from src.linkedin_loader import load_linkedin_text
from src.profile_parser import parse_profile
from src.ranking_engine import compute_ranking
from src.resume_generator import generate_resume_pdf
from src.score_calibration import calibrate_preview_from_history
from src.stack_analyzer import analysis_dataframe, analyze_job_fit, analyze_stack_fit

_db_env = os.environ.get("CAREER_ANALYZER_DB", "").strip()
DB_PATH = Path(_db_env) if _db_env else None
_conn = None


def _looks_like_url_only_text(value: str) -> bool:
    text = (value or "").strip().lower()
    if not text:
        return False
    # If manual text is basically a URL, it is not valid profile content.
    return bool(
        re.fullmatch(r"https?://\S+", text)
        or re.fullmatch(r"www\.\S+", text)
        or re.fullmatch(r"linkedin\.com/\S+", text)
    )


def _get_conn():
    global _conn
    if _conn is None:
        _conn = ensure_db_ready(db_path=DB_PATH, json_path=DEFAULT_STACKS_JSON)
    return _conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    _get_conn()
    yield
    global _conn
    if _conn is not None:
        _conn.close()
        _conn = None


app = FastAPI(title="Stack Career Analyzer", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _extract_text_from_pdf(file_bytes: bytes) -> str:
    if not file_bytes:
        return ""
    reader = PdfReader(BytesIO(file_bytes))
    lines: list[str] = []
    for page in reader.pages:
        lines.append(page.extract_text() or "")
    return "\n".join(lines).strip()


async def _resolve_input_text(
    linkedin_url: str | None,
    manual_text: str | None,
    pdf_file: UploadFile | None,
) -> tuple[str, str, str | None]:
    """
    Priority:
    1) LinkedIn URL
    2) PDF
    3) Manual text
    """
    linkedin_url = (linkedin_url or "").strip()
    manual_text = (manual_text or "").strip()

    if linkedin_url:
        loaded = load_linkedin_text(linkedin_url)
        if loaded:
            return loaded, "linkedin_url", linkedin_url

    if pdf_file is not None:
        file_bytes = await pdf_file.read()
        extracted = _extract_text_from_pdf(file_bytes=file_bytes)
        if extracted:
            return extracted, "pdf", linkedin_url or None

    if manual_text and not _looks_like_url_only_text(manual_text):
        return manual_text, "manual_text", linkedin_url or None

    return "", "empty", linkedin_url or None


def _build_analysis_payload(profile_text: str) -> dict[str, Any]:
    conn = _get_conn()
    dataset = get_dataset(conn)
    parsed = parse_profile(text=profile_text, dataset=dataset)
    analysis = analyze_stack_fit(
        user_skills=parsed["skills"],
        dataset=dataset,
        profile_text=profile_text,
    )
    dataframe_rows = analysis_dataframe(parsed["skills"], dataset).to_dict(orient="records")
    return {
        "parsed": parsed,
        "analysis": analysis,
        "table": dataframe_rows,
        "dataset_size": len(dataset),
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "stack-career-analyzer"}


@app.get("/api/ranking")
def ranking() -> dict[str, Any]:
    conn = _get_conn()
    dataset = get_dataset(conn)
    history_payloads = get_history_payloads(conn, limit=3000)
    history_entries = get_history_entries(conn, limit=3000)
    return compute_ranking(
        dataset=dataset,
        history_payloads=history_payloads,
        history_entries=history_entries,
    )


@app.get("/api/history/scores")
def history_scores(limit: int = 300) -> dict[str, Any]:
    conn = _get_conn()
    rows = get_score_history(conn, limit=limit)
    return {"points": rows}


@app.get("/api/score/calibrate-preview")
def score_calibrate_preview(limit: int = 1000) -> dict[str, Any]:
    conn = _get_conn()
    history_payloads = get_history_payloads(conn, limit=limit)
    return calibrate_preview_from_history(history_payloads)


@app.get("/api/export/{history_id}")
def export_analysis(history_id: int) -> dict[str, Any]:
    conn = _get_conn()
    payload = get_analysis_export(conn, history_id=history_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Analysis history entry not found.")
    return payload


@app.post("/api/analyze")
async def analyze(
    linkedin_url: str | None = Form(default=None),
    manual_text: str | None = Form(default=None),
    pdf_file: UploadFile | None = File(default=None),
    job_description: str | None = Form(default=None),
) -> dict[str, Any]:
    profile_text, source, source_url = await _resolve_input_text(
        linkedin_url=linkedin_url,
        manual_text=manual_text,
        pdf_file=pdf_file,
    )
    if not profile_text:
        raise HTTPException(
            status_code=400,
            detail="No valid profile input found. Provide LinkedIn URL, PDF, or manual text.",
        )

    payload = _build_analysis_payload(profile_text=profile_text)
    conn = _get_conn()
    dataset = get_dataset(conn)
    analysis = payload["analysis"]
    job_analysis = None
    if job_description and job_description.strip():
        parsed_job = parse_profile(text=job_description, dataset=dataset)
        job_analysis = analyze_job_fit(
            user_skills=payload["parsed"]["skills"],
            job_skills=parsed_job["skills"],
            dataset=dataset,
        )
    history_id = save_analysis_history(
        conn=conn,
        input_source=source,
        linkedin_url=source_url,
        score=analysis["score"],
        matched_count=len(analysis["matching"]),
        missing_count=len(analysis["missing"]),
        payload=payload,
    )

    return {
        "history_id": history_id,
        "input_source": source,
        "profile_text": profile_text,
        "score": analysis["score"],
        "base_score": analysis["base_score"],
        "category_coverage": analysis["category_coverage"],
        "missing_critical_count": analysis["missing_critical_count"],
        "missing_critical": analysis["missing_critical"],
        "critical_penalty_applied": analysis["critical_penalty_applied"],
        "matching": analysis["matching"],
        "missing": analysis["missing"],
        "recommended": analysis["recommended"],
        "combo_recommendations": analysis["combo_recommendations"],
        "career_path_recommendation": analysis["career_path_recommendation"],
        "contextual_roadmap": analysis["contextual_roadmap"],
        "strong_skills": analysis["strong_skills"],
        "category_score": analysis["category_score"],
        "cluster_score": analysis["cluster_score"],
        "profile_type": analysis["profile_type"],
        "career_level": analysis["career_level"],
        "weight_model_level": analysis["weight_model_level"],
        "skills_count": payload["parsed"]["skills_count"],
        "skills_extracted": payload["parsed"]["skills"],
        "job_analysis": job_analysis,
        "table": payload["table"],
    }


@app.post("/api/compare-job")
async def compare_job(
    linkedin_url: str | None = Form(default=None),
    manual_text: str | None = Form(default=None),
    pdf_file: UploadFile | None = File(default=None),
    job_description: str | None = Form(default=None),
) -> dict[str, Any]:
    if not job_description or not job_description.strip():
        raise HTTPException(status_code=400, detail="job_description is required.")

    profile_text, source, _ = await _resolve_input_text(
        linkedin_url=linkedin_url,
        manual_text=manual_text,
        pdf_file=pdf_file,
    )
    if not profile_text:
        raise HTTPException(status_code=400, detail="No valid profile input found.")

    conn = _get_conn()
    dataset = get_dataset(conn)
    profile_parsed = parse_profile(text=profile_text, dataset=dataset)
    job_parsed = parse_profile(text=job_description, dataset=dataset)
    result = analyze_job_fit(
        user_skills=profile_parsed["skills"],
        job_skills=job_parsed["skills"],
        dataset=dataset,
    )
    result["input_source"] = source
    return result


@app.post("/api/resume")
async def resume(
    linkedin_url: str | None = Form(default=None),
    manual_text: str | None = Form(default=None),
    pdf_file: UploadFile | None = File(default=None),
    full_name: str | None = Form(default=None),
    headline: str | None = Form(default=None),
    email: str | None = Form(default=None),
    location: str | None = Form(default=None),
    job_description: str | None = Form(default=None),
) -> Response:
    profile_text, _, _ = await _resolve_input_text(
        linkedin_url=linkedin_url,
        manual_text=manual_text,
        pdf_file=pdf_file,
    )
    if not profile_text:
        raise HTTPException(
            status_code=400,
            detail="No valid profile input found to generate resume.",
        )

    payload = _build_analysis_payload(profile_text=profile_text)
    analysis = payload["analysis"]
    job_analysis = None
    if job_description and job_description.strip():
        conn = _get_conn()
        dataset = get_dataset(conn)
        job_parsed = parse_profile(text=job_description, dataset=dataset)
        job_analysis = analyze_job_fit(
            user_skills=payload["parsed"]["skills"],
            job_skills=job_parsed["skills"],
            dataset=dataset,
        )
    try:
        pdf_bytes = generate_resume_pdf(
            profile_text=profile_text,
            analysis=analysis,
            full_name=full_name,
            headline=headline,
            email=email,
            location=location,
            job_analysis=job_analysis,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Resume generation failed: {exc!s}") from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="resume_ats.pdf"'},
    )
