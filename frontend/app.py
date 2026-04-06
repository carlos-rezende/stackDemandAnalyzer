"""
Streamlit frontend for Stack Career Analyzer.
"""

from __future__ import annotations

import os
import json

import httpx
import pandas as pd
import streamlit as st

API_BASE = os.environ.get("STACK_CAREER_API", "http://127.0.0.1:8010").rstrip("/")
LOCAL_FALLBACK_API = "http://127.0.0.1:8010"

I18N = {
    "app_title": {
        "pt": "Stack Career Analyzer",
        "en": "Stack Career Analyzer",
        "es": "Stack Career Analyzer",
    },
    "app_caption": {
        "pt": "Analisador local-first para stacks demandadas e curriculo ATS.",
        "en": "Local-first analyzer for demanded tech stacks and ATS resume generation.",
        "es": "Analizador local-first para stacks demandados y generacion de CV ATS.",
    },
    "backend": {"pt": "Backend", "en": "Backend", "es": "Backend"},
    "language": {"pt": "Idioma", "en": "Language", "es": "Idioma"},
    "api_url": {"pt": "URL da API", "en": "API URL", "es": "URL de la API"},
    "refresh_ranking": {"pt": "Atualizar ranking", "en": "Refresh ranking", "es": "Actualizar ranking"},
    "ranking_loaded": {"pt": "Ranking carregado.", "en": "Ranking loaded.", "es": "Ranking cargado."},
    "input_header": {"pt": "1) Entrada do perfil", "en": "1) Profile input", "es": "1) Entrada del perfil"},
    "linkedin_url": {
        "pt": "URL do perfil LinkedIn (prioridade 1)",
        "en": "LinkedIn profile URL (priority 1)",
        "es": "URL del perfil de LinkedIn (prioridad 1)",
    },
    "pdf_upload": {
        "pt": "Upload PDF do curriculo (prioridade 2)",
        "en": "Upload PDF resume (priority 2)",
        "es": "Subir PDF del CV (prioridad 2)",
    },
    "manual_text": {
        "pt": "Texto manual do perfil (prioridade 3)",
        "en": "Manual profile text (priority 3)",
        "es": "Texto manual del perfil (prioridad 3)",
    },
    "job_description": {
        "pt": "Descricao da vaga (opcional, para comparacao)",
        "en": "Optional job description (for vacancy comparison)",
        "es": "Descripcion de vacante (opcional, para comparacion)",
    },
    "analyze_profile": {"pt": "Analisar Perfil", "en": "Analyze Profile", "es": "Analizar Perfil"},
    "compare_job": {"pt": "Comparar com vaga", "en": "Compare with Job", "es": "Comparar con vacante"},
    "analysis_completed": {"pt": "Analise concluida.", "en": "Analysis completed.", "es": "Analisis completado."},
    "job_comparison_completed": {
        "pt": "Comparacao com vaga concluida.",
        "en": "Job comparison completed.",
        "es": "Comparacion con vacante completada.",
    },
    "score_meter": {"pt": "2) Medidor de score", "en": "2) Score meter", "es": "2) Medidor de score"},
    "career_score": {"pt": "Score de carreira", "en": "Career score", "es": "Score de carrera"},
    "matching_skills_count": {"pt": "Skills em match", "en": "Matching skills", "es": "Skills en match"},
    "missing_skills_count": {"pt": "Skills faltantes", "en": "Missing skills", "es": "Skills faltantes"},
    "extracted_skills_count": {"pt": "Skills extraidas", "en": "Extracted skills", "es": "Skills extraidas"},
    "missing_critical_count": {"pt": "Lacunas criticas", "en": "Missing critical", "es": "Brechas criticas"},
    "matching_header": {"pt": "3) Skills em match", "en": "3) Matching skills", "es": "3) Skills en match"},
    "missing_header": {"pt": "4) Skills faltantes", "en": "4) Missing skills", "es": "4) Skills faltantes"},
    "recommended_header": {"pt": "5) Skills recomendadas", "en": "5) Recommended skills", "es": "5) Skills recomendadas"},
    "smart_combos": {"pt": "Combos inteligentes", "en": "Smart combos", "es": "Combos inteligentes"},
    "critical_gaps": {"pt": "Lacunas criticas", "en": "Critical gaps", "es": "Brechas criticas"},
    "category_coverage": {"pt": "Cobertura por categoria", "en": "Category coverage", "es": "Cobertura por categoria"},
    "cluster_coverage": {"pt": "Cobertura por cluster", "en": "Cluster coverage", "es": "Cobertura por cluster"},
    "career_path": {"pt": "Recomendacao de trilha", "en": "Career path recommendation", "es": "Recomendacion de ruta"},
    "target_role": {"pt": "Papel alvo", "en": "Target role", "es": "Rol objetivo"},
    "details_table": {"pt": "Tabela detalhada de stacks", "en": "Detailed stack table", "es": "Tabla detallada de stacks"},
    "export_json": {"pt": "Exportar analise JSON", "en": "Export analysis JSON", "es": "Exportar analisis JSON"},
    "download_json": {"pt": "Baixar JSON da analise", "en": "Download analysis JSON", "es": "Descargar JSON del analisis"},
    "job_comparison_header": {"pt": "Comparacao com vaga", "en": "Job-specific comparison", "es": "Comparacion con vacante"},
    "job_fit_score": {"pt": "Score de aderencia", "en": "Job fit score", "es": "Score de ajuste"},
    "job_matching": {"pt": "Match na vaga", "en": "Job matching", "es": "Match en vacante"},
    "job_critical": {"pt": "Gaps criticos", "en": "Critical gaps", "es": "Brechas criticas"},
    "ranking_header": {"pt": "6) Ranking de stacks", "en": "6) Stack ranking", "es": "6) Ranking de stacks"},
    "top10": {"pt": "Top 10 stacks demandadas", "en": "Top 10 demanded stacks", "es": "Top 10 stacks demandadas"},
    "trending": {"pt": "Stacks em tendencia", "en": "Trending stacks", "es": "Stacks en tendencia"},
    "by_category": {"pt": "Por categoria", "en": "By category", "es": "Por categoria"},
    "real_profile_ranking": {
        "pt": "Ranking real de perfis (historico)",
        "en": "Real profile ranking (analysis history)",
        "es": "Ranking real de perfiles (historial)",
    },
    "market_vs_users": {"pt": "Mercado vs usuarios", "en": "Market vs users", "es": "Mercado vs usuarios"},
    "weekly_trend": {"pt": "Tendencia semanal real", "en": "Real weekly trend", "es": "Tendencia semanal real"},
    "rank_col": {"pt": "posicao", "en": "rank", "es": "posicion"},
    "name_col": {"pt": "nome", "en": "name", "es": "nombre"},
    "skill_col": {"pt": "skill", "en": "skill", "es": "skill"},
    "category_col": {"pt": "categoria", "en": "category", "es": "categoria"},
    "weight_col": {"pt": "peso", "en": "weight", "es": "peso"},
    "trend_col": {"pt": "tendencia", "en": "trend", "es": "tendencia"},
    "trend_score_col": {"pt": "score_tendencia", "en": "trend_score", "es": "score_tendencia"},
    "weight_pct_col": {"pt": "peso_percentual", "en": "weight_percent", "es": "peso_porcentual"},
    "trend_score_pct_col": {"pt": "score_tendencia_percentual", "en": "trend_score_percent", "es": "score_tendencia_porcentual"},
    "count_col": {"pt": "quantidade", "en": "count", "es": "cantidad"},
    "avg_weight_col": {"pt": "peso_medio", "en": "avg_weight", "es": "peso_promedio"},
    "avg_weight_pct_col": {"pt": "peso_medio_percentual", "en": "avg_weight_percent", "es": "peso_promedio_porcentual"},
    "avg_trend_col": {"pt": "tendencia_media", "en": "avg_trend", "es": "tendencia_media"},
    "profiles_count_col": {"pt": "perfis", "en": "profiles_count", "es": "perfiles"},
    "profile_ratio_col": {"pt": "percentual_perfis", "en": "profile_ratio", "es": "porcentaje_perfiles"},
    "market_weight_col": {"pt": "peso_mercado", "en": "market_weight", "es": "peso_mercado"},
    "market_trend_col": {"pt": "tendencia_mercado", "en": "market_trend", "es": "tendencia_mercado"},
    "user_profile_ratio_col": {"pt": "percentual_usuarios", "en": "user_profile_ratio", "es": "porcentaje_usuarios"},
    "current_week_col": {"pt": "semana_atual", "en": "current_week", "es": "semana_actual"},
    "previous_week_col": {"pt": "semana_anterior", "en": "previous_week", "es": "semana_anterior"},
    "growth_weekly_col": {"pt": "crescimento_semanal", "en": "growth_weekly", "es": "crecimiento_semanal"},
    "ranking_scale_info": {
        "pt": "Escala do ranking: 0 a 100 (normalizacao Min-Max).",
        "en": "Ranking scale: 0 to 100 (Min-Max normalization).",
        "es": "Escala del ranking: 0 a 100 (normalizacion Min-Max).",
    },
    "ranking_minmax_info": {
        "pt": "Min/Max usados -> peso: {wmin} / {wmax}, tendencia: {tmin} / {tmax}.",
        "en": "Min/Max used -> weight: {wmin} / {wmax}, trend: {tmin} / {tmax}.",
        "es": "Min/Max usados -> peso: {wmin} / {wmax}, tendencia: {tmin} / {tmax}.",
    },
    "score_evolution": {"pt": "Evolucao de score", "en": "Score evolution", "es": "Evolucion de score"},
    "load_score_history": {"pt": "Carregar historico de score", "en": "Load score history", "es": "Cargar historial de score"},
    "resume_header": {"pt": "7) Gerar curriculo", "en": "7) Generate resume", "es": "7) Generar CV"},
    "full_name": {"pt": "Nome completo", "en": "Full name", "es": "Nombre completo"},
    "headline": {"pt": "Titulo profissional", "en": "Professional headline", "es": "Titular profesional"},
    "email": {"pt": "Email", "en": "Email", "es": "Email"},
    "location": {"pt": "Localizacao", "en": "Location", "es": "Ubicacion"},
    "generate_pdf": {"pt": "Gerar PDF ATS", "en": "Generate ATS Resume PDF", "es": "Generar PDF ATS"},
    "download_pdf_header": {"pt": "8) Download PDF", "en": "8) Download PDF", "es": "8) Descargar PDF"},
    "download_pdf_button": {"pt": "Baixar curriculo ATS", "en": "Download ATS Resume", "es": "Descargar CV ATS"},
    "pdf_ready": {"pt": "PDF pronto para download.", "en": "PDF ready for download.", "es": "PDF listo para descargar."},
    "fallback_local": {
        "pt": "Fallback aplicado para backend local: {api}",
        "en": "Local backend fallback applied: {api}",
        "es": "Fallback aplicado al backend local: {api}",
    },
}


