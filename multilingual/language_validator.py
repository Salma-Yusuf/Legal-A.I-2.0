
from huggingface_hub import hf_hub_download
import fasttext

# Supported languages and their GlotLID labels
LANGUAGE_CODES = {
    "english": "eng_Latn",
    "yoruba": "yor_Latn",
    "hausa": "hau_Latn",
    "igbo": "ibo_Latn"
}

CONFIDENCE_THRESHOLD = 0.65

# Load the language identification model once
def load_language_detector():
    model_path = hf_hub_download(
        repo_id="cis-lmu/glotlid",
        filename="model_v4_small.bin"
    )

    return fasttext.load_model(model_path)


language_detector = load_language_detector()


def validate_language(text, selected_language):

    if not text or not text.strip():
        return {
            "status": "empty",
            "message": "Please enter a question."
        }

    selected = selected_language.strip().lower()

    if selected not in LANGUAGE_CODES:
        return {
            "status": "invalid_selection",
            "message": "Please select a supported language."
        }

    # Very short text may be difficult to identify reliably.
    if len(text.strip().split()) < 3:
        return {
            "status": "uncertain",
            "message": (
                "Your question is too short to identify "
                "the language reliably. Please confirm "
                "your language selection."
            )
        }

    # Detect the language
    predictions, probabilities = language_detector.predict(
        text.replace("\n", " "),
        k=1
    )

    detected_code = predictions[0].replace("__label__", "")
    confidence = min(1.0, float(probabilities[0]))
    detected_language = None

    for language, code in LANGUAGE_CODES.items():
        if detected_code == code:
            detected_language = language
            break

    # Low confidence: ask the user to confirm
    if confidence < CONFIDENCE_THRESHOLD:
        return {
            "status": "uncertain",
            "selected_language": selected,
            "detected_language": detected_language,
            "confidence": confidence,
            "message": "We could not confidently identify your language. Please confirm your selection."
        }

    # Language is not among the four supported languages
    if detected_language is None:
        return {
            "status": "unsupported",
            "selected_language": selected,
            "detected_language": detected_code,
            "confidence": confidence,
            "message": "This input does not appear to be in one of our supported languages."
        }

    # Compare detected language with user selection
    if detected_language != selected:
        return {
            "status": "mismatch",
            "selected_language": selected,
            "detected_language": detected_language,
            "confidence": confidence,
            "message": (
                f"You selected {selected_language}, "
                f"but your question appears to be in "
                f"{detected_language}. Please correct "
                f"your selection."
            )
        }

    return {
        "status": "valid",
        "selected_language": selected,
        "detected_language": detected_language,
        "confidence": confidence,
        "message": "Language selection confirmed."
    }
