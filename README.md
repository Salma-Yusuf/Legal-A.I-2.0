# Legal-AI 2.0
## Voice-First, Multilingual Nigerian Legal Information Assistant

Legal-AI 2.0 is a research and development project that aims to make Nigerian legal information more accessible. It is designed to let users ask legal-information questions by text or speech in **Yoruba, Hausa, Igbo, and Nigerian Pidgin**, and receive a clear response in the language they selected, with references to the legal materials used.

The project focuses on legal-document preparation, multilingual natural language processing, speech processing, retrieval-augmented generation (RAG), citation verification, evaluation, and efficient deployment. It is a **data science / NLP / RAG project**; a frontend is not required for the current project scope.

> **Project status:** Research and development. The workflow in this README describes the intended integrated system. A feature should only be described as operational after its implementation and test evidence have been committed. Language availability in a configuration file does not, by itself, prove that the language has been validated.

---

## 1. Project objectives

1. Maintain a traceable collection of Nigerian legal and supporting documents.
2. Preserve each document's source, jurisdiction, instrument type, legal status, version, extraction quality, and verification status.
3. Support typed and spoken legal-information questions in the target Nigerian languages.
4. Use NCAIR speech-recognition resources where access, licensing, language coverage, and quality have been confirmed.
5. Use **N-ATLaS as the central language model** for supported-language translation and grounded answer generation.
6. Retrieve relevant provisions from the approved legal corpus rather than relying on model memory.
7. Check that answers and statutory references are supported by retrieved legal evidence.
8. Return responses in the user's selected language and provide speech output when a suitable TTS voice has been integrated and tested.
9. Evaluate ASR, translation, retrieval, legal grounding, citation correctness, TTS quality, latency, memory use, and safe abstention.
10. Investigate practical CPU and edge deployment options where feasible.

## 2. Intended use and limitations

Legal-AI 2.0 is an **educational legal-information assistant**. It is not a lawyer, law firm, court, regulator, or substitute for professional legal advice.

The system must:
- Avoid inventing laws, cases, statutory sections, or legal citations.
- Explain when the approved corpus does not contain enough evidence to answer.
- Distinguish legislation from Bills, drafts, guidance, commentary, and other supporting materials.
- Preserve source references and section, subsection, schedule, or page locators where available.
- Escalate urgent, high-risk, or fact-specific matters to appropriate qualified legal assistance.
- Minimise the collection and retention of sensitive user information.

---

## 3. Target system workflow

```text
User question
    |
    +--> Typed question ---------------------------------------+
    |                                                          |
    +--> Spoken question --> ASR --> transcript + language ID  |
                                                               |
                                      N-ATLaS translates to English
                                                               |
                                         Input validation / safety
                                                               |
                                      Approved legal-document corpus
                                                               |
                                            RAG retrieval / reranking
                                                               |
                                  N-ATLaS generates a grounded answer
                                                               |
                                      Citation and evidence checking
                                           /               \
                                      Supported         Unsupported
                                          |                  |
                                  Translate answer      Abstain, clarify,
                                  with N-ATLaS          or explain the gap
                                          |
                                  Same-language response
                                          |
                                  TTS, when available
                                          |
                                         User
```

This is the target architecture. It must not be represented as fully operational until the individual components have been integrated and tested.

### Model responsibilities

| Component | Intended responsibility |
|---|---|
| NCAIR ASR | Convert supported-language audio into text. |
| N-ATLaS | Translate supported-language questions into English, generate answers grounded in retrieved legal passages, and translate answers back into the selected language. |
| Embedding model | Convert legal passages and queries into vectors for semantic retrieval. The selected model and version must be documented. |
| ChromaDB or the selected vector store | Store and retrieve indexed legal-document chunks and their metadata. |
| RAG pipeline | Retrieve approved passages, apply metadata filters, and provide evidence to N-ATLaS. |
| Citation/evidence verifier | Check whether cited sources and provisions are supported by the retrieved evidence. |
| TTS provider | Convert the final response into speech for languages with a tested voice. |

