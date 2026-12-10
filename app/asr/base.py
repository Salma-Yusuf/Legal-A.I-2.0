from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class ASRResult:
    text: str
    language: str
    model: str
    confidence: float | None = None
    latency_ms: int = 0
    warnings: list[str] | None = None

    def __post_init__(self):
        self.warnings = self.warnings or []


class ASRProvider(ABC):
    @abstractmethod
    def transcribe(self, audio_path: str, language: Optional[str] = None) -> ASRResult:
        """Return a normalized ASRResult for an audio file."""
