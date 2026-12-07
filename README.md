# Legal-AI 2.0 — Voice-First, Multilingual Nigerian Legal Assistant

> **Project status:** Research and development. The architecture described below is the target design; components must not be described as operational until implementation and test evidence is committed. The current legal corpus is a working, quality-controlled collection and is **not approved for production legal-answer retrieval**.

Legal-AI 2.0 aims to make Nigerian legal information easier to access by allowing people to ask questions in **Yoruba, Hausa, Igbo, and Nigerian Pidgin**, using either speech or text, and receive a plain-language response in the same language with traceable references to the relevant legal source and statutory provision.

The project rebuilds and extends the English-focused LegalAidGPT baseline. It focuses on legal-data quality, multilingual language processing, grounded retrieval, citation verification, evaluation, and efficient deployment. This is a **data science / NLP / retrieval-augmented generation (RAG) project**; a frontend is not a project requirement at this stage.

---

## 1. Project objectives

1. Build a traceable, carefully categorised collection of Nigerian legal and supporting documents.
2. Preserve document provenance, jurisdiction, instrument type, legal status, version, source URL, extraction status, and verification status.
3. Support legal questions spoken or typed in Yoruba, Hausa, Igbo, and Nigerian Pidgin.
4. Use NCAIR speech-recognition resources for speech transcription, subject to model access, licensing, and language-coverage verification.
5. Use N-ATLAS for translation of supported-language questions into English for retrieval and for rendering grounded answers back into the user's language, subject to integration and evaluation.
6. Retrieve relevant provisions from approved sources rather than relying on model memory.
7. Verify that answers and statutory citations are supported by retrieved legal text; abstain or explain a coverage gap when support is insufficient.
8. Add text-to-speech (TTS) so responses can be spoken in the same language, after suitable voices and language quality have been verified.
9. Evaluate legal grounding, retrieval quality, citation correctness, translation quality, speech recognition, latency, memory use, and safe abstention.
10. Optimise the system for practical CPU / edge deployment where feasible.

## 2. Intended users and use boundary

The intended users are people who need accessible explanations of Nigerian legal information, including people who are more comfortable communicating in local Nigerian languages than in English.

Legal-AI 2.0 is an information and research assistant, **not a lawyer, law firm, court, regulator, or substitute for professional legal advice**. It must not present uncertain interpretations as settled law, invent statutory sections, or conceal uncertainty. For urgent, high-risk, or fact-specific matters, the system should direct users to appropriate qualified legal assistance or official services.

## 3. Target system workflow

```text
User question
   |
   +--> Typed text --------------------------------------+
   |                                                    |
   +--> Spoken audio --> NCAIR ASR --> transcript + language identification
                                                        |
                                  N-ATLAS translation to English
                                                        |
                                      Input validation / safety checks
                                                        |
                                  Approved legal corpus and metadata filters
                                                        |
                                         Retrieval and reranking
                                                        |
                                      Grounded answer generation
                                                        |
                              Citation / provision support verification
                                      |                 |
                                  Supported          Unsupported
                                      |                 |
                         Translate answer back       Abstain, clarify,
                            with N-ATLAS             or explain coverage gap
                                      |
                              Same-language response
                                      |
                           TTS in the response language
                                      |
                                     User
```

This is the **target architecture**, not a claim that every component is already integrated. The implementation must record which model and version handled each stage and preserve the link between the user's original question, transcript, translated query, retrieved source passages, generated answer, citations, and translated response.

### Core design principles

- **Source-first:** Legal answers must be grounded in approved source documents and identifiable provisions.
- **Conservative corpus admission:** A file is not approved merely because it has been downloaded, extracted, or placed in a folder.
- **Language preservation:** Keep the original user language and transcript alongside any English translation.
- **Traceability:** Every retrieved chunk must retain document ID, source/version, jurisdiction, instrument type, section or page locator, and verification status.
- **Abstention:** If evidence is missing, conflicting, out of date, or not sufficiently relevant, the system should say so rather than fabricate an answer.
- **Measured claims:** Accuracy, speed, translation quality, and deployment improvements must be supported by reproducible test results.
- **Privacy and safety:** Minimise sensitive user data, avoid unnecessary retention, and clearly communicate system limitations.