**Architecture rule:** N-ATLaS is the agreed central language model for the integrated system. Do not silently route the main grounded answer-generation task to a separate Ollama/LLaMA model. Any alternative model should be documented as an explicitly approved experiment, not as the default production path.

---

## 4. Project branches and responsibilities

The project is divided into five workstreams. Each contributor should work in the branch assigned to their workstream and submit changes through a pull request.

| Workstream | Branch | Main responsibility |
|---|---|---|
| **Branch 1 — Legal Data Collection and Database Development** | `feature/legal-data-collection` | Prepare, organise, extract, clean, categorise, document, and quality-check the legal-document collection and its metadata. |
| **Branch 2 — Language and Translation Pipeline** | `feature/multilingual` | Work on language validation, N-ATLaS loading, query translation, answer generation, answer translation, and multilingual quality testing. |
| **Branch 3 — Speech Processing** | `speech-pipeline/abdulateef` | Work on audio processing, ASR integration and validation, language-specific speech tests, and TTS integration. |
| **Branch 4 — RAG and Application Integration** | `feature/rag-integration` *(proposed branch; create it if it does not exist)* | Connect the approved legal corpus, embeddings, vector database, retrieval, N-ATLaS generation, citation verification, and the language/speech components. |
| **Branch 5 — Model Evaluation, Optimisation and Deployment** | `feature/model-evaluation-optimization-deployment` | Define and run evaluations, measure quality and performance, optimise the integrated pipeline, and prepare deployment documentation. |

### Branch 1 — Legal Data Collection and Database Development

**Branch:** `feature/legal-data-collection`

Branch 1 provides the legal-document foundation for the project. Its work includes:
- Reviewing the baseline legal-document collection.
- Collecting and registering additional legal sources.
- Extracting text from PDFs and other source files.
- Cleaning and structuring extracted text.
- Categorising documents by jurisdiction, instrument type, and subject.
- Recording source URLs, provenance, dates, versions, and legal status.
- Maintaining correction records, extraction inventories, schedule records, and quality-assurance evidence.
- Preparing the dataset and handoff information for the RAG workstream.

**Handoff to Branch 4:** Provide the document register, cleaned text, metadata, source/provenance information, extraction and correction records, and the documented status of each document.

**Coordination note:** Branch 1's prepared work should be retained. Do not restart or duplicate its completed collection and extraction work. Branch 4 must respect the document-level verification and RAG-admission status supplied by Branch 1. A document must not enter legal-answer retrieval merely because it exists in the repository.

### Branch 2 — Language and Translation Pipeline

**Branch:** `feature/multilingual`

Branch 2 is responsible for:
- Loading and configuring N-ATLaS.
- Validating supported language inputs.
- Translating Yoruba, Hausa, Igbo, and Nigerian Pidgin text into English where the model's coverage has been verified.
- Translating grounded English answers back into the selected language.
- Preserving legal names, dates, negation, section numbers, citations, and other important legal details during translation.
- Preparing parallel test examples and human-review records.
- Connecting N-ATLaS answer generation to the legal passages supplied by Branch 4.

**Required integration:** N-ATLaS must generate the English answer from the question and retrieved legal evidence. Translation alone is not the complete language pipeline.

**Handoff to Branch 4:** Provide stable functions or documented interfaces for language validation, translation to English, grounded answer generation, and translation from English.

### Branch 3 — Speech Processing

**Branch:** `speech-pipeline/abdulateef`

Branch 3 is responsible for:
- Audio input handling and preprocessing.
- Audio format and sample-rate validation.
- NCAIR ASR integration, subject to confirmed API access and model support.
- Testing Yoruba, Hausa, and Igbo speech recognition.
- Investigating and validating a suitable Nigerian Pidgin ASR model.
- Preparing audio recordings and verified reference transcripts.
- Integrating a real TTS provider for supported languages.
- Measuring speech recognition and speech synthesis quality.
- Returning clear errors when a requested language or provider is unavailable.

