import os
import time
import httpx
from app.asr.base import ASRProvider, ASRResult
from app.config import settings

MODEL_IDS = {
    "yo": "ncair-asr-yoruba",
    "ha": "ncair-asr-hausa",
    "ig": "ncair-asr-igbo",
    "en": "ncair-asr-english",
}


class NCAIRASRProvider(ASRProvider):
    """HTTP adapter for an NCAIR-compatible speech-to-text endpoint.

    Adjust the request/response mapping after confirming the exact API contract
    and authentication scheme provided by NCAIR/Awarri.
    """

    def transcribe(self, audio_path: str, language: str | None = None) -> ASRResult:
        if not settings.ncair_api_base_url or not settings.ncair_api_key:
            raise RuntimeError("NCAIR_API_BASE_URL and NCAIR_API_KEY are required")
        language = language or settings.default_language
        model = MODEL_IDS.get(language)
        if not model:
            raise ValueError(f"NCAIR model not configured for language: {language}")

        start = time.perf_counter()
        with open(audio_path, "rb") as f:
            response = httpx.post(
                f"{settings.ncair_api_base_url.rstrip('/')}/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.ncair_api_key}"},
                files={"file": (os.path.basename(audio_path), f, "audio/wav")},
                data={"model": "ncair-asr", "language": language},
                timeout=60,
            )
        response.raise_for_status()
        payload = response.json()
        return ASRResult(
            text=payload.get("text", ""),
            language=language,
            model=model,
            confidence=payload.get("confidence"),
            latency_ms=int((time.perf_counter() - start) * 1000),
        )
