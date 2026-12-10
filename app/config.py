import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    default_language: str = os.getenv("DEFAULT_LANGUAGE", "yo")
    target_sample_rate: int = int(os.getenv("TARGET_SAMPLE_RATE", "16000"))
    max_audio_seconds: float = float(os.getenv("MAX_AUDIO_SECONDS", "60"))
    enable_denoising: bool = os.getenv("ENABLE_DENOISING", "false").lower() == "true"
    ncair_api_base_url: str | None = os.getenv("NCAIR_API_BASE_URL")
    ncair_api_key: str | None = os.getenv("NCAIR_API_KEY")


settings = Settings()
SUPPORTED_LANGUAGES = {
    "yo": "Yoruba",
    "ha": "Hausa",
    "ig": "Igbo",
    "pcm": "Nigerian Pidgin",
    "en": "English",
}
