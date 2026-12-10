
import re
import json
from pathlib import Path



# LOCATING LEGAL DOCUMENTS


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LEGAL_DOCS_FOLDER = PROJECT_ROOT / "02_Cleaned_Text"
GLOSSARY_FILE = Path(__file__).resolve().parent / "glossary_data.json"

print("Legal documents folder:", LEGAL_DOCS_FOLDER)
print("Folder exists:", LEGAL_DOCS_FOLDER.exists())
print("Number of text documents:", len(list(LEGAL_DOCS_FOLDER.glob("*.txt"))))



# LEGAL DOCUMENT SCANNER


DEFINITION_PATTERN = re.compile(
    r'["“]([^"”]{2,100})["”]\s+'
    r'(?:means|shall mean|refers to|includes)\s+'
    r'(.{5,2000}?)'
    r'(?=\s*["“][^"”]{2,100}["”]\s+'
    r'(?:means|shall mean|includes|refers to)\b|$)',
    re.IGNORECASE | re.DOTALL
)

EXCLUDED_TERMS = {
    "court",
    "future enactment",
    "medical officer",
    "probation order"
}



# CLEANING DEFINITIONS


def remove_heading_artifacts(text):

    headings = [
        r'\s*Interpretation under this Part\.\s*',
        r'\s*Meaning of probation order\.\s*'
    ]

    for heading in headings:
        text = re.sub(heading, ' ', text, flags=re.IGNORECASE)

    return text


def clean_definition_text(text):

    text = re.sub(r'\s+', ' ', text)

    return text.strip(" \t\n\r;:,")



# EXTRACTING DEFINITIONS


def extract_definition_candidates():

    candidates = []

    if not LEGAL_DOCS_FOLDER.exists():
        print("Legal documents folder not found.")
        return candidates

    for document in LEGAL_DOCS_FOLDER.glob("*.txt"):

        try:
            content = document.read_text(
                encoding="utf-8",
                errors="ignore"
            )
        except OSError:
            continue

        for match in DEFINITION_PATTERN.finditer(content):

            term = clean_definition_text(match.group(1))

            meaning = clean_definition_text(
                remove_heading_artifacts(match.group(2))
            )

            if not term or len(term) > 100 or not meaning:
                continue

            if term.lower() in EXCLUDED_TERMS:
                continue

            # Correct known extraction issue.
            if term.lower() == "law officer":
                meaning = meaning.split('; "legal guardian"', 1)[0]
                meaning = clean_definition_text(meaning)

            candidates.append({
                "term": term,
                "candidate_definition": meaning,
                "source_document": document.name,
                "context": content[
                    max(0, match.start() - 150):
                    min(len(content), match.end() + 150)
                ]
            })

    # Removing duplicate candidates.
    unique_candidates = []
    seen = set()

    for item in candidates:

        key = (
            item["term"].lower(),
            item["source_document"],
            item["candidate_definition"].lower()
        )

        if key not in seen:
            seen.add(key)
            unique_candidates.append(item)

    return unique_candidates



# INSPECTING INDIVIDUAL DEFINITIONS

def inspect_term(term, document_name):

    document = LEGAL_DOCS_FOLDER / document_name

    content = document.read_text(
        encoding="utf-8",
        errors="ignore"
    )

    pattern = re.compile(
        r'["“]' + re.escape(term) +
        r'["”]\s+(?:means|shall mean|refers to|includes)\s*'
        r'(.+?)(?=;?\s*["“][^"”]+["”]\s+'
        r'(?:means|shall mean|refers to|includes)\b)',
        re.IGNORECASE | re.DOTALL
    )

    match = pattern.search(content)

    if not match:
        print("Definition not found.")
        return

    meaning = clean_definition_text(
        remove_heading_artifacts(match.group(1))
    )

    meaning = re.sub(r'\s*\(2\).*', '', meaning, flags=re.IGNORECASE)

    if term.lower() == "law officer":
        meaning = meaning.split('; "legal guardian"', 1)[0]

    print("\nDEFINITION:")
    print(meaning)

    print("\nSOURCE DOCUMENT:")
    print(document.name)



# DISPLAYING EXTRACTED DEFINITIONS


def show_definition_candidates(limit=30):

    candidates = extract_definition_candidates()

    print(f"\nFound {len(candidates)} possible definitions.\n")

    for number, item in enumerate(candidates[:limit], start=1):

        print(f"{number}. TERM: {item['term']}")
        print(f"   DOCUMENT: {item['source_document']}")
        print(f"   POSSIBLE DEFINITION: {item['candidate_definition']}")
        print(f"   CONTEXT: {item['context']}")



# GENERATING THE SIMPLE LEGAL GLOSSARY

def generate_glossary():

    candidates = extract_definition_candidates()

    with open(GLOSSARY_FILE, "r", encoding="utf-8") as file:
        glossary = json.load(file)

    existing_terms = {
        entry["term"].strip().lower()
        for entry in glossary["entries"]
    }

    for item in candidates:

        term = item["term"].strip()

        if term.lower() in existing_terms:
            continue

        glossary["entries"].append({
            "term": term,
            "meaning": clean_definition_text(
                item["candidate_definition"]
            ),
            "document": item["source_document"]
        })

        existing_terms.add(term.lower())

    # Adding the legal guardian separately.
    if "legal guardian" not in existing_terms:

        glossary["entries"].append({
            "term": "legal guardian",
            "meaning": (
                "A person appointed, according to law, to be his guardian "
                "by deed or will, or by order of a court of competent jurisdiction."
            ),
            "document": "acja_2015.txt"
        })

    with open(GLOSSARY_FILE, "w", encoding="utf-8") as file:
        json.dump(glossary, file, ensure_ascii=False, indent=2)

    print("\nGlossary generation complete.")
    print("Total glossary entries:", len(glossary["entries"]))



# RUN

if __name__ == "__main__":
    generate_glossary()
