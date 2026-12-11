
import json
import re
import unicodedata
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
GLOSSARY_PATH = PROJECT_DIR / "glossary_data.json"

# Explicit relationships between phrases and glossary terms.
# These are related legal concepts, not necessarily identical definitions.

LEGAL_TERM_ALIASES = {}

def _normalise_text(text):
    text = unicodedata.normalize(
        "NFKC",
        str(text or "")
    ).lower()

    text = re.sub(r"[^\w\s'-]", " ", text)

    return re.sub(r"\s+", " ", text).strip()


def load_glossary(glossary_path):
    """
    Load and validate the legal glossary JSON file.

    Accepts either:
    - {"entries": [...]}
    - A JSON list of glossary entries.
    """

    glossary_path = Path(glossary_path)

    if not glossary_path.exists():
        raise FileNotFoundError(
            f"Glossary file not found: {glossary_path}"
        )

    with open(glossary_path, "r", encoding="utf-8") as file:
        glossary = json.load(file)

    if isinstance(glossary, list):
        glossary = {"entries": glossary}

    if (
        not isinstance(glossary, dict)
        or not isinstance(glossary.get("entries"), list)
    ):
        raise ValueError(
            "The glossary must be a JSON object containing "
            "an 'entries' list or a JSON list of entries."
        )

    for i, entry in enumerate(glossary["entries"]):

        if (
            not isinstance(entry, dict)
            or not entry.get("term")
            or not entry.get("meaning")
        ):
            raise ValueError(
                f"Glossary entry {i} is missing a required "
                "'term' or 'meaning' field."
            )

    entries = glossary["entries"]

    print(
        f"Loaded {len(entries)} glossary entries "
        f"from {glossary_path.name}."
    )

    return entries


def build_glossary_search(glossary_entries):
    """
    Build a glossary search function using:
    1. Exact legal-term matches.
    2. Explicitly defined related legal concepts.

    Does not use loose keyword overlap.
    """

    def search_glossary(question, max_results=8):

        question_norm = _normalise_text(question)

        matches = []
        matched_terms = set()

        # 1. Exact legal-term matches
        for entry in glossary_entries:

            term = str(entry.get("term", "")).strip()
            meaning = str(entry.get("meaning", "")).strip()

            if not term or not meaning:
                continue

            term_norm = _normalise_text(term)

            if not term_norm:
                continue

            pattern = (
                r"(?<!\w)"
                + re.escape(term_norm)
                + r"(?!\w)"
            )

            if re.search(pattern, question_norm):

                matches.append({
                    "term": term,
                    "meaning": meaning,
                    "document": entry.get(
                        "document", "Not specified"
                    ),
                    "match_type": "exact"
                })

                matched_terms.add(term_norm)

        # 2. Explicitly related legal terms
        for phrase, related_terms in LEGAL_TERM_ALIASES.items():

            phrase_norm = _normalise_text(phrase)

            pattern = (
                r"(?<!\w)"
                + re.escape(phrase_norm)
                + r"(?!\w)"
            )

            if not re.search(pattern, question_norm):
                continue

            for related_term in related_terms:

                related_norm = _normalise_text(related_term)

                if related_norm in matched_terms:
                    continue

                for entry in glossary_entries:

                    term = str(
                        entry.get("term", "")
                    ).strip()

                    meaning = str(
                        entry.get("meaning", "")
                    ).strip()

                    if not term or not meaning:
                        continue

                    if _normalise_text(term) == related_norm:

                        matches.append({
                            "term": term,
                            "meaning": meaning,
                            "document": entry.get(
                                "document", "Not specified"
                            ),
                            "match_type": "related"
                        })

                        matched_terms.add(related_norm)
                        break

        return matches[:max_results]

    return search_glossary


def format_glossary_context(
    question,
    search_glossary,
    max_results=8,
    entries=None
):
    """
    Format supplied glossary entries or retrieve them if not supplied.
    """

    # Search only when entries were not supplied.
    if entries is None:
        entries = search_glossary(
            question,
            max_results=max_results
        )

    if not entries:
        return (
            "GLOSSARY CONTEXT:\n"
            "No directly matching or explicitly related glossary "
            "entry was found. Do not invent a glossary definition."
        ), []

    lines = [
        "GLOSSARY CONTEXT "
        "(retrieved from the legal glossary):"
    ]

    for item in entries:

        match_description = (
            "Exact legal-term match"
            if item["match_type"] == "exact"
            else "Related legal concept"
        )

        lines.append(
            f"Legal term: {item['term']}\n"
            f"Match type: {match_description}\n"
            f"Definition: {item['meaning']}\n"
            f"Source document: {item['document']}"
        )

    return "\n\n".join(lines), entries