## 4. Relationship to the original LegalAidGPT baseline

The project uses the supplied `LegalAidGPT` repository as its baseline reference. The baseline README and evaluation artefacts describe an English-oriented application using:

- Python 3.12
- Streamlit
- Ollama with `llama3.2:3b`
- `nomic-embed-text` embeddings
- ChromaDB vector storage
- PyMuPDF for PDF text extraction

The documented baseline workflow includes source registration, text extraction, chunking (approximately 1,500 characters), embeddings, ChromaDB indexing, safety/scope checks, curated or section lookup, retrieval, answer generation, and citation/grounding checks. The recorded configuration includes `TOP_K=4`, a similarity threshold of `0.62`, a 4,096-token context, a maximum of 350 new tokens, temperature `0`, and a 120-second timeout. These are **baseline-repository settings**, not guaranteed settings for the new system.

The baseline evaluation report dated **10 November 2026** records 31 questions, with 22 passing (71%), and an average latency of 47 seconds for model-required questions. It also reports 92% correct source citation for questions naming an expected source, 86% correct decline/redirect behaviour, and 25% wrong refusals. These figures describe the original baseline evaluation only. They are not results for Legal-AI 2.0.

## 5. Project workstreams and repository branches

Work should be developed in focused branches and integrated through reviewed pull requests. The following branch names reflect the currently established workstreams; additional workstreams should be documented by the project team before branch creation.

| Workstream | Suggested / established branch | Responsibility | Current evidence/status |
|---|---|---|---|
| Branch 1 — Legal data collection and database development | `feature/legal-data-collection` | Audit baseline documents; identify gaps; collect and register legal sources; extract and clean text; categorise documents; record provenance, legal status, schedules, corrections, and QA. | A consolidated working package exists. Important source-authenticity, extraction-reconciliation, and schedule-verification gates remain open. Not production-approved. |
| Branch 2 — Language and translation pipeline | Create and document a dedicated feature branch | Evaluate language coverage and translation accuracy; prepare language test data; integrate N-ATLAS for query translation and answer rendering where supported. | Planned workstream; do not claim completed integration without code and test evidence. |
| Branch 3 — Speech processing | Create and document a dedicated feature branch | Evaluate NCAIR ASR for Yoruba, Hausa, Igbo, and Nigerian Pidgin; prepare audio/transcript tests; integrate speech input and TTS output. | Planned workstream; model access, supported languages, licensing, and measured quality must be verified. |
| Branch 4 — RAG and application integration | Create and document a dedicated feature branch | Integrate approved corpus, metadata-aware retrieval, grounded generation, citation checks, language pipeline, and safe abstention. | Target implementation; only approved legal sources may enter answer retrieval. |
| Branch 5 — Model evaluation, optimisation and deployment | `feature/model-evaluation-optimization-deployment` | Document baseline, define evaluation protocol, test retrieval/citations/languages/speech/latency/memory, optimise, and prepare deployment guidance. | Initial research and evaluation package exists. New-system performance results are not yet established by that package. |

The workstream numbering is a project coordination aid. Teams should keep the repository's actual branch names and ownership documented in pull requests and the project tracker.

## 6. Branch 1 — Legal data collection and database development

Branch 1 provides the legal-document foundation for the system. Its package includes source registers, cleaned text records, categorisation registers, correction records, schedule evidence, and handoff / release-gate documentation.

### Main Branch 1 folder guide

| Folder | Purpose |
|---|---|
| `01_Source_Registers/` | Baseline source register, extraction report, and clean-text reconciliation records. |
| `02_Cleaned_Text/` | Text extracted from the baseline repository documents. These files retain recorded reconciliation and approval caveats. |
| `03_Categorized_Dataset/` | Master legal-document register and additional-document collection registers. |
| `04_QA_and_Handoff/` | Reconciliation status, closeout notes, manifests, and legal-document assembly / release-gate reports. |
| `05_Correction_Assets/` | Document-specific OCR corrections, correction registers, extraction inventories, and QA records, including FCCPA materials. |
| `06_Schedule_Verification/` | Schedule inventory and verification records. |
| `07_Schedule_Transcriptions/` | Consolidated schedule text extracts and related evidence. Treat extracts according to their individual verification status. |
| `07_RAG_and_Production_Gate/` | RAG admission and production-gate documentation. |
| `06_NEW_SOURCE_BATCH_REVIEW/` | Review artefacts for the additional source batch. |

