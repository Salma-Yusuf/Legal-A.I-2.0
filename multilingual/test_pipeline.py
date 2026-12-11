import sys
import types
import pytest

# Mock the model module to avoid loading PyTorch and N-ATLaS
fake_model_module = types.ModuleType("multilingual.model")
fake_model_module.load_natlas_model = lambda: (
    "fake-tokenizer",
    "fake-model"
)

sys.modules["multilingual.model"] = fake_model_module

from multilingual import pipeline

@pytest.fixture
def setup_pipeline(monkeypatch):

    fake_glossary_matches = [
        {
            "term": "personal liberty",
            "meaning": "Freedom from unlawful detention.",
            "document": "Constitution",
            "match_type": "exact"
        }
    ]

    # Mock model loading
    monkeypatch.setattr(
        pipeline,
        "load_natlas_model",
        lambda: ("fake-tokenizer", "fake-model")
    )

    # Mock glossary loading
    monkeypatch.setattr(
        pipeline,
        "load_glossary",
        lambda path: []
    )

    monkeypatch.setattr(
        pipeline,
        "build_glossary_search",
        lambda entries: lambda question, max_results=8: []
    )

    instance = pipeline.MultilingualLegalPipeline()

    return instance, fake_glossary_matches


def test_invalid_language(setup_pipeline, monkeypatch):

    instance, _ = setup_pipeline

    monkeypatch.setattr(
        pipeline,
        "validate_language",
        lambda question, language: {
            "status": "invalid",
            "message": "Unsupported language."
        }
    )

    result = instance.process_question(
        question="Some question",
        language="unsupported"
    )

    assert result["status"] == "validation_failed"
    assert result["message"] == "Unsupported language."


def test_english_question_skips_translation(
    setup_pipeline,
    monkeypatch
):

    instance, _ = setup_pipeline

    monkeypatch.setattr(
        pipeline,
        "validate_language",
        lambda question, language: {
            "status": "valid",
            "message": "Valid question."
        }
    )

    def unexpected_translation(*args, **kwargs):
        raise AssertionError("English questions should not be translated.")

    monkeypatch.setattr(
        pipeline,
        "translate_to_english",
        unexpected_translation
    )

    monkeypatch.setattr(
        pipeline,
        "translate_from_english",
        unexpected_translation
    )

    monkeypatch.setattr(
        pipeline,
        "generate_legal_answer",
        lambda **kwargs: {
            "answer": "Everyone has the right to personal liberty.",
            "question_type": "legal_question",
            "glossary_definitions": [],
            "legal_passages": []
        }
    )

    result = instance.process_question(
        question="What is personal liberty?",
        language="english"
    )

    assert result["status"] == "success"
    assert result["english_question"] == "What is personal liberty?"
    assert result["final_answer"] == result["english_answer"]


def test_non_english_question_translation(
    setup_pipeline,
    monkeypatch
):

    instance, _ = setup_pipeline

    monkeypatch.setattr(
        pipeline,
        "validate_language",
        lambda question, language: {
            "status": "valid",
            "message": "Valid question."
        }
    )

    monkeypatch.setattr(
        pipeline,
        "translate_to_english",
        lambda **kwargs: (
            "What is personal liberty?",
            []
        )
    )

    monkeypatch.setattr(
        pipeline,
        "generate_legal_answer",
        lambda **kwargs: {
            "answer": "Everyone has the right to personal liberty.",
            "question_type": "legal_question",
            "glossary_definitions": [],
            "legal_passages": []
        }
    )

    monkeypatch.setattr(
        pipeline,
        "translate_from_english",
        lambda **kwargs: "Translated legal answer."
    )

    result = instance.process_question(
        question="Yoruba question",
        language="yoruba"
    )

    assert result["status"] == "success"
    assert result["english_question"] == "What is personal liberty?"
    assert result["english_answer"] == (
        "Everyone has the right to personal liberty."
    )
    assert result["final_answer"] == "Translated legal answer."


def test_glossary_matches_passed_to_legal_qa(
    setup_pipeline,
    monkeypatch
):

    instance, fake_glossary_matches = setup_pipeline

    monkeypatch.setattr(
        pipeline,
        "validate_language",
        lambda question, language: {
            "status": "valid",
            "message": "Valid question."
        }
    )

    monkeypatch.setattr(
        pipeline,
        "translate_to_english",
        lambda **kwargs: (
            "What is personal liberty?",
            fake_glossary_matches
        )
    )

    captured_arguments = {}

    def fake_legal_answer(**kwargs):
        captured_arguments.update(kwargs)

        return {
            "answer": "A legal answer.",
            "question_type": "legal_question",
            "glossary_definitions": fake_glossary_matches,
            "legal_passages": []
        }

    monkeypatch.setattr(
        pipeline,
        "generate_legal_answer",
        fake_legal_answer
    )

    monkeypatch.setattr(
        pipeline,
        "translate_from_english",
        lambda **kwargs: "Translated answer."
    )

    result = instance.process_question(
        question="Yoruba question",
        language="yoruba"
    )

    assert captured_arguments["glossary_matches"] == (
        fake_glossary_matches
    )
    assert result["status"] == "success"


def test_text_to_speech_success(setup_pipeline, monkeypatch):

    instance, _ = setup_pipeline

    monkeypatch.setattr(
        pipeline,
        "validate_language",
        lambda question, language: {
            "status": "valid",
            "message": "Valid question."
        }
    )

    monkeypatch.setattr(
        pipeline,
        "generate_legal_answer",
        lambda **kwargs: {
            "answer": "This is a legal answer.",
            "question_type": "legal_question",
            "glossary_definitions": [],
            "legal_passages": []
        }
    )

    result = instance.process_question(
        question="What is personal liberty?",
        language="english",
        speech_requested=True,
        tts_function=lambda text, language: "audio output"
    )

    assert result["speech"]["status"] == "success"
    assert result["speech"]["output"] == "audio output"
