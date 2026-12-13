"""Text-to-speech client — MMS-TTS via /v1/audio/speech.

Calls the TTS endpoint (served by serve_all.py on the N-ATLaS port, or a separate
TTS_BASE_URL). Returns WAV audio bytes for the UI to play. Supports Hausa / Yoruba
/ Igbo / English (the language is passed through).
"""
import requests

from assistant import config


class TtsUnavailable(RuntimeError):
    """TTS is not configured, or the request failed."""


def synthesize(text: str, language: str = "english") -> bytes:
    """Turn `text` into spoken WAV audio. Returns the audio bytes."""
    base = config.TTS_BASE_URL or config.NATLAS_BASE_URL
    if not base:
        raise TtsUnavailable("no TTS endpoint configured")
    if not text or not text.strip():
        raise TtsUnavailable("empty text")
    url = base.rstrip("/") + "/audio/speech"
    headers = {"Content-Type": "application/json"}
    if config.NATLAS_API_KEY:
        headers["Authorization"] = f"Bearer {config.NATLAS_API_KEY}"
    try:
        resp = requests.post(url, json={"input": text, "language": language},
                             headers=headers, timeout=config.REQUEST_TIMEOUT_S)
    except requests.RequestException as exc:
        raise TtsUnavailable(f"TTS request failed: {exc}") from exc
    if resp.status_code >= 400:
        detail = f"HTTP {resp.status_code}"
        try:
            detail = resp.json().get("detail", detail)      # surface the server message (e.g. "not available for igbo")
        except ValueError:
            pass
        raise TtsUnavailable(detail)
    return resp.content