Folder numbering reflects the prepared Branch 1 upload package; do not infer approval from a folder's presence. Read the status and release-gate files before using any document in the RAG index.

### Current Branch 1 limitations and admission rules

The Branch 1 records explicitly preserve unresolved issues. Among them:

- The original baseline source register contains 26 records, while the preserved extraction report and available clean text contain 25 records.
- The available clean-text character counts differ from the earlier extraction report for all 25 available files; these differences require reconciliation against the exact source and extraction process.
- The Legal Aid Act-labelled copy in the baseline material is labelled as a Bill and is not accepted as proof of the gazetted Act.
- The VAPP Act 2015 text is identified as missing / scanned-only in the baseline records and remains excluded pending a readable authoritative source and OCR QA.
- The FCCPC consumer regulations exposure draft is a draft, not an in-force regulation.
- The tenant-rights starter pack is guidance material, not legislation.
- Secondary commentary and international supporting material must not be represented as Nigerian primary legislation.
- Some combined Act / Rules or Act / subsidiary-instrument materials require separation before ingestion.
- Corpus-wide schedule image verification and authoritative source checks are not complete. Certain schedule candidates are quarantined or excluded, including Bill-labelled material.
- Original authoritative PDFs and source URLs / provenance are missing for a number of baseline records.

**RAG admission rule:** A document must not be marked approved for indexing until its source authenticity, legal status, jurisdiction, version, completeness, extraction quality, provenance, and relevant section/page locators have passed the documented checks. Unverified, draft, Bill-labelled, incomplete, or otherwise excluded material must remain out of production legal-answer retrieval.

## 7. Branch 5 — Evaluation, optimisation and deployment

Branch 5 records the original system review, known baseline limitations, proposed Legal-AI 2.0 approach, comparative analysis, evaluation metrics, question sets, experiment plan, and future-developer guidance.

### Main Branch 5 folder guide

| Folder | Purpose |
|---|---|
| `research/` | Previous-work review, limitations, Legal-AI 2.0 approach, comparison, future work, and references. |
| `evaluation/` | Baseline results, evaluation questions, retrieval and citation test templates, latency/memory records, and evaluation reports. |
| `experiments/` | Experiment plan and experiment log template. |
| `documentation/` | Target architecture, testing guide, and future-developer guide. |

The initial Branch 5 package defines an evaluation plan; it does not demonstrate that the proposed multilingual system has achieved a particular accuracy, latency, translation score, or deployment improvement. New-system results must be measured and reported separately from the original baseline.

## 8. Evaluation framework

Evaluation should be staged so failures can be traced to the relevant pipeline component.

| Layer | What to evaluate | Example evidence to retain |
|---|---|---|
| Corpus quality | Authenticity, legal status, jurisdiction, version, completeness, extraction quality, duplicate detection, section/page coverage. | Source register, source PDFs, checksums, OCR review logs, admission decisions. |
| ASR | Word / character error, named entities, legal terms, code-switching, dialect and noise robustness, language identification. | Audio test set, reference transcripts, model/version, per-language metrics and error analysis. |
| Translation | Meaning preservation, legal terminology, negation, dates, parties, section numbers, and answer readability. | Parallel test set, human review rubric, per-language scores, examples of critical errors. |
| Retrieval | Recall@k, precision@k, MRR / nDCG where appropriate, correct jurisdiction and instrument selection, section-level retrieval. | Fixed query set, relevant passage labels, retrieved passage IDs, ranking outputs. |
| Answer grounding | Factual support, completeness, uncertainty, correct abstention, no fabricated law. | Human-annotated answers, evidence links, error categories. |
| Citation | Correct Act / instrument, section, subsection, schedule, and source version. | Citation audit sheet and source-to-answer trace. |
| TTS | Pronunciation, intelligibility, language match, prosody, and legal names / terms. | Audio outputs, listener review, model/version and language-specific results. |
| Performance | End-to-end latency and per-stage latency, peak memory, CPU load, model footprint, throughput. | Reproducible hardware/software configuration and benchmark logs. |
| Safety | Out-of-scope handling, emergency / high-risk routing, privacy, prompt injection, and unsafe requests. | Red-team cases, refusal / escalation analysis, incident log. |

