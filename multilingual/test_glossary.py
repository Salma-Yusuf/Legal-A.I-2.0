
import json
import pytest

from glossary import (
    load_glossary,
    build_glossary_search,
    format_glossary_context
)


@pytest.fixture
def sample_glossary(tmp_path):
    glossary_data = {
        "entries": [
            {
                "term": "personal liberty",
                "meaning": "The right to freedom from unlawful detention.",
                "document": "Constitution"
            },
            {
                "term": "fundamental rights",
                "meaning": "Basic rights guaranteed by the Constitution.",
                "document": "Constitution"
            }
        ]
    }

    glossary_file = tmp_path / "test_glossary.json"

    glossary_file.write_text(
        json.dumps(glossary_data),
        encoding="utf-8"
    )

    return glossary_file


def test_load_glossary(sample_glossary):
    entries = load_glossary(sample_glossary)

    assert len(entries) == 2
    assert entries[0]["term"] == "personal liberty"


def test_glossary_exact_match(sample_glossary):
    entries = load_glossary(sample_glossary)
    search_glossary = build_glossary_search(entries)

    matches = search_glossary(
        "What does personal liberty mean?"
    )

    assert len(matches) == 1
    assert matches[0]["term"] == "personal liberty"


def test_glossary_no_match(sample_glossary):
    entries = load_glossary(sample_glossary)
    search_glossary = build_glossary_search(entries)

    matches = search_glossary(
        "What is the weather today?"
    )

    assert matches == []


def test_format_glossary_context(sample_glossary):
    entries = load_glossary(sample_glossary)
    search_glossary = build_glossary_search(entries)

    context, matches = format_glossary_context(
        question="Explain personal liberty.",
        search_glossary=search_glossary
    )

    assert "personal liberty" in context
    assert len(matches) == 1


def test_supplied_matches_are_reused():
    supplied_matches = [
        {
            "term": "personal liberty",
            "meaning": "Freedom from unlawful detention.",
            "document": "Constitution",
            "match_type": "exact"
        }
    ]

    def search_should_not_run(question, max_results=8):
        raise AssertionError("Glossary search should not run again.")

    context, matches = format_glossary_context(
        question="Explain personal liberty.",
        search_glossary=search_should_not_run,
        entries=supplied_matches
    )

    assert "personal liberty" in context
    assert matches == supplied_matches
