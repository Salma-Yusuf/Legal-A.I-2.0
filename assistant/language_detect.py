"""Local written-language detection for auto-detect (typed text only).

Uses fasttext + GlotLID, so detecting the language of a typed question is instant
and works offline — no N-ATLaS round-trip, even when the GPU service is down.

detect() returns one of english / hausa / yoruba / igbo, or None when it can't tell
(text too short, low confidence, language outside our four, or the model is
unavailable). Callers should fall back on None — e.g. to N-ATLaS, then English.

Voice input does not use this: for speech the user picks the language (a different
ASR model is loaded per language).
"""
from functools import lru_cache

# GlotLID label -> the names the rest of the app uses
_CODES = {"eng_Latn": "english", "yor_Latn": "yoruba", "hau_Latn": "hausa", "ibo_Latn": "igbo"}
_THRESHOLD = 0.65          # below this, treat as "not sure" and return None
_MIN_WORDS = 3             # one or two words aren't enough to identify reliably


def _patch_numpy2():
    """fasttext 0.9.2's predict() calls np.array(..., copy=False), which NumPy 2
    rejects. Swap the module's `np` for a copy-tolerant shim so we don't depend on
    an edited site-packages file (works after a fresh `pip install fasttext-wheel`)."""
    import numpy as np
    import fasttext.FastText as ft

    class _Np:
        def __getattr__(self, name):
            return getattr(np, name)

        @staticmethod
        def array(obj, dtype=None, copy=True, **kw):
            if copy is False:
                return np.asarray(obj, dtype=dtype)
            return np.array(obj, dtype=dtype, copy=copy, **kw)

    ft.np = _Np()


@lru_cache(maxsize=1)
def _model():
    import fasttext
    from huggingface_hub import hf_hub_download
    _patch_numpy2()
    path = hf_hub_download(repo_id="cis-lmu/glotlid", filename="model_v4_small.bin")
    return fasttext.load_model(path)


def available():
    """True if the detector can load (deps installed and model fetchable)."""
    try:
        _model()
        return True
    except Exception:
        return False


def detect(text):
    """Best-effort language of a typed question. Returns one of
    english/hausa/yoruba/igbo, or None when it can't say confidently."""
    if not isinstance(text, str) or len(text.split()) < _MIN_WORDS:
        return None
    try:
        labels, probs = _model().predict(" ".join(text.split()), k=1)
    except Exception:
        return None
    if not len(labels):
        return None
    code = labels[0].replace("__label__", "")
    confidence = float(probs[0]) if len(probs) else 0.0
    if confidence < _THRESHOLD:
        return None
    return _CODES.get(code)        # None if the detected language is outside our four
