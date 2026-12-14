"""N-ATLaS translation client (OpenAI-compatible /v1/chat/completions).

N-ATLaS is an 8B model that needs a GPU, so it runs as a remote service
(e.g. a Lightning AI deployment). This module only calls it over HTTP; it is
used solely for translation — the English RAG pipeline is untouched.

Active only when config.MULTILINGUAL_ENABLED and config.NATLAS_BASE_URL are set.
Prompt templates mirror deployment/integration_optimization_deployment.py.
"""
import requests

from assistant import config


class NatlasUnavailable(RuntimeError):
    """N-ATLaS is not configured, or the service call failed."""


def _chat(prompt: str, temperature: float = 0.2) -> str:
    if not config.NATLAS_BASE_URL:
        raise NatlasUnavailable("NATLAS_BASE_URL is not set")
    url = config.NATLAS_BASE_URL + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if config.NATLAS_API_KEY:
        headers["Authorization"] = f"Bearer {config.NATLAS_API_KEY}"
    payload = {
        "model": config.NATLAS_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=config.REQUEST_TIMEOUT_S)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
        raise NatlasUnavailable(f"N-ATLaS request failed: {exc}") from exc


SUPPORTED_LANGUAGES = ("english", "hausa", "yoruba", "igbo")


def detect_language(text: str) -> str:
    """Identify the language of `text`. Returns one of SUPPORTED_LANGUAGES
    (falls back to 'english' if N-ATLaS is unreachable or unsure)."""
    if not text or not text.strip():
        return "english"
    prompt = (
        "Identify the language of the text below. Reply with exactly one word — one of: "
        "english, hausa, yoruba, igbo.\n\nText: " + text.strip()
    )
    try:
        out = _chat(prompt, temperature=0.0).strip().lower()
    except NatlasUnavailable:
        return "english"
    for lang in SUPPORTED_LANGUAGES:
        if lang in out:
            return lang
    return "english"


def translate_to_english(text: str, source_language: str) -> str:
    """Translate a question from a Nigerian language into English for the RAG pipeline."""
    if source_language.strip().lower() == "english":
        return text
    prompt = (
        f"Translate the following {source_language} legal question accurately into "
        f"clear English. Output only the translation.\n\nText: {text}"
    )
    return _chat(prompt)


def normalize_to_english(text: str) -> str:
    """Return the question in clear English, whatever language(s) it is in.

    Source-language-agnostic: non-English (or mixed / code-switched) text is translated,
    and text already in English comes back essentially unchanged. Because we don't assert
    a source language, N-ATLaS can't mis-translate English as another language (the bug we
    hit when the selected pill didn't match the typed language)."""
    prompt = (
        "Rewrite the following legal question in clear English. If it contains any "
        "non-English words, translate them. If it is already entirely in English, return "
        "it unchanged. Output only the English question, nothing else.\n\n"
        "Question: " + (text or "").strip()
    )
    return _chat(prompt)


def translate_from_english(text: str, target_language: str) -> str:
    """Translate the English answer back, keeping legal references intact."""
    if target_language.strip().lower() == "english":
        return text
    prompt = (
        f"Translate the following English legal information response into clear, natural "
        f"{target_language}. Preserve all statutory names, section numbers, and warnings "
        f"accurately. Output only the translation.\n\nText: {text}"
    )
    return _chat(prompt)
