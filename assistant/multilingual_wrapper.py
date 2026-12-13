"""Option A multilingual shell around the English pipeline.

For a non-English question:
    question --[N-ATLaS]--> English --> ask() (unchanged English RAG + guardrails
    + citations) --> English answer --[N-ATLaS]--> user's language.

Citations/excerpts stay in English (section numbers and statute names must not drift).
If N-ATLaS is disabled or unreachable, this degrades to the English pipeline plus a
notice, so the app never breaks when the service is down.
"""
from assistant import config
from assistant.pipeline import ask


def ask_in_language(question, language="english", history=None, filters=None):
    lang = (language or "english").strip().lower()

    if not config.MULTILINGUAL_ENABLED:
        return ask(question, history=history, filters=filters)

    from assistant import translate

    # Auto-detect (typed text only): local GlotLID detector first — instant and
    # works offline — falling back to N-ATLaS, then English, if it can't tell.
    if lang == "auto":
        from assistant import language_detect
        lang = language_detect.detect(question) or translate.detect_language(question)

    # English -> the normal pipeline, unchanged (no translation round-trips).
    if lang == "english":
        return ask(question, history=history, filters=filters)

    # 1. user's language -> English
    try:
        english_q = translate.translate_to_english(question, lang)
    except translate.NatlasUnavailable as exc:
        result = ask(question, history=history, filters=filters)  # answer the raw text in English
        result.setdefault("warnings", []).append(
            f"Multilingual translation is unavailable ({exc}); answering in English.")
        return result

    # 2. the existing English RAG pipeline, untouched
    result = ask(english_q, history=history, filters=filters)

    # 3. answer -> user's language (citations remain English)
    if result.get("answer"):
        try:
            translated = translate.translate_from_english(result["answer"], lang)
            result["answer"] = f"{translated}\n\n_{config.NATLAS_ATTRIBUTION}_"
        except translate.NatlasUnavailable as exc:
            result.setdefault("warnings", []).append(
                f"Could not translate the answer ({exc}); showing English.")
    result["language"] = lang
    return result
