"""Naija TTS service — Chatterbox Hausa (samuelolubukun/chatterbox-hausa-naijavoices).

Run in the Lightning Studio on a GPU machine:
    uvicorn tts_service:app --host 0.0.0.0 --port 8010
Then expose port 8010 with cloudflared. Exposes an OpenAI-style endpoint:
    POST /v1/audio/speech   { "input": "<hausa text>" }  ->  WAV audio bytes

Env vars:
    TTS_REPO_ID         default samuelolubukun/chatterbox-hausa-naijavoices
    TTS_LANG_ID         default "ha"
    TTS_REFERENCE_AUDIO path to a few-seconds clean reference .wav (voice to clone).
                        Chatterbox clones the reference speaker; set this for good output.
    HF_TOKEN            only if the repo is gated (this one is public)
"""
import io
import os

import librosa
import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from huggingface_hub import hf_hub_download
from pydantic import BaseModel
from safetensors.torch import load_file

REPO_ID = os.getenv("TTS_REPO_ID", "samuelolubukun/chatterbox-hausa-naijavoices")
LANG_ID = os.getenv("TTS_LANG_ID", "ha")
REFERENCE_AUDIO = os.getenv("TTS_REFERENCE_AUDIO", "")

app = FastAPI(title="Naija TTS (Chatterbox Hausa)")
STATE = {"model": None}


def load_model():
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS, SUPPORTED_LANGUAGES
    SUPPORTED_LANGUAGES.update({"ha": "ha"})
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxMultilingualTTS.from_pretrained(device)

    # load the fine-tuned weights, resizing the text embedding + head to its vocab
    path = hf_hub_download(repo_id=REPO_ID, filename="model.safetensors")
    sd = load_file(path)
    old_emb, old_head = model.t3.text_emb, model.t3.text_head
    model.t3.text_emb = nn.Embedding(sd["text_emb.weight"].shape[0], old_emb.embedding_dim)
    model.t3.text_head = nn.Linear(old_head.in_features, sd["text_head.weight"].shape[0],
                                   bias=old_head.bias is not None)
    model.t3.load_state_dict(sd, strict=False)
    model.t3.to(device).eval()
    STATE["model"] = model
    print(f"[TTS] loaded {REPO_ID} on {device}")


def synthesize(text: str) -> bytes:
    model = STATE["model"]
    text = text.strip()
    if not text.endswith((".", "!", "?")):
        text += "."
    kwargs = dict(language_id=LANG_ID, exaggeration=1.0, cfg_weight=1.0, temperature=0.6)
    if REFERENCE_AUDIO and os.path.exists(REFERENCE_AUDIO):
        kwargs["audio_prompt_path"] = REFERENCE_AUDIO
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


@app.on_event("startup")
def _startup():
    load_model()


@app.get("/healthz")
def health():
    return {"ok": STATE["model"] is not None}


@app.post("/v1/audio/speech")
def speech(req: SpeechReq):
    if not req.input.strip():
        raise HTTPException(status_code=400, detail="empty input")
    try:
        return Response(content=synthesize(req.input), media_type="audio/wav")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS failed: {exc}")
