"""N-ATLaS Sovereign ASR client (speech-to-text).

Calls the same N-ATLaS service's OpenAI-Whisper-compatible endpoint
(/v1/audio/transcriptions). NCAIR ships a separate ASR model per language,
so the caller must say which language the audio is in.
"""
import requests

from assistant import config

# language code -> NCAIR ASR model id
ASR_MODELS = {
    "yoruba": "NCAIR1/Yoruba-ASR",
    "hausa": "NCAIR1/Hausa-ASR",
    "igbo": "NCAIR1/Igbo-ASR",
    "english": "NCAIR1/NigerianAccentedEnglish",
}


class AsrUnavailable(RuntimeError):
    """ASR is not configured, or the transcription call failed."""


def transcribe(audio_bytes: bytes, language: str, filename: str = "speech.wav") -> str:
    """Transcribe spoken audio in `language` to text. Returns the transcript."""
    if not config.NATLAS_BASE_URL:
        raise AsrUnavailable("NATLAS_BASE_URL is not set")
    if not audio_bytes:
        raise AsrUnavailable("no audio captured")
    lang = (language or "english").strip().lower()
    url = config.NATLAS_BASE_URL + "/audio/transcriptions"
    headers = {}
    if config.NATLAS_API_KEY:
        headers["Authorization"] = f"Bearer {config.NATLAS_API_KEY}"
    files = {"file": (filename, audio_bytes, "audio/wav")}
    data = {"language": lang, "model": ASR_MODELS.get(lang, ASR_MODELS["english"])}
    try:
        resp = requests.post(url, files=files, data=data, headers=headers,
                             timeout=config.REQUEST_TIMEOUT_S)
        resp.raise_for_status()
        payload = resp.json()
        # OpenAI-compatible shape is {"text": "..."}; fall back to a couple of variants
        return (payload.get("text") or payload.get("transcript") or "").strip()
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise AsrUnavailable(f"ASR request failed: {exc}") from exc


def transcribe_auto(audio_bytes: bytes, filename: str = "speech.wav"):
    """Auto-detect: transcribe with every language's ASR model, then return the
    strongest result as (transcript, language). 'Strongest' = the model whose output
    N-ATLaS confirms is in that model's own language (tie-break: longest transcript).
    Slower than a fixed language because each model runs in turn."""
    from assistant import translate

    best = None  # (matched: bool, length: int, text, lang)
    for lang in ASR_MODELS:
        try:
            text = transcribe(audio_bytes, lang, filename)
        except AsrUnavailable:
            continue
        if not text:
            continue
        matched = translate.detect_language(text) == lang
        candidate = (matched, len(text), text, lang)
        if best is None or candidate[:2] > best[:2]:
            best = candidate
    if best is None:
        raise AsrUnavailable("could not transcribe the audio in any supported language")
    return best[2], best[3]
