from app.asr.base import ASRProvider, ASRResult
from app.asr.echo_provider import EchoASRProvider
from app.config import settings


class RoutingASRProvider(ASRProvider):
    """Sends Pidgin to the local model and all other languages to NCAIR."""

    def __init__(self):
        self._ncair = None
        self._pidgin = None
        self._echo = EchoASRProvider()

    def _get_ncair(self):
        if self._ncair is None:
            from app.asr.ncair_provider import NCAIRASRProvider

            self._ncair = NCAIRASRProvider()
        return self._ncair

    def _get_pidgin(self):
        if self._pidgin is None:
            from app.asr.pidgin_provider import PidginASRProvider

            self._pidgin = PidginASRProvider()
        return self._pidgin

    def transcribe(self, audio_path: str, language: str | None = None) -> ASRResult:
        language = language or settings.default_language
        if language == "pcm":
            return self._get_pidgin().transcribe(audio_path, language)
        if settings.ncair_api_base_url and settings.ncair_api_key:
            return self._get_ncair().transcribe(audio_path, language)
        return self._echo.transcribe(audio_path, language)


_provider = RoutingASRProvider()


def get_asr_provider() -> ASRProvider:
    return _provider
