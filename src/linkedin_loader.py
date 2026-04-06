"""
LinkedIn loader.
Fetches public profile pages and extracts visible text content.
"""

from __future__ import annotations

import re
from typing import Optional
from urllib.parse import urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def _normalize_whitespace(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _sanitize_linkedin_url(linkedin_url: str) -> str:
    """
    Tolerate pasted URLs with wrappers/spaces, e.g.:
    "(https://www.linkedin.com/in/foo/ )"
    """
    raw = (linkedin_url or "").strip()
    raw = raw.strip("\"'()[]{}<>")
    raw = re.sub(r"\s+", "", raw)
    if not raw.lower().startswith(("http://", "https://")):
        raw = "https://" + raw

    parsed = urlparse(raw)
    if not parsed.netloc:
        return ""
    # Drop query/fragment to improve cacheability and avoid tracker noise.
    clean = parsed._replace(query="", fragment="")
    return urlunparse(clean)


def _looks_like_block_page(text: str) -> bool:
    lowered = text.lower()
    block_markers = (
        "authwall",
        "sign in",
        "join linkedin",
        "captcha",
        "security verification",
        "challenge",
        "login",
    )
    return any(marker in lowered for marker in block_markers)


def _extract_visible_text_from_html(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.extract()
    return _normalize_whitespace(soup.get_text(separator=" ", strip=True))


def _load_via_jina_reader(clean_url: str, timeout_seconds: int) -> Optional[str]:
    """
    Fallback reader that often works when LinkedIn serves authwall HTML.
    """
    reader_url = f"https://r.jina.ai/http://{clean_url.replace('https://', '').replace('http://', '')}"
    try:
        response = requests.get(
            reader_url,
            headers={"User-Agent": DEFAULT_HEADERS["User-Agent"]},
            timeout=timeout_seconds,
        )
    except requests.RequestException:
        return None
    if response.status_code >= 400:
        return None
    text = _normalize_whitespace(response.text or "")
    if not text or _looks_like_block_page(text):
        return None
    # Heuristic floor to avoid returning tiny boilerplate fragments.
    return text if len(text) >= 300 else None


def load_linkedin_text(
    linkedin_url: str,
    timeout_seconds: int = 15,
) -> Optional[str]:
    """
    Try loading visible text from a LinkedIn profile URL.

    Returns:
    - Clean text when successful.
    - None when blocked, invalid, request fails, or content is empty.
    """
    clean_url = _sanitize_linkedin_url(linkedin_url)
    if not clean_url or "linkedin.com" not in clean_url.lower():
        return None

    try:
        response = requests.get(
            clean_url,
            headers=DEFAULT_HEADERS,
            timeout=timeout_seconds,
        )
    except requests.RequestException:
        return None

    if response.status_code >= 400:
        return None

    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" not in content_type and "<html" not in response.text.lower():
        return None

    clean_text = _extract_visible_text_from_html(response.text)
    if clean_text and not _looks_like_block_page(clean_text) and len(clean_text) >= 300:
        return clean_text

    # Fallback strategy for pages blocked by anti-bot/authwall.
    return _load_via_jina_reader(clean_url, timeout_seconds)
