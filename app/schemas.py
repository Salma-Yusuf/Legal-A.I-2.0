from pydantic import BaseModel, Field
from typing import Optional


class TranscriptionResponse(BaseModel):
    text: str
    language: str
    model: str
    confidence: float | None = None
    latency_ms: int
    warnings: list[str] = Field(default_factory=list)


class SynthesisRequest(BaseModel):
    text: str
    language: str


class SynthesisResponse(BaseModel):
    audio_format: str
    language: str
    text: str
    audio_base64: str | None = None
    provider: str
    warnings: list[str] = Field(default_factory=list)


class EvaluationRow(BaseModel):
    audio_path: str
    reference_text: str
    hypothesis_text: str
    language: str
    wer: float
    cer: float
    audio_condition: Optional[str] = None
    speaker_id: Optional[str] = None
