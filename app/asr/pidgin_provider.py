import os
import time
import numpy as np
import soundfile as sf
from app.asr.base import ASRProvider, ASRResult

DEFAULT_MODEL_ID = "Africanvoice/african_voices_naija"


class PidginASRProvider(ASRProvider):
    """Local Whisper-based Nigerian Pidgin ASR loaded from Hugging Face."""

    def __init__(self, model_id: str | None = None):
        self.model_id = model_id or os.getenv("PIDGIN_MODEL_ID", DEFAULT_MODEL_ID)
        self._pipe = None

    def _load(self):
        if self._pipe is None:
            import torch
            from transformers import pipeline

            device = 0 if torch.cuda.is_available() else -1
            self._pipe = pipeline(
                "automatic-speech-recognition",
                model=self.model_id,
                device=device,
                chunk_length_s=30,
            )
        return self._pipe

    def transcribe(self, audio_path: str, language: str | None = None) -> ASRResult:
        start = time.perf_counter()
        audio, sr = sf.read(audio_path, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sr != 16000:
            import librosa

            audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)
            sr = 16000
        output = self._load()({"raw": np.asarray(audio), "sampling_rate": sr})
        return ASRResult(
            text=(output.get("text") or "").strip(),
            language="pcm",
            model=self.model_id,
            confidence=None,
            latency_ms=int((time.perf_counter() - start) * 1000),
        )