**Important current gaps to resolve:**
- The current ASR model map contains entries for Yoruba, Hausa, Igbo, and English, but no configured Nigerian Pidgin model.
- Listing `pcm` or Nigerian Pidgin in a supported-language configuration does not prove that Pidgin ASR works.
- The current `app/tts.py` is a placeholder and returns `provider="not-configured"` with no generated audio.
- A real TTS integration must return playable audio; a success label without audio is not acceptable.

**Handoff to Branch 4:** Provide documented ASR and TTS interfaces, supported-language status, configuration requirements, and test evidence. Unsupported speech languages must fail clearly rather than silently use a placeholder.

### Branch 4 — RAG and Application Integration

**Branch:** `feature/rag-integration` *(proposed; create before development if it is not already present)*

Branch 4 connects the outputs of the other workstreams into the complete legal question-answering pipeline.

Responsibilities:
- Receive the approved legal-document dataset and metadata from Branch 1.
- Apply the document admission rules before indexing.
- Chunk legal text while preserving document IDs and section/page locators.
- Generate embeddings using the selected and documented embedding model.
- Store and retrieve chunks using ChromaDB or the team's approved vector store.
- Implement semantic retrieval and, where appropriate, keyword or hybrid retrieval.
- Apply metadata filters for jurisdiction, instrument type, legal status, version, and admission status.
- Send the user's translated question and retrieved legal passages to N-ATLaS.
- Connect the Branch 2 language pipeline.
- Connect Branch 3 speech input/output interfaces where available.
- Verify citations and evidence support before returning an answer.
- Abstain or explain a corpus coverage gap when evidence is insufficient.
- Preserve traceability from original question to transcript, translation, retrieved chunks, answer, citations, and final response.

**Handoff to Branch 5:** Provide a runnable integrated pipeline, setup/configuration instructions, fixed evaluation interface, representative test cases, logs, and stage-level timing information.

### Branch 5 — Model Evaluation, Optimisation and Deployment

**Branch:** `feature/model-evaluation-optimization-deployment`

Branch 5 is responsible for measuring and improving the integrated system. It should not claim that an unimplemented component is working.

Responsibilities:
- Document the original baseline and keep its results separate from new-system results.
- Define repeatable evaluation datasets, splits, metrics, and test procedures.
- Evaluate ASR by language using Word Error Rate (WER) and error analysis.
- Evaluate translation for meaning preservation and legal terminology.
- Evaluate retrieval using Recall@k, Precision@k, MRR, or nDCG where suitable.
- Evaluate answer grounding, completeness, citation correctness, and safe abstention.
- Evaluate TTS intelligibility, pronunciation, and language match.
- Measure end-to-end and per-stage latency, peak memory, CPU/GPU use, and model footprint.
- Run regression, integration, and failure-handling tests.
- Optimise the pipeline without weakening legal grounding or citation correctness.
- Document reproducible setup and deployment instructions.

**Architecture check:** The evaluation/integration code must use N-ATLaS for the agreed grounded answer-generation stage. Any remaining Ollama/LLaMA generation path must be removed from the default integrated route or explicitly documented as an approved comparison experiment.

---

## 5. Branch handoffs and integration order

The workstreams depend on one another. The recommended handoff sequence is:

1. **Branch 1 → Branch 4:** legal documents, cleaned text, metadata, provenance, and admission status.
2. **Branch 2 → Branch 4:** N-ATLaS loading, language validation, translation, and grounded generation interfaces.
3. **Branch 3 → Branch 4:** ASR/TTS interfaces, supported-language status, provider configuration, and speech test evidence.
4. **Branch 4 → Branch 5:** integrated, runnable RAG pipeline with logs, citations, and evaluation hooks.
5. **Branch 5 → Main:** evaluation report, optimisation results, deployment notes, and verified project status.