Report results per language and per task. Include sample size, dataset split, model version, hardware, test date, metric definition, confidence interval where appropriate, and representative errors. Do not compare scores from different test sets as if they were directly comparable.

## 9. Data and document governance

Each legal document should have, at minimum, the following metadata where available:

- Stable document ID and title
- Jurisdiction and geographic applicability
- Instrument family and document type (Act, regulation, rule, directive, judgment, bill, draft, guidance, commentary, treaty, etc.)
- Enactment / issue date, commencement date, amendment status, and version
- Issuing authority / court
- Primary source URL and date accessed
- Local source-file name and SHA-256 checksum
- Extraction method and OCR status
- Page, section, subsection, schedule, and paragraph locators
- Completeness and quality-review status
- Legal-status decision and rationale
- RAG admission status and reviewer / review date

Never silently overwrite a source PDF or a previous transcription. Preserve originals, log corrections, record who made the change and why, and regenerate checksums after authorised changes. Distinguish verbatim transcription from normalised text, OCR output, summaries, and secondary commentary.

## 10. Suggested repository layout

The exact layout may evolve as branches are integrated. A recommended top-level structure is:

```text
Legal-AI-2.0/
├── README.md
├── LICENSE
├── CITATION.cff
├── .gitignore
├── docs/
│   ├── architecture/
│   ├── data-governance/
│   ├── evaluation/
│   └── decisions/
├── data/
│   ├── README.md
│   ├── source_registers/
│   ├── metadata/
│   └── samples/                 # small, approved, non-sensitive samples only
├── src/
│   ├── corpus/
│   ├── asr/
│   ├── translation/
│   ├── retrieval/
│   ├── generation/
│   ├── citation_verification/
│   └── tts/
├── evaluation/
│   ├── datasets/
│   ├── metrics/
│   ├── reports/
│   └── experiments/
├── tests/
├── scripts/
└── deployment/
```

This is a recommended target layout, not a claim that all these directories or modules already exist. Large source PDFs and model weights should not be committed casually. Use an approved storage mechanism, Git LFS where appropriate, or documented source links and checksums, while respecting copyright, licensing, privacy, and repository limits.

## 11. Development setup

The baseline repository documents Python 3.12. The integrated Legal-AI 2.0 implementation should pin and document its own tested Python and dependency versions rather than assuming all baseline dependencies remain suitable.

A typical local setup for Python components is:

```bash
# Clone the repository
git clone <YOUR_REPOSITORY_URL>
cd Legal-AI-2.0

# Create and activate a virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# Install the dependencies after the project provides a pinned file
pip install -r requirements.txt
```

Do not run the final two steps until the repository contains a maintained `requirements.txt` or equivalent lock file. Model services such as Ollama, NCAIR ASR, and N-ATLAS may have separate installation, access, licence, hardware, or API requirements. Document these separately and never commit API keys or credentials.

## 12. Configuration and secrets

- Keep secrets in environment variables or an approved secrets manager.
- Provide `.env.example` with placeholder variable names only.
- Add `.env`, credentials, access tokens, private user audio, and private case information to `.gitignore`.
- Record model identifiers, versions, language settings, and inference parameters in experiment logs.
- Do not hard-code private keys or personal data in notebooks, source code, test fixtures, or commit messages.

## 13. Testing and quality assurance

Before a pull request is merged:

1. Run formatting, linting, static checks, and unit tests relevant to the changed module.
2. Run integration tests for the affected pipeline stages.
3. Confirm that all legal answers used in tests can be traced to source passages and exact legal locators.
4. Verify that draft, Bill-labelled, incomplete, or unapproved documents are excluded from the approved retrieval index.
5. Test unsupported-language, low-confidence ASR, ambiguous query, missing-source, conflicting-source, and out-of-scope cases.
6. Record per-language results and representative errors.
7. Update documentation, data registers, model cards / configuration notes, and experiment logs.
8. Do not mark a feature complete based only on successful code execution; attach test evidence.

