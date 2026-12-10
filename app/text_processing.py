import re
import unicodedata

CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
MULTISPACE = re.compile(r"\s+")
PIDGIN_NORMALIZATION = {
    "wetin": "wetin",
    "abi": "abi",
    "una": "una",
    "naija": "Naija",
}


def normalize_text(text: str, language: str) -> str:
    """Clean ASR output while preserving language-specific diacritics and tone marks."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    text = CONTROL_CHARS.sub(" ", text)
    text = MULTISPACE.sub(" ", text).strip()
    if language == "pcm":
        for source, target in PIDGIN_NORMALIZATION.items():
            text = re.sub(
                rf"\b{re.escape(source)}\b", target, text, flags=re.IGNORECASE
            )
    return text


def normalize_for_comparison(text: str) -> str:
    """Lowercase, strip punctuation, and collapse whitespace for WER calculation."""
    text = unicodedata.normalize("NFC", text or "")
    text = text.lower()
    text = re.sub(r"[^\w\s'’-]", " ", text, flags=re.UNICODE)
    return MULTISPACE.sub(" ", text).strip()
