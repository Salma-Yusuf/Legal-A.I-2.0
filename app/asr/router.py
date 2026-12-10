from app.asr.base import ASRProvider
from app.asr.echo_provider import EchoASRProvider
from app.config import settings

def get_asr_provider() -> ASRProvider:
    if settings.ncair_api_base_url and settings.ncair_api_key:
        from app.asr.ncair_provider import NCAIRASRProvider
        return NCAIRASRProvider()
    return EchoASRProvider()
