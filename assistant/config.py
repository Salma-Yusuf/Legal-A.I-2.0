"""Central configuration. The English core runs locally; the optional multilingual
layer (N-ATLaS) reads its service URL/key from the environment or a gitignored .env."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal KEY=VALUE .env reader so secrets stay out of code and out of git.
    Does not override variables already set in the real environment."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")

# --- Data paths ---
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
CHUNKS_FILE = ROOT / "data" / "chunks.jsonl"
INDEX_DIR = ROOT / "data" / "index"
SOURCE_REGISTER = ROOT / "data" / "source_register.csv"

# --- Retrieval (P6) ---
EMBEDDING_MODEL = "nomic-embed-text"  # served by Ollama
TOP_K = 4                    # keep small so the prompt fits a local model's context
MIN_SIMILARITY = 0.62        # below this, answer "not covered by the sources"

# --- Local LLM (P7/P8) ---
LLM_BACKEND = "ollama"    # "llama_cpp" (in-process) or "ollama" (local server)
LLM_MODEL_PATH = ROOT / "models" / "model.gguf"   # used by llama_cpp
OLLAMA_MODEL = "llama3.2:3b"                      # used by ollama
LLM_CONTEXT_TOKENS = 4096
LLM_MAX_NEW_TOKENS = 350
LLM_TEMPERATURE = 0.0        # low = more faithful to the sources


DISCLAIMER = "This is general legal information, not legal advice."
 
SHOW_UNVERIFIED_ANSWERS = False
LOG_PATH = ROOT / "data" / "query_log.jsonl"

# Sidebar topic picker in the UI: label shown -> problem_area value in the register
TOPICS = {
    "All topics": None,
    "Arrest & police": "arrest",
    "Tenant rights": "tenant",
    "Land": "land",
    "Consumer & lending": "consumer",
    "Legal aid": "legal_assistance",
    "Marriage & family": "marriage",
    "Employment": "employment",
    "Data protection & privacy": "data_protection",
    "Insurance": "insurance",
}
# Example questions shown as buttons on the start screen
SAMPLE_QUESTIONS = [
    "What must police tell me when they arrest me?",                 # English (verified)
    "Menene dalilan kashe aure a Najeriya?",                        # Hausa: grounds for divorce (verified)
    "What are the grounds for divorce in Nigeria?",                 # English (verified)
    "Me ya kamata 'yan sanda su gaya min lokacin da aka kama ni?",  # Hausa: police on arrest (verified)
]
USE_MOCK = False

OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = OLLAMA_MODEL
REQUEST_TIMEOUT_S = 120

# --- Multilingual layer (N-ATLaS, Option A: translate question in / answer out) ---
# OFF by default: the app runs English-only until a N-ATLaS service URL is provided.
# N-ATLaS is an 8B model that needs a GPU, so it runs as a remote service (e.g. Lightning AI);
# the app only calls it over an OpenAI-compatible HTTP endpoint.
MULTILINGUAL_ENABLED = os.getenv("MULTILINGUAL_ENABLED", "false").strip().lower() in ("1", "true", "yes")
# Voice input (speech-to-text via NCAIR Sovereign ASR, same N-ATLaS service /v1/audio/transcriptions).
# Separate flag so the mic only shows once the ASR endpoint is confirmed working.
ASR_ENABLED = os.getenv("ASR_ENABLED", "false").strip().lower() in ("1", "true", "yes")
NATLAS_BASE_URL = os.getenv("NATLAS_BASE_URL", "").rstrip("/")   # e.g. https://<id>.cloudspaces.litng.ai/v1
NATLAS_API_KEY = os.getenv("NATLAS_API_KEY", "")
NATLAS_MODEL = os.getenv("NATLAS_MODEL", "NCAIR1/N-ATLaS")
NATLAS_ATTRIBUTION = "Powered by Awarri"   # required by the N-ATLaS terms wherever its output shows
# Text-to-speech (Chatterbox Hausa via /v1/audio/speech). Defaults to the same N-ATLaS URL
# (serve_all.py exposes TTS on the same port), or set TTS_BASE_URL for a separate service.
TTS_ENABLED = os.getenv("TTS_ENABLED", "false").strip().lower() in ("1", "true", "yes")
TTS_BASE_URL = os.getenv("TTS_BASE_URL", "").rstrip("/")
# UI label -> language code sent to N-ATLaS ("auto" = detect from the question)
LANGUAGES = {
    "Auto-detect": "auto",
    "English": "english",
    "Yorùbá": "yoruba",
    "Hausa": "hausa",
    "Igbo": "igbo",
}