def _t(lang: str, key: str, **kwargs) -> str:
    raw = I18N.get(key, {}).get(lang) or I18N.get(key, {}).get("en") or key
    return raw.format(**kwargs) if kwargs else raw


def _looks_like_auth_gateway_error(response: httpx.Response) -> bool:
    if response.status_code != 401:
        return False
    try:
        payload = response.json()
    except ValueError:
        return False
    errors = payload.get("errors", [])
    return isinstance(errors, list) and "authorizationRequired" in errors


def _post_with_local_fallback(
    api_base: str,
    endpoint: str,
    data: dict,
    files: dict,
    timeout: int = 120,
) -> tuple[httpx.Response, str]:
    with httpx.Client(timeout=timeout) as client:
        response = client.post(f"{api_base}{endpoint}", data=data, files=files)
        if _looks_like_auth_gateway_error(response) and api_base.rstrip("/") != LOCAL_FALLBACK_API:
            fallback_response = client.post(
                f"{LOCAL_FALLBACK_API}{endpoint}",
                data=data,
                files=files,
            )
            if fallback_response.status_code == 200:
                return fallback_response, LOCAL_FALLBACK_API
            return fallback_response, LOCAL_FALLBACK_API
    return response, api_base


def _show_invalid_input_hint(
    response: httpx.Response,
    linkedin_url: str,
    manual_text: str,
    pdf_file,
) -> bool:
    if response.status_code != 400:
        return False
    try:
        payload = response.json()
    except ValueError:
        return False

    detail = str(payload.get("detail", ""))
    if "No valid profile input found" not in detail:
        return False

    linkedin_only = bool((linkedin_url or "").strip()) and not (manual_text or "").strip() and pdf_file is None
    if linkedin_only:
        st.error(
            {
                "pt": "A URL do LinkedIn foi enviada, mas a extracao falhou (authwall/bloqueio). Use texto manual ou PDF.",
                "en": "LinkedIn URL was sent, but extraction failed (authwall/block). Use manual text or PDF fallback.",
                "es": "Se envio la URL de LinkedIn, pero la extraccion fallo (authwall/bloqueo). Use texto manual o PDF.",
            }.get(st.session_state.get("lang", "pt"), "LinkedIn extraction failed.")
        )
    else:
        st.error(
            {
                "pt": "Nenhum conteudo valido foi extraido. Informe texto manual ou PDF.",
                "en": "No valid profile content was extracted. Provide manual text or PDF.",
                "es": "No se extrajo contenido valido del perfil. Proporcione texto manual o PDF.",
            }.get(st.session_state.get("lang", "pt"), "No valid input content.")
        )
    return True

