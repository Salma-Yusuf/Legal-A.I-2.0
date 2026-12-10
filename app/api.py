import os
import tempfile
import uuid
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from app.audio import AudioPreprocessor
from app.asr.router import get_asr_provider
from app.config import SUPPORTED_LANGUAGES, settings
from app.schemas import TranscriptionResponse, SynthesisRequest, SynthesisResponse
from app.text_processing import normalize_text
from app.tts import TTSProvider

app = FastAPI(title="Nigerian Multilingual Speech Pipeline", version="0.1.0")
preprocessor = AudioPreprocessor()
tts = TTSProvider()


@app.get("/health")
def health():
    return {"status": "ok", "supported_languages": SUPPORTED_LANGUAGES}


@app.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe(
    audio: UploadFile = File(...),
    language: str = Form(default=settings.default_language),
):
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {language}")

    suffix = os.path.splitext(audio.filename or "audio.wav")[1] or ".wav"
    with tempfile.TemporaryDirectory() as tmp:
        raw_path = os.path.join(tmp, f"{uuid.uuid4()}{suffix}")
        processed_path = os.path.join(tmp, f"{uuid.uuid4()}_processed.wav")
        with open(raw_path, "wb") as f:
            f.write(await audio.read())

        try:
            audio_info = preprocessor.process(raw_path, processed_path)
            result = get_asr_provider().transcribe(processed_path, language)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except FileNotFoundError:
            raise HTTPException(status_code=400, detail="Audio file could not be read")

    return TranscriptionResponse(
        text=normalize_text(result.text, language),
        language=result.language,
        model=result.model,
        confidence=result.confidence,
        latency_ms=result.latency_ms,
        warnings=result.warnings + audio_info["warnings"],
    )


@app.post("/synthesize", response_model=SynthesisResponse)
def synthesize(request: SynthesisRequest):
    if request.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400, detail=f"Unsupported language: {request.language}"
        )
    return tts.synthesize(request.text, request.language)
