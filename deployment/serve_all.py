"""Combined launcher: N-ATLaS (chat + ASR) + Chatterbox Hausa TTS on ONE port.

Run in the Lightning Studio instead of the plain engine:
    uvicorn serve_all:app --host 0.0.0.0 --port 8000
Your existing cloudflared tunnel (port 8000) then serves everything:
    /v1/chat/completions     (N-ATLaS LLM / translation)
    /v1/audio/transcriptions (NCAIR Whisper ASR)
    /v1/audio/speech         (Chatterbox Hausa TTS)   <-- added here

The TTS model is loaded lazily on the first /v1/audio/speech call, so it adds
no GPU memory or startup time until you actually use it.

Needs (in the SAME env as the engine):  pip install chatterbox-tts soundfile librosa
Optional:  export TTS_REFERENCE_AUDIO=/path/to/reference.wav   (voice to clone)
"""
import io
import os

import librosa
import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
from fastapi import HTTPException
from fastapi.responses import Response
from huggingface_hub import hf_hub_download
from pydantic import BaseModel
from safetensors.torch import load_file

from natlas_engine_lightning import app   # reuse the N-ATLaS FastAPI app (chat + ASR)

TTS_REPO_ID = os.getenv("TTS_REPO_ID", "samuelolubukun/chatterbox-hausa-naijavoices")
TTS_LANG_ID = os.getenv("TTS_LANG_ID", "ha")
_TTS = {"model": None}


def _load_tts():
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS, SUPPORTED_LANGUAGES
    SUPPORTED_LANGUAGES.update({"ha": "ha"})
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxMultilingualTTS.from_pretrained(device)
    path = hf_hub_download(repo_id=TTS_REPO_ID, filename="model.safetensors")
    sd = load_file(path)
    old_emb, old_head = model.t3.text_emb, model.t3.text_head
    model.t3.text_emb = nn.Embedding(sd["text_emb.weight"].shape[0], old_emb.embedding_dim)
    model.t3.text_head = nn.Linear(old_head.in_features, sd["text_head.weight"].shape[0],
                                   bias=old_head.bias is not None)
    model.t3.load_state_dict(sd, strict=False)
    model.t3.to(device).eval()
    _TTS["model"] = model
    print(f"[TTS] loaded {TTS_REPO_ID} on {device}")


def _synthesize(text: str) -> bytes:
    if _TTS["model"] is None:
        _load_tts()                      # lazy: first call only
    model = _TTS["model"]
    text = text.strip()
    if not text.endswith((".", "!", "?")):
        text += "."
    kwargs = dict(language_id=TTS_LANG_ID, exaggeration=1.0, cfg_weight=1.0, temperature=0.6)
    ref = os.getenv("TTS_REFERENCE_AUDIO", "")
    if ref and os.path.exists(ref):
        kwargs["audio_prompt_path"] = ref
    with torch.inference_mode():
        wav = model.generate(text, **kwargs)
    audio = wav.squeeze().cpu().numpy().astype(np.float32)
    audio, _ = librosa.effects.trim(audio, top_db=45)
    buf = io.BytesIO()
    sf.write(buf, audio, model.sr, format="WAV")
    return buf.getvalue()


class SpeechReq(BaseModel):
    input: str
    language: str = "ha"


@app.post("/v1/audio/speech")
def speech(req: SpeechReq):
    if not req.input.strip():
        raise HTTPException(status_code=400, detail="empty input")
    try:
        return Response(content=_synthesize(req.input), media_type="audio/wav")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS failed: {exc}")