st.set_page_config(page_title="Stack Career Analyzer", page_icon="📈", layout="wide")
st.title(_t(st.session_state.get("lang", "pt"), "app_title"))
st.caption(_t(st.session_state.get("lang", "pt"), "app_caption"))

if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "ranking" not in st.session_state:
    st.session_state.ranking = None
if "job_compare" not in st.session_state:
    st.session_state.job_compare = None
if "history_scores" not in st.session_state:
    st.session_state.history_scores = None

with st.sidebar:
    if "lang" not in st.session_state:
        st.session_state.lang = "pt"
    st.subheader(_t(st.session_state.lang, "backend"))
    st.session_state.lang = st.selectbox(
        _t(st.session_state.lang, "language"),
        options=["pt", "en", "es"],
        format_func=lambda code: {"pt": "Português", "en": "English", "es": "Español"}[code],
        index=["pt", "en", "es"].index(st.session_state.lang),
    )
    lang = st.session_state.lang
    api_base = st.text_input(_t(lang, "api_url"), value=API_BASE)
    if st.button(_t(lang, "refresh_ranking")):
        try:
            with httpx.Client(timeout=60) as client:
                response = client.get(f"{api_base}/api/ranking")
            if response.status_code == 200:
                st.session_state.ranking = response.json()
                st.success(_t(lang, "ranking_loaded"))
            elif _looks_like_auth_gateway_error(response):
                with httpx.Client(timeout=60) as client:
                    fallback_response = client.get(f"{LOCAL_FALLBACK_API}/api/ranking")
                if fallback_response.status_code == 200:
                    st.session_state.ranking = fallback_response.json()
                    st.success(_t(lang, "fallback_local", api=LOCAL_FALLBACK_API))
                else:
                    st.error(f"Ranking error {fallback_response.status_code}")
            else:
                st.error(f"Ranking error {response.status_code}")
        except httpx.HTTPError as exc:
            st.error(f"Failed to connect: {exc!s}")