Branches can be developed in parallel where interfaces are agreed. Integration should happen through reviewed pull requests, not by copying unrelated branch files into `main`.

---

## 6. Evaluation metrics and evidence

The project should report results separately for each language and input mode. Include the test-set size, model/version, date, hardware, metric definition, and representative errors.

| Area | Suggested evaluation | Evidence to retain |
|---|---|---|
| Legal corpus | Source authenticity, status, completeness, extraction quality, metadata correctness | Source register, provenance, checksums, QA records, admission decisions |
| ASR | Word Error Rate (WER), language identification, legal-term recognition, noise robustness | Audio set, reference transcripts, model/version, per-language results |
| Translation | Meaning preservation, legal terminology, negation, dates, citations, readability | Parallel examples, human review, per-language error analysis |
| Retrieval | Recall@k, Precision@k, MRR, nDCG, correct source/section retrieval | Fixed queries, relevance labels, retrieved chunk IDs and rankings |
| Answer grounding | Evidence support, completeness, uncertainty, abstention | Annotated answers, retrieved evidence, error categories |
| Citation verification | Correct title, section, subsection, schedule, page, and version | Citation audit and source-to-answer trace |
| TTS | Intelligibility, pronunciation, language match, legal-name pronunciation | Audio outputs, listener review, provider/model/version |
| Performance | End-to-end and per-stage latency, peak memory, throughput | Reproducible benchmark logs and hardware/software details |
| Safety | Unsupported questions, prompt injection, privacy, high-risk routing | Test cases, outcomes, incident/error log |

Do not present baseline results as Legal-AI 2.0 results. Do not report a language as validated without language-specific test evidence.

**Speech metrics (ASR and TTS).** The speech features have their own runnable evaluation, documented in
[docs/SPEECH_EVAL.md](docs/SPEECH_EVAL.md):

- **ASR** is scored by **Word Error Rate (WER)** and **Character Error Rate (CER)** against the reference
  transcripts in `data/test_sets/manifest.csv` — run `python scripts/evaluate_asr.py` (writes
  `data/eval/asr_report.md`). Lower is better; CER is the fairer number for diacritic-heavy languages.
- **TTS** is scored by **Mean Opinion Score (MOS)** from a short human listening test — generate samples
  with `python scripts/generate_tts_samples.py`, collect 1–5 ratings, then `python scripts/score_mos.py`
  (writes `data/eval/mos_report.md`). Higher is better.

---

## 7. Repository collaboration and pull-request rules

1. Keep `main` as the shared integration branch.
2. Do not do routine feature development directly on `main`.
3. Before editing, switch to the branch assigned to the workstream.
4. Pull or merge the latest relevant `main` changes into the working branch before submitting, resolving conflicts carefully.
5. Keep commits focused and use descriptive commit messages.
6. Do not commit API keys, access tokens, passwords, private audio, or sensitive user data.
7. Do not commit large model weights or large source PDFs without team agreement. Use documented source links, checksums, or an approved storage method.
8. Include tests or reproducible evidence for new functionality.
9. Open a pull request from the feature branch into `main`.
10. Describe what changed, how it was tested, known limitations, configuration changes, and any new dependencies.
11. Request review from the relevant workstream lead.
12. Merge only after the changes have been reviewed and the required checks pass.

### Suggested pull-request checklist

- [ ] Correct feature branch selected.
- [ ] Scope and affected components described.
- [ ] No secrets or private data committed.
- [ ] Dependencies and environment variables documented.
- [ ] Tests or reproducible evidence included.
- [ ] Existing interfaces and other branches considered.
- [ ] Known limitations stated honestly.
- [ ] README or technical documentation updated where needed.
- [ ] Reviewer approval obtained before merge.

---

## 8. Setup and configuration

The integrated repository should maintain a tested Python version and pinned dependencies in a `requirements.txt`, `pyproject.toml`, or equivalent lock file.

A typical local setup is:

