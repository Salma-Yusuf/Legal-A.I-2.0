"""Option A multilingual shell around the English pipeline.

The English RAG is ALWAYS run on English. Two languages are involved:

  * input language  — detected from the question itself (GlotLID). The question is
    translated to English from whatever language it is actually in (or passed through
    unchanged when it is already English), so the RAG never searches non-English text.
  * output language — the user's selected pill. The English answer is translated into
    this language before it is shown.

    question --[detect lang]--> --[N-ATLaS: that lang -> English]--> ask() (unchanged
    English RAG + guardrails + citations) --> English answer --[N-ATLaS -> output lang]

Citations/excerpts stay in English (section numbers and statute names must not drift).
If N-ATLaS is disabled or unreachable, this degrades to the English pipeline plus a
notice, so the app never breaks when the service is down.
"""
from assistant import config
from assistant.pipeline import ask


def ask_in_language(question, language="english", history=None, filters=None):
    out_lang = (language or "english").strip().lower()       # answer language (from the UI pill)

    if not config.MULTILINGUAL_ENABLED:
        return ask(question, history=history, filters=filters)

    from assistant import translate, language_detect

    if out_lang == "auto":                                   # legacy path; the UI no longer offers it
        out_lang = language_detect.detect(question) or translate.detect_language(question) or "english"

    # 1. Normalise the question to English via N-ATLaS so the RAG is ALWAYS searched on
    #    English — this also absorbs code-switching (mixed-language questions). It is
    #    source-agnostic, so "typed English + Yoruba selected" can't be mis-translated.
    #    If N-ATLaS is unreachable, fall back to the raw text so English keeps working offline.
    try:
        english_q = translate.normalize_to_english(question)
        norm_failed = False
    except translate.NatlasUnavailable:
        english_q, norm_failed = question, True

    # 2. the existing English RAG pipeline, untouched — always on English
    result = ask(english_q, history=history, filters=filters)
    result["english_question"] = english_q
    if norm_failed and language_detect.detect(question) != "english":
        result.setdefault("warnings", []).append(
            "The translation service is unavailable, so your question was used as typed.")                   # the UI shows what the RAG searched on

    # 3. answer -> the selected output language (citations remain English)
    if out_lang != "english" and result.get("answer"):
        english_answer = result["answer"]                    # keep the English source for verification
        try:
            translated = translate.translate_from_english(result["answer"], out_lang)
            result["answer"] = f"{translated}\n\n_{config.NATLAS_ATTRIBUTION}_"
            result["english_answer"] = english_answer         # the UI "Show English" button reveals this
        except translate.NatlasUnavailable as exc:
            result.setdefault("warnings", []).append(
                f"Could not translate the answer ({exc}); showing English.")
    result["language"] = out_lang
    return result