lang = st.session_state.get("lang", "pt")
st.header(_t(lang, "input_header"))
linkedin_url = st.text_input(_t(lang, "linkedin_url"))
pdf_file = st.file_uploader(_t(lang, "pdf_upload"), type=["pdf"])
manual_text = st.text_area(
    _t(lang, "manual_text"),
    height=220,
    placeholder="Paste your profile, achievements, projects, and skills.",
)
job_description = st.text_area(
    _t(lang, "job_description"),
    height=160,
    placeholder="Paste the role description and required skills here.",
)

col_a, col_b = st.columns(2)
with col_a:
    analyze_clicked = st.button(_t(lang, "analyze_profile"), type="primary", use_container_width=True)
with col_b:
    compare_job_clicked = st.button(_t(lang, "compare_job"), use_container_width=True)


def _has_valid_profile_input(
    linkedin_url: str,
    pdf_file,
    manual_text: str,
) -> bool:
    return bool((linkedin_url or "").strip() or pdf_file is not None or (manual_text or "").strip())


def _render_coverage_section(title: str, values: dict) -> None:
    st.subheader(title)
    if not values:
        st.info("-")
        return

    rows = [
        {"name": key, "coverage_percent": float(value)}
        for key, value in values.items()
    ]
    df = pd.DataFrame(rows).sort_values("coverage_percent", ascending=False)
    st.dataframe(df, use_container_width=True, hide_index=True)

    for _, row in df.iterrows():
        label = f"{row['name']}: {row['coverage_percent']:.2f}%"
        st.write(label)
        st.progress(min(max(row["coverage_percent"] / 100.0, 0.0), 1.0))


