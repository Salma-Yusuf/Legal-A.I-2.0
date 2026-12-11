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


def translate_to_english(text: str, source_language: str) -> str:
    """Translate a question from a Nigerian language into English for the RAG pipeline."""
    if source_language.strip().lower() == "english":
        return text
    prompt = (
        f"Translate the following {source_language} legal question accurately into "
        f"clear English. Output only the translation.\n\nText: {text}"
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
