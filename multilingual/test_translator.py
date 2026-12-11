
import pytest
import translator


@pytest.fixture
def fake_glossary_matches():
    return [
        {
            "term": "personal liberty",
            "meaning": "Freedom from unlawful detention.",
            "document": "Constitution",
            "match_type": "exact"
        }
    ]


def test_translate_to_english_returns_translation(monkeypatch):
    monkeypatch.setattr(
        translator,
        "generate_text",
        lambda messages, tokenizer, model, max_new_tokens=700:
            "What is personal liberty?"
    )

    search_calls = []

    def fake_search(question, max_results=8):
        search_calls.append(question)
        return []

    result = translator.translate_to_english(
        text="Kí ni ominira ara ẹni?",
        source_language="Yoruba",
        tokenizer="fake-tokenizer",
        model="fake-model",
        search_glossary=fake_search
    )

    assert result == "What is personal liberty?"
    assert search_calls == ["What is personal liberty?"]


def test_translate_to_english_returns_glossary_matches(
    monkeypatch,
    fake_glossary_matches
):
    monkeypatch.setattr(
        translator,
        "generate_text",
        lambda messages, tokenizer, model, max_new_tokens=700:
            "What is personal liberty?"
    )

    def fake_search(question, max_results=8):
        return fake_glossary_matches

    result = translator.translate_to_english(
        text="Kí ni ominira ara ẹni?",
        source_language="Yoruba",
        tokenizer="fake-tokenizer",
        model="fake-model",
        search_glossary=fake_search,
        return_glossary=True
    )

    translation, matches = result

    assert translation == "What is personal liberty?"
    assert matches == fake_glossary_matches


def test_translate_from_english_uses_glossary(
    monkeypatch,
    fake_glossary_matches
):
    captured_messages = []

    def fake_generate_text(
        messages,
        tokenizer,
        model,
        max_new_tokens=700
    ):
        captured_messages.extend(messages)
        return "Yoruba translation"

    monkeypatch.setattr(
        translator,
        "generate_text",
        fake_generate_text
    )

    def fake_search(question, max_results=8):
        return fake_glossary_matches

    result = translator.translate_from_english(
        text="Everyone has the right to personal liberty.",
        target_language="Yoruba",
        tokenizer="fake-tokenizer",
        model="fake-model",
        search_glossary=fake_search
    )

    assert result == "Yoruba translation"

    prompt_text = " ".join(
        str(message.get("content", ""))
        for message in captured_messages
    )

    assert "personal liberty" in prompt_text
    assert "Freedom from unlawful detention." in prompt_text


def test_translate_from_english_without_glossary(
    monkeypatch
):
    captured_messages = []

    def fake_generate_text(
        messages,
        tokenizer,
        model,
        max_new_tokens=700
    ):
        captured_messages.extend(messages)
        return "Hausa translation"

    monkeypatch.setattr(
        translator,
        "generate_text",
        fake_generate_text
    )

    def fake_search(question, max_results=8):
        return []

    result = translator.translate_from_english(
        text="What are fundamental rights?",
        target_language="Hausa",
        tokenizer="fake-tokenizer",
        model="fake-model",
        search_glossary=fake_search
    )

    assert result == "Hausa translation"
    assert captured_messages