def _rename_columns_for_lang(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    rename_map = {
        "rank": _t(lang, "rank_col"),
        "name": _t(lang, "name_col"),
        "skill": _t(lang, "skill_col"),
        "category": _t(lang, "category_col"),
        "weight": _t(lang, "weight_col"),
        "trend": _t(lang, "trend_col"),
        "trend_score": _t(lang, "trend_score_col"),
        "weight_pct": _t(lang, "weight_pct_col"),
        "trend_score_pct": _t(lang, "trend_score_pct_col"),
        "count": _t(lang, "count_col"),
        "avg_weight": _t(lang, "avg_weight_col"),
        "avg_weight_pct": _t(lang, "avg_weight_pct_col"),
        "avg_trend": _t(lang, "avg_trend_col"),
        "profiles_count": _t(lang, "profiles_count_col"),
        "profile_ratio": _t(lang, "profile_ratio_col"),
        "market_weight": _t(lang, "market_weight_col"),
        "market_trend": _t(lang, "market_trend_col"),
        "user_profile_ratio": _t(lang, "user_profile_ratio_col"),
        "current_week": _t(lang, "current_week_col"),
        "previous_week": _t(lang, "previous_week_col"),
        "growth_weekly": _t(lang, "growth_weekly_col"),
    }
    return df.rename(columns={col: rename_map[col] for col in df.columns if col in rename_map})


def _with_rank(df: pd.DataFrame) -> pd.DataFrame:
    ranked = df.reset_index(drop=True).copy()
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    return ranked


def _render_ranked_translated_table(df: pd.DataFrame, lang: str) -> None:
    if df.empty:
        st.info("-")
        return

    display_df = _rename_columns_for_lang(_with_rank(df), lang)
    rank_col = _t(lang, "rank_col")
    name_col = _t(lang, "name_col")
    skill_col = _t(lang, "skill_col")
    category_col = _t(lang, "category_col")

    column_config = {}
    if rank_col in display_df.columns:
        column_config[rank_col] = st.column_config.NumberColumn(rank_col, width="small")
    if name_col in display_df.columns:
        column_config[name_col] = st.column_config.TextColumn(name_col, width="medium")
    if skill_col in display_df.columns:
        column_config[skill_col] = st.column_config.TextColumn(skill_col, width="medium")
    if category_col in display_df.columns:
        column_config[category_col] = st.column_config.TextColumn(category_col, width="small")

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config=column_config,
    )


if analyze_clicked:
    if not _has_valid_profile_input(linkedin_url, pdf_file, manual_text):
        st.warning(
            "Informe pelo menos uma entrada de perfil: LinkedIn URL, PDF ou texto manual."
        )
        st.stop()
    form_data = {
        "linkedin_url": linkedin_url,
        "manual_text": manual_text,
        "job_description": job_description,
    }
    files = {}
    if pdf_file is not None:
        files["pdf_file"] = (pdf_file.name, pdf_file.getvalue(), "application/pdf")
    try:
        response, used_api = _post_with_local_fallback(
            api_base=api_base.rstrip("/"),
            endpoint="/api/analyze",
            data=form_data,
            files=files,
        )
        if response.status_code != 200:
            if _show_invalid_input_hint(response, linkedin_url, manual_text, pdf_file):
                st.stop()
            st.error(f"Analyze failed ({response.status_code}): {response.text}")
        else:
            st.session_state.analysis = response.json()
            if used_api != api_base.rstrip("/"):
                st.warning(_t(lang, "fallback_local", api=used_api))
            if (
                (linkedin_url or "").strip()
                and not (manual_text or "").strip()
                and int(st.session_state.analysis.get("skills_count", 0)) == 0
            ):
                st.warning(
                    {
                        "pt": "A URL foi processada, mas nenhuma skill foi extraida. Isso geralmente indica bloqueio do LinkedIn; use texto real do perfil ou PDF.",
                        "en": "URL was processed but no skills were extracted. This usually means LinkedIn blocked extraction; use real profile text or PDF.",
                        "es": "La URL fue procesada pero no se extrajeron skills. Esto suele indicar bloqueo de LinkedIn; use texto real del perfil o PDF.",
                    }.get(lang, "No skills extracted from URL.")
                )
            st.success(_t(lang, "analysis_completed"))
    except httpx.HTTPError as exc:
        st.error(f"Could not reach backend: {exc!s}")