```bash
git clone https://github.com/Salma-Yusuf/Legal-A.I-2.0.git
cd Legal-A.I-2.0

python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install dependencies only after the project has provided and maintained its dependency file:

```bash
pip install -r requirements.txt
```

### Environment variables

Use a local `.env` file for secrets and service configuration. Commit an `.env.example` containing placeholder values only.

Depending on the selected integrations, configuration may include:

```dotenv
# Hugging Face / N-ATLaS access
HF_TOKEN=

# NCAIR ASR service (if using an authenticated service)
NCAIR_API_BASE_URL=
NCAIR_API_KEY=

# RAG / vector store
CHROMA_PERSIST_DIRECTORY=

# Optional separate Pidgin ASR service, only after validation
PIDGIN_ASR_SERVICE_URL=

# TTS service, only after a provider is selected and tested
TTS_SERVICE_URL=
```

These are configuration placeholders, not proof that the services are available. Follow the actual provider's API contract and authentication instructions. Never commit a populated `.env` file.

---

## 9. Current implementation status

The table below distinguishes existing repository work from features that still require integration or validation.

| Area | Current repository position | What is needed before it can be called complete |
|---|---|---|
| Branch 1 legal-data work | Prepared work exists in `feature/legal-data-collection`; retain its deliverables. | Branch 4 must respect the document-level verification and admission status before indexing. |
| Branch 2 N-ATLaS | `feature/multilingual` contains N-ATLaS loading, translation functions, and a multilingual pipeline that calls N-ATLaS for answer generation. | Integrate with the real RAG retrieval output; test supported languages and preserve legal citations and meaning. |
| Branch 3 ASR | `speech-pipeline/abdulateef` contains an ASR adapter and routing scaffolding. | Confirm the real NCAIR API contract, credentials, model availability, and per-language accuracy. Pidgin model configuration and validation are missing. |
| Branch 3 TTS | A TTS adapter placeholder exists. | Select and connect a real provider; return playable audio and validate voice quality by language. |
| Branch 4 RAG | A dedicated branch is not present in the current branch list. | Create the branch and implement the approved-corpus retrieval and integration pipeline. |
| Branch 5 evaluation | Research, evaluation, optimisation, and deployment materials exist. | Run reproducible tests against the integrated new system and resolve the default Ollama versus N-ATLaS generation inconsistency. |

### Existing branch names

The repository currently lists these branches:

- `main`
- `feature/legal-data-collection`
- `feature/multilingual`
- `speech-pipeline/abdulateef`
- `feature/model-evaluation-optimization-deployment`
- `demo-fast`

`feature/rag-integration` is a proposed name for Branch 4; create it from the current `main` branch if the team adopts it and it does not already exist. `demo-fast` is not a substitute for one of the five formal workstreams unless the team explicitly assigns it that role.

---

## 10. Definition of completion

The project is ready for final demonstration only when:

- The legal corpus supplied to RAG has documented admission status and source traceability.
- The RAG pipeline retrieves relevant approved provisions and preserves their locators.
- N-ATLaS performs the agreed translation and grounded answer-generation tasks.
- Answers are checked against retrieved evidence and unsupported questions are handled safely.
- Each claimed ASR language has a validated model and measured results.
- Pidgin voice input is either validated with evidence or clearly marked unavailable.
- TTS returns actual playable audio for every language claimed as supported.
- The integrated system has reproducible tests and evaluation results.
- Performance results include the hardware and configuration used.
- Setup, limitations, model versions, and deployment instructions are documented.

**A working demonstration must distinguish completed features, partially integrated features, and planned features.** Do not use mock responses, placeholder adapters, or simulated benchmark output as evidence that a real external model or service is operational.

---

## 11. Project principle

The goal is not simply to make a chatbot answer questions in Nigerian languages. The goal is to build a **traceable, multilingual Nigerian legal-information system** that retrieves relevant legal evidence, explains it clearly, preserves citations, acknowledges uncertainty, and communicates its limitations honestly.
