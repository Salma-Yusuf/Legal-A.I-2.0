import base64
from app.schemas import SynthesisResponse


class TTSProvider:
    """Pluggable TTS adapter. Replace synthesize() with a real provider integration."""

    def synthesize(self, text: str, language: str) -> SynthesisResponse:
        if not text.strip():
            raise ValueError("Text is empty")
        return SynthesisResponse(
            audio_format="wav",
            language=language,
            text=text,
            audio_base64=None,
            provider="not-configured",
            warnings=[
                "TTS provider not configured; integrate a Yoruba/Hausa/Igbo/Pidgin-capable service"
            ],
        )

    @staticmethod
    def encode_audio(audio_bytes: bytes) -> str:
        return base64.b64encode(audio_bytes).decode("ascii")