if compare_job_clicked:
    if not _has_valid_profile_input(linkedin_url, pdf_file, manual_text):
        st.warning(
            "Para comparar com vaga, primeiro informe um perfil (LinkedIn URL, PDF ou texto manual)."
        )
        st.stop()
    if not (job_description or "").strip():
        st.warning("Informe também a descrição da vaga para comparar.")
        st.stop()
    form_data = {
        "linkedin_url": linkedin_url,
        "manual_text": manual_text,
        "job_description": job_description,
    }
    files = {}
    if pdf_file is not None:
        files["pdf_file"] = (pdf_file.name, pdf_file.getvalue(), "application/pdf")
    try:
        response, used_api = _post_with_local_fallback(
            api_base=api_base.rstrip("/"),
            endpoint="/api/compare-job",
            data=form_data,
            files=files,
        )
        if response.status_code != 200:
            if _show_invalid_input_hint(response, linkedin_url, manual_text, pdf_file):
                st.stop()
            st.error(f"Job comparison failed ({response.status_code}): {response.text}")
        else:
            st.session_state.job_compare = response.json()
            if used_api != api_base.rstrip("/"):
                st.warning(_t(lang, "fallback_local", api=used_api))
            st.success(_t(lang, "job_comparison_completed"))
    except httpx.HTTPError as exc:
        st.error(f"Could not compare with job: {exc!s}")

analysis = st.session_state.analysis
if analysis:
    st.header(_t(lang, "score_meter"))
    score_value = float(analysis.get("score", 0.0))
    st.metric(_t(lang, "career_score"), f"{score_value:.2f}")
    st.progress(min(max(score_value / 100.0, 0.0), 1.0))

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(_t(lang, "matching_skills_count"), len(analysis.get("matching", [])))
    col2.metric(_t(lang, "missing_skills_count"), len(analysis.get("missing", [])))
    col3.metric(_t(lang, "extracted_skills_count"), len(analysis.get("skills_extracted", [])))
    col4.metric(_t(lang, "missing_critical_count"), int(analysis.get("missing_critical_count", 0)))

    st.write(
        f"**Career level:** {analysis.get('career_level', 'N/A')} | "
        f"**Profile type:** {analysis.get('profile_type', 'N/A')} | "
        f"**Weight model:** {analysis.get('weight_model_level', 'N/A')}"
    )
    st.write(
        f"Base score: **{float(analysis.get('base_score', 0.0)):.2f}** | "
        f"Category coverage: **{float(analysis.get('category_coverage', 0.0)):.2f}%** | "
        f"Critical penalty: **{float(analysis.get('critical_penalty_applied', 0.0)):.2f}**"
    )

    st.header(_t(lang, "matching_header"))
    st.write(", ".join(analysis.get("matching", [])) or "-")

    st.header(_t(lang, "missing_header"))
    st.write(", ".join(analysis.get("missing", [])) or "-")

    st.header(_t(lang, "recommended_header"))
    st.write(", ".join(analysis.get("recommended", [])) or "-")
    combo_items = analysis.get("combo_recommendations", [])
    if combo_items:
        st.write(f"**{_t(lang, 'smart_combos')}**")
        for item in combo_items:
            st.write(
                f"- {item.get('because_you_have', '')} -> "
                f"{item.get('recommended_next', '')}"
            )
    st.write(f"**{_t(lang, 'critical_gaps')}**")
    st.write(", ".join(analysis.get("missing_critical", [])) or "-")

    _render_coverage_section(_t(lang, "category_coverage"), analysis.get("category_score", {}))
    _render_coverage_section(_t(lang, "cluster_coverage"), analysis.get("cluster_score", {}))
    career_path = analysis.get("career_path_recommendation", {})
    if career_path:
        st.subheader(_t(lang, "career_path"))
        st.write(f"**{_t(lang, 'target_role')}:** {career_path.get('target_role', 'N/A')}")
        roadmap_missing = career_path.get("roadmap_missing", [])
        if roadmap_missing:
            st.dataframe(roadmap_missing, use_container_width=True)
        else:
            st.write("Roadmap complete for current target path.")

    contextual = analysis.get("contextual_roadmap", {})
    tracks = contextual.get("tracks", []) if isinstance(contextual, dict) else []
    if tracks:
        st.subheader(
            {
                "pt": "Roadmap orientado ao seu perfil",
                "en": "Profile-driven roadmap",
                "es": "Roadmap orientado a tu perfil",
            }.get(lang, "Profile-driven roadmap")
        )
        for track in tracks:
            st.write(f"**{track.get('label', track.get('track', '-'))}**")
            st.write(
                {
                    "pt": "Skills faltantes:",
                    "en": "Missing skills:",
                    "es": "Skills faltantes:",
                }.get(lang, "Missing skills:")
                + " "
                + (", ".join(track.get("missing_skills", [])) or "-")
            )
        for step in contextual.get("action_plan", []):
            st.write(f"- {step}")

    with st.expander(_t(lang, "details_table")):
        st.dataframe(analysis.get("table", []), use_container_width=True)

    analysis_job = analysis.get("job_analysis")
    if analysis_job:
        st.subheader("Embedded job match from analyze")
        st.metric("Job fit score", f"{float(analysis_job.get('job_fit_score', 0.0)):.2f}%")
        st.write(", ".join(analysis_job.get("job_matching_skills", [])) or "-")

    st.subheader(_t(lang, "export_json"))
    st.download_button(
        label=_t(lang, "download_json"),
        data=json.dumps(analysis, ensure_ascii=False, indent=2),
        file_name=f"analysis_{analysis.get('history_id', 'latest')}.json",
        mime="application/json",
        use_container_width=True,
    )
    history_id = analysis.get("history_id")
    if history_id:
        st.caption(f"API export endpoint: GET /api/export/{history_id}")

