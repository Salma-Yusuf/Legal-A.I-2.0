import time
from app.asr.base import ASRProvider, ASRResult


class EchoASRProvider(ASRProvider):
    """Offline placeholder provider for local development and API testing."""

    def transcribe(self, audio_path: str, language: str | None = None) -> ASRResult:
        start = time.perf_counter()
        return ASRResult(
            text="",
            language=language or "yo",
            model="echo-placeholder",
            confidence=0.0,
            latency_ms=int((time.perf_counter() - start) * 1000),
            warnings=[
                "ASR provider not configured; configure NCAIR or another provider"
            ],
        )
