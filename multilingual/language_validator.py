
from functools import lru_cache

from huggingface_hub import hf_hub_download
import fasttext


LANGUAGE_CODES = {
    "english": "eng_Latn",
    "yoruba": "yor_Latn",
    "hausa": "hau_Latn",
    "igbo": "ibo_Latn"
}

CONFIDENCE_THRESHOLD = 0.65


@lru_cache(maxsize=1)
def load_language_detector():
    model_path = hf_hub_download(
        repo_id="cis-lmu/glotlid",
        filename="model_v4_small.bin"
    )

    return fasttext.load_model(model_path)


def validate_language(text, selected_language):

    if not isinstance(text, str) or not text.strip():
        return {
            "status": "empty",
            "message": "Please enter a question."
        }

    if not isinstance(selected_language, str):
        return {
            "status": "invalid_selection",
            "message": "Please select a supported language."
        }

    selected = selected_language.strip().lower()

    if selected not in LANGUAGE_CODES:
        return {
            "status": "invalid_selection",
            "message": "Please select a supported language."
        }

    if len(text.strip().split()) < 3:
        return {
            "status": "uncertain",
            "message": (
                "Your question is too short to identify "
                "the language reliably. Please confirm "
                "your language selection."
            )
        }

    try:
        detector = load_language_detector()

        predictions, probabilities = detector.predict(
            " ".join(text.split()),
            k=1
        )

    except Exception as error:
        return {
            "status": "detector_unavailable",
            "message": (
                "Language detection is currently unavailable. "
                "Please try again."
            ),
            "error": str(error)
        }

    if len(predictions) == 0 or len(probabilities) == 0:
        return {
            "status": "uncertain",
            "message": "Unable to identify the language. Please confirm your selection."
        }

    detected_code = predictions[0].replace("__label__", "")
    confidence = max(0.0, min(1.0, float(probabilities[0])))

    detected_language = next(
        (
            language
            for language, code in LANGUAGE_CODES.items()
            if code == detected_code
        ),
        None
    )

    if confidence < CONFIDENCE_THRESHOLD:
        return {
            "status": "uncertain",
            "selected_language": selected,
            "detected_language": detected_language,
            "confidence": confidence,
            "message": "We could not confidently identify your language. Please confirm your selection."
        }

    if detected_language is None:
        return {
            "status": "unsupported",
            "selected_language": selected,
            "detected_language": detected_code,
            "confidence": confidence,
            "message": "This input does not appear to be in one of our supported languages."
        }

    if detected_language != selected:
        return {
            "status": "mismatch",
            "selected_language": selected,
            "detected_language": detected_language,
            "confidence": confidence,
            "message": (
                f"You selected {selected}, but your question "
                f"appears to be in {detected_language}. "
                "Please correct your selection."
            )
        }

    return {
        "status": "valid",
        "selected_language": selected,
        "detected_language": detected_language,
        "confidence": confidence,
        "message": "Language selection confirmed."
    }