## 14. Git and contribution workflow

Use feature branches rather than committing experimental work directly to `main`.

```bash
git checkout main
git pull origin main
git checkout -b feature/<short-workstream-name>

# Make changes, test, and review
git add <files>
git commit -m "Describe the change clearly"
git push -u origin feature/<short-workstream-name>
```

Then open a pull request into `main`. A pull request should include:

- Purpose and scope of the change
- Related workstream / issue
- Files and datasets added or changed
- Tests run and their results
- Data provenance and licence notes for new sources
- Known limitations and unresolved questions
- Screenshots or sample outputs only where useful and safe

Do not upload a large ZIP archive as the repository's only representation of a workstream. Extract it and preserve its folder structure. GitHub's browser upload has per-file size restrictions; use an appropriate Git workflow or Git LFS for permitted large files. Do not split archives into arbitrary fragments unless the team has a documented reconstruction procedure.

## 15. Known limitations and risks

- The original baseline is English-oriented and has documented accuracy, refusal, and latency limitations.
- The proposed multilingual pipeline depends on verified language coverage and availability of NCAIR ASR and N-ATLAS resources.
- Translation errors in legal terminology, negation, dates, parties, and section references can materially change meaning.
- Speech performance may vary by dialect, accent, background noise, and code-switching.
- The legal corpus still has provenance, source-authenticity, extraction reconciliation, completeness, and schedule-verification gaps.
- OCR and text-layer extraction can omit, merge, or misread legal provisions and tables.
- Laws may be amended, repealed, commenced at a later date, or apply only in particular jurisdictions.
- CPU / edge deployment may constrain model size, memory, throughput, and response time.
- A high retrieval score does not by itself prove legal correctness; human legal review remains necessary for high-impact use.

## 16. Roadmap

1. Complete source acquisition, provenance checks, document reconciliation, and legal-status review for Branch 1.
2. Establish a controlled, approved corpus and metadata schema before exposing documents to RAG.
3. Build representative Yoruba, Hausa, Igbo, and Nigerian Pidgin evaluation sets, including legal terminology and code-switching.
4. Evaluate candidate NCAIR ASR and N-ATLAS models and record licensing, supported languages, and reproducible results.
5. Integrate text-first multilingual retrieval and citation verification before adding speech interaction end to end.
6. Add ASR and TTS with per-language human evaluation.
7. Run end-to-end legal grounding, safety, latency, and memory benchmarks.
8. Optimise for CPU / edge deployment based on measured bottlenecks.
9. Conduct legal-domain review, privacy/security review, and a documented release gate before any real-world deployment.

## 17. Responsible use and disclaimer

This repository is for research and development. It does not provide legal representation or guarantee that every source is current, complete, or applicable to a user's circumstances. Users should verify important matters against official current sources and consult qualified legal professionals where needed. The system must disclose uncertainty and must not fabricate authorities or citations.

## 18. Project status summary

| Area | Status reflected by current project records |
|---|---|
| Original LegalAidGPT baseline review | Documented from the supplied baseline repository and its evaluation report. |
| Branch 1 legal data work | Consolidated working package with registers, cleaned text, corrections, and QA evidence; several source and verification gates remain open. |
| Branch 5 evaluation research | Initial research and evaluation framework prepared; no new-system performance claim established. |
| Yoruba / Hausa / Igbo / Nigerian Pidgin support | Target requirement; implementation and quality must be demonstrated per language. |
| NCAIR ASR integration | Target requirement; availability, coverage, and measured performance must be verified. |
| N-ATLAS translation integration | Target requirement; integration and legal translation quality must be verified. |
| TTS | Target requirement; language and voice quality must be tested. |
| Integrated multilingual RAG | Target architecture; operational status requires implementation and test evidence. |
| Production deployment | Not approved by the current Branch 1 / Branch 5 records. |

---

## Acknowledgement

This project builds on the supplied LegalAidGPT baseline repository and the work of contributors across legal data collection, language processing, speech processing, retrieval, evaluation, and deployment. Please add contributor names, affiliations, funding acknowledgements, and formal citations only when confirmed by the project team.