job_compare = st.session_state.job_compare
if job_compare:
    st.header(_t(lang, "job_comparison_header"))
    jc1, jc2, jc3 = st.columns(3)
    jc1.metric(_t(lang, "job_fit_score"), f"{float(job_compare.get('job_fit_score', 0.0)):.2f}%")
    jc2.metric(_t(lang, "job_matching"), len(job_compare.get("job_matching_skills", [])))
    jc3.metric(_t(lang, "job_critical"), len(job_compare.get("job_missing_critical", [])))
    st.write("**Matching with job**")
    st.write(", ".join(job_compare.get("job_matching_skills", [])) or "-")
    st.write("**Missing for job**")
    st.write(", ".join(job_compare.get("job_missing_skills", [])) or "-")
    st.write("**Critical missing for job**")
    st.write(", ".join(job_compare.get("job_missing_critical", [])) or "-")
    explainability = job_compare.get("job_explainability", {})
    if explainability:
        st.write("**Why the score is lower**")
        for line in explainability.get("score_drop_reasons", []):
            st.write(f"- {line}")
        st.write("**Highest uplift skills**")
        st.dataframe(explainability.get("highest_uplift_skills", []), use_container_width=True)

st.header(_t(lang, "ranking_header"))
if st.session_state.ranking:
    ranking = st.session_state.ranking
    ranking_meta = ranking.get("ranking_meta", {})
    st.caption(_t(lang, "ranking_scale_info"))
    if ranking_meta:
        st.caption(
            _t(
                lang,
                "ranking_minmax_info",
                wmin=ranking_meta.get("weight_min", 0),
                wmax=ranking_meta.get("weight_max", 0),
                tmin=ranking_meta.get("trend_score_min", 0),
                tmax=ranking_meta.get("trend_score_max", 0),
            )
        )
    st.subheader(_t(lang, "top10"))
    top10_rows = ranking.get("top_10", [])
    if top10_rows:
        top10_df = pd.DataFrame(top10_rows)
        if {"name", "weight_pct"}.issubset(top10_df.columns):
            st.bar_chart(top10_df.set_index("name")[["weight_pct"]], use_container_width=True)
        _render_ranked_translated_table(top10_df, lang)
    else:
        st.info("-")

    st.subheader(_t(lang, "trending"))
    trending_rows = ranking.get("trending", [])
    if trending_rows:
        trending_df = pd.DataFrame(trending_rows)
        if {"name", "trend_score_pct"}.issubset(trending_df.columns):
            st.bar_chart(trending_df.set_index("name")[["trend_score_pct"]], use_container_width=True)
        _render_ranked_translated_table(trending_df, lang)
    else:
        st.info("-")

    st.subheader(_t(lang, "by_category"))
    by_category = ranking.get("by_category", {})
    if by_category:
        category_rows = []
        for category_name, values in by_category.items():
            category_rows.append(
                {
                    "category": category_name,
                    "count": values.get("count", 0),
                    "avg_weight": values.get("avg_weight", 0.0),
                    "avg_weight_pct": values.get("avg_weight_pct", 0.0),
                    "avg_trend": values.get("avg_trend", 0.0),
                }
            )
        category_df = pd.DataFrame(category_rows).sort_values("avg_weight", ascending=False)
        st.bar_chart(category_df.set_index("category")[["avg_weight_pct"]], use_container_width=True)
        _render_ranked_translated_table(category_df, lang)
    else:
        st.info("-")

    user_insights = ranking.get("user_insights", {})
    if user_insights:
        st.subheader(_t(lang, "real_profile_ranking"))
        st.caption(f"Profiles analyzed: {user_insights.get('total_profiles_analyzed', 0)}")
        real_profile_df = pd.DataFrame(user_insights.get("real_profile_top_20", []))
        if not real_profile_df.empty:
            _render_ranked_translated_table(real_profile_df, lang)
        else:
            st.info("-")

        st.subheader(_t(lang, "market_vs_users"))
        market_vs_df = pd.DataFrame(user_insights.get("market_vs_users", []))
        if not market_vs_df.empty:
            _render_ranked_translated_table(market_vs_df, lang)
        else:
            st.info("-")
    weekly_trend = ranking.get("real_weekly_trend", [])
    if weekly_trend:
        st.subheader(_t(lang, "weekly_trend"))
        weekly_df = pd.DataFrame(weekly_trend)
        if {"skill", "growth_weekly"}.issubset(weekly_df.columns):
            st.bar_chart(weekly_df.set_index("skill")[["growth_weekly"]], use_container_width=True)
        _render_ranked_translated_table(weekly_df, lang)
