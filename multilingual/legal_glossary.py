import json
import re
import unicodedata
from pathlib import Path

# Locate the glossary JSON file.
GLOSSARY_FILE = Path(__file__).parent / "glossary_data.json"


def load_glossary():
    """Load multilingual legal glossary data."""
    with open(GLOSSARY_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


GLOSSARY = load_glossary()

DISCLAIMER = GLOSSARY["disclaimer"]
GLOSSARY_TITLE = GLOSSARY["glossary_title"]
ENTRIES = GLOSSARY["entries"]
LANGUAGES = GLOSSARY.get("languages", {})


def normalize_text(text):
    """Normalise text while preserving Unicode characters."""
    text = unicodedata.normalize("NFC", text)
    text = text.lower().replace("\u2019", "'")
    text = re.sub(r"[^\w'\- ]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def build_index(entries):
    """Index English terms, aliases and available translations."""
    index = {}

    for entry in entries:
        index[normalize_text(entry["term"])] = entry

        for alias in entry.get("aliases", []):
            index[normalize_text(alias)] = entry

        for language, translation in entry.get("translations", {}).items():
            equivalent = translation.get("equivalent", "")
            if equivalent:
                index[normalize_text(equivalent)] = entry

    return index


INDEX = build_index(ENTRIES)


def lookup_term(question):
    """Find a glossary term in a user's question."""
    question = normalize_text(question)

    prefixes = [
        "what is the meaning of ",
        "what is the definition of ",
        "meaning of ",
        "definition of ",
        "what does ",
        "what is ",
        "define ",
        "explain "
    ]

    for prefix in prefixes:
        if question.startswith(prefix):
            question = question[len(prefix):]
            break

    question = re.sub(r"\s+(mean|means)$", "", question)
    question = question.strip()

    # Try exact matching first.
    if question in INDEX:
        return INDEX[question]

    # Then search for a known term within a longer question.
    for term in sorted(INDEX, key=len, reverse=True):
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", question):
            return INDEX[term]

    return None


def format_answer(entry):
    """Format a direct glossary definition answer."""
    parts = [
        f"**{entry['term'].title()}**",
        entry["meaning"]
    ]

    if entry.get("legal_context"):
        parts.append(f"Legal context: {entry['legal_context']}")

    if entry.get("example"):
        parts.append(f"*Example:* {entry['example']}")

    parts.append(DISCLAIMER)

    return "\n\n".join(parts)


def get_glossary_answer(question):
    """Return a direct answer for definition-based questions."""
    entry = lookup_term(question)

    if entry is None:
        return None

    return format_answer(entry)


def get_glossary_context(question, language=None):
    """
    Retrieve relevant glossary information for N-ATLaS.

    This function does not generate an answer.
    It returns terminology context for the model.
    """
    entry = lookup_term(question)

    if entry is None:
        return ""

    context = [
        f"Legal term: {entry['term']}",
        f"Definition: {entry['meaning']}",
        f"Legal context: {entry.get('legal_context', 'Not specified')}"
    ]

    if entry.get("example"):
        context.append(f"Example: {entry['example']}")

    if language:
        translation = entry.get("translations", {}).get(language, {})
        equivalent = translation.get("equivalent", "")
        explanation = translation.get("explanation", "")
        status = translation.get("validation_status", "pending")

        if equivalent:
            context.append(
                f"{LANGUAGES.get(language, language)} equivalent: {equivalent}"
            )

        if explanation:
            context.append(f"Translation explanation: {explanation}")

        context.append(f"Translation validation status: {status}")

    source = entry.get("source", {})
    if source.get("document"):
        context.append(f"Legal source: {source['document']}")

    if source.get("section"):
        context.append(f"Legal section: {source['section']}")

    return "\n".join(context)


def format_glossary_prompt(question, language=None):
    """Prepare glossary context for an N-ATLaS prompt."""
    context = get_glossary_context(question, language)

    if not context:
        return ""

    return f"""
Use the following legal glossary as terminology guidance.

Do not treat it as a substitute for the retrieved legal documents.
Preserve the meaning of legal terms.
Do not invent translations where an equivalent is unavailable.
Treat unvalidated translations as provisional.

GLOSSARY CONTEXT:
{context}

USER QUESTION:
{question}
"""


def get_all_terms():
    """Return all available English legal terms."""
    return [entry["term"] for entry in ENTRIES]
