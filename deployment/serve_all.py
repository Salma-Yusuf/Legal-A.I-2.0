"""Combined launcher: N-ATLaS (chat + ASR) + Meta MMS-TTS on ONE port.

MMS-TTS is transformers-native (VITS), so it shares the engine's transformers
(no version conflict like Chatterbox) and is small enough to run alongside N-ATLaS
on the T4. Lazy-loads one small model per language on first use.

Run in the Lightning Studio instead of the plain engine:
    uvicorn serve_all:app --host 0.0.0.0 --port 8000
Your existing cloudflared tunnel (port 8000) then serves everything:
    /v1/chat/completions      (N-ATLaS LLM / translation)
    /v1/audio/transcriptions  (NCAIR Whisper ASR)
    /v1/audio/speech          (MMS-TTS: Hausa / Yoruba / Igbo / English)
"""
import io
import os

import numpy as np
import soundfile as sf
import torch
from fastapi import HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from natlas_engine_lightning import app   # reuse the N-ATLaS FastAPI app (chat + ASR)

# language name/code -> Meta MMS-TTS model id (Igbo intentionally omitted: no reliable model)
MMS_MODELS = {
    "hausa": "facebook/mms-tts-hau", "ha": "facebook/mms-tts-hau",
    "yoruba": "facebook/mms-tts-yor", "yo": "facebook/mms-tts-yor",
    "english": "facebook/mms-tts-eng", "en": "facebook/mms-tts-eng",
}
_CACHE = {}   # model_id -> (model, tokenizer, device)


def _get(model_id: str):
    if model_id not in _CACHE:
        from transformers import AutoTokenizer, VitsModel
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = VitsModel.from_pretrained(model_id).to(device).eval()
        tok = AutoTokenizer.from_pretrained(model_id)
        _CACHE[model_id] = (model, tok, device)
        print(f"[TTS] loaded {model_id} on {device}")
    return _CACHE[model_id]


def _synthesize(text: str, language: str) -> bytes:
    lang = (language or "english").strip().lower()
    model_id = MMS_MODELS.get(lang)
    if model_id is None:
        raise ValueError(f"Text-to-speech is not available for {lang}.")
    model, tok, device = _get(model_id)
    inputs = tok(text, return_tensors="pt").to(device)
    with torch.no_grad():
        wav = model(**inputs).waveform
    audio = wav.squeeze().cpu().numpy().astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, audio, model.config.sampling_rate, format="WAV")
    return buf.getvalue()


class SpeechReq(BaseModel):
    input: str
    language: str = "hausa"


@app.post("/v1/audio/speech")
def speech(req: SpeechReq):
    if not req.input.strip():
        raise HTTPException(status_code=400, detail="empty input")
    try:
        return Response(content=_synthesize(req.input, req.language), media_type="audio/wav")
    except ValueError as ve:                       # unsupported language (e.g. Igbo)
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS failed: {exc}")