else:
    st.info("Load ranking from sidebar.")

st.subheader(_t(lang, "score_evolution"))
if st.button(_t(lang, "load_score_history")):
    try:
        with httpx.Client(timeout=60) as client:
            response = client.get(f"{api_base}/api/history/scores")
        if response.status_code == 200:
            st.session_state.history_scores = response.json().get("points", [])
        else:
            st.error(f"History error {response.status_code}")
    except httpx.HTTPError as exc:
        st.error(f"Failed to load history: {exc!s}")

history_points = st.session_state.history_scores
if history_points:
    chart_rows = [{"analysis_id": row["id"], "score": row["score"]} for row in history_points]
    chart_df = pd.DataFrame(chart_rows)
    st.line_chart(chart_df, x="analysis_id", y="score")
    st.caption(f"Total points: {len(history_points)}")

st.header(_t(lang, "resume_header"))
full_name = st.text_input(_t(lang, "full_name"))
headline = st.text_input(_t(lang, "headline"))
email = st.text_input(_t(lang, "email"))
location = st.text_input(_t(lang, "location"))

if st.button(_t(lang, "generate_pdf")):
    if not _has_valid_profile_input(linkedin_url, pdf_file, manual_text):
        st.warning(
            "Para gerar o currículo, informe um perfil: LinkedIn URL, PDF ou texto manual."
        )
        st.stop()
    form_data = {
        "linkedin_url": linkedin_url,
        "manual_text": manual_text,
        "job_description": job_description,
        "full_name": full_name,
        "headline": headline,
        "email": email,
        "location": location,
    }
    files = {}
    if pdf_file is not None:
        files["pdf_file"] = (pdf_file.name, pdf_file.getvalue(), "application/pdf")
    try:
        response, used_api = _post_with_local_fallback(
            api_base=api_base.rstrip("/"),
            endpoint="/api/resume",
            data=form_data,
            files=files,
        )
        if response.status_code != 200:
            if _show_invalid_input_hint(response, linkedin_url, manual_text, pdf_file):
                st.stop()
            st.error(f"Resume generation failed ({response.status_code}): {response.text}")
        else:
            if used_api != api_base.rstrip("/"):
                st.warning(_t(lang, "fallback_local", api=used_api))
            st.header(_t(lang, "download_pdf_header"))
            st.download_button(
                label=_t(lang, "download_pdf_button"),
                data=response.content,
                file_name="resume_ats.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
            st.success(_t(lang, "pdf_ready"))
    except httpx.HTTPError as exc:
        st.error(f"Could not generate resume: {exc!s}")
