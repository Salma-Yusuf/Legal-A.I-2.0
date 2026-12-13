# Legal-AI 2.0
## Voice-First, Multilingual Nigerian Legal Information Assistant

Legal-AI 2.0 helps people ask everyday questions about **Nigerian law** in plain language. A question can be
**typed or spoken** in **English, Hausa or Yorùbá** (Igbo is partial), and the answer is built from **real
Nigerian legal documents**, shows the **exact Act and section** it used, and honestly says *"I'm not sure"*
when the law isn't in its library.

It is built on the open-source **[LegalAidGPT](https://github.com/lxffyhatescodes/LegalAidGPT)** baseline
(an English-only RAG legal assistant) and extends it into a multilingual, voice-capable, better-grounded
system with a usable web app.

> **Project status:** Research and demonstration build. The English answer pipeline, retrieval, citation
> checking, guardrails, instant glossary and web app run locally today. The multilingual, speech-to-text and
> text-to-speech features work when the cloud GPU service is online (see *Deployment*). It is an educational
> **legal-information** tool — **not legal advice**.

---

## Table of contents

1. [What it does](#1-what-it-does)
2. [What we built (improvements over the baseline)](#2-what-we-built-improvements-over-the-baseline)
3. [How it works (architecture)](#3-how-it-works-architecture)
4. [Quickstart — running it](#4-quickstart--running-it)
5. [Configuration & feature flags](#5-configuration--feature-flags)
6. [Deployment (laptop + cloud GPU)](#6-deployment-laptop--cloud-gpu)
7. [Evaluation](#7-evaluation)
8. [Project structure](#8-project-structure)
9. [Branches & team](#9-branches--team)
10. [Limitations & future work](#10-limitations--future-work)
11. [Deliverables & documentation](#11-deliverables--documentation)
12. [Collaboration rules](#12-collaboration-rules)
13. [References & credits](#13-references--credits)

---

## 1. What it does

- Answers Nigerian legal-information questions grounded in an **approved corpus** of real legal documents.
- Accepts **typed or spoken** questions; answers in the user's language; can **read answers aloud**.
- **Cites the law or abstains** — every grounded answer shows the Act and section; if the corpus can't
  support an answer, it says so instead of guessing.
- Covers arrest & police, employment, tenancy & land, consumer protection & lending, marriage & family,
  children's rights, and the newly added **data protection** and **insurance** areas.

**Intended use and boundaries.** Legal-AI 2.0 is an educational assistant, not a lawyer or a substitute for
professional advice. It must: avoid inventing laws, cases or citations; explain when the corpus lacks
evidence; distinguish legislation from bills/drafts/guidance; preserve section/schedule locators; route
urgent or high-risk matters to qualified help; and minimise collection of sensitive user data.

---

## 2. What we built (improvements over the baseline)

The baseline **LegalAidGPT** was English-only, text-only, with a small corpus and lighter checking. Legal-AI
2.0 adds:

- **Corpus growth** — added **9 legal documents** and **2 new areas** (data protection, insurance); the
  approved-documents register grew **24 → 33**, with provenance recorded.
- **Multilingual (Option A)** — translate question → English, run the trusted English pipeline unchanged,
  translate the answer back (via **N-ATLaS**). Legal citations stay in English so section numbers and statute
  names don't drift.
- **Offline language auto-detect** — typed questions are language-identified locally with **GlotLID**
  (fastText), so auto-detect is instant and works even when the GPU service is down. Voice still uses a
  manually selected language.
- **Voice** — speech-to-text via **NCAIR** per-language ASR models, and text-to-speech via **Meta MMS-TTS**
  (Hausa, Yorùbá, English; Igbo not available).
- **Instant glossary** — **387 legal terms** (36 hand-written + 361 extracted from the source Acts) answered
  in ~1 second, each cited back to its Act.
- **Grounding hardened** — statutory **citation validation**, **guardrails**, and **safe abstention** below a
  similarity floor.
- **Evaluation suite** — answer quality, retrieval (Recall@k / MRR / nDCG), translation (BLEU / chrF),
  ASR (WER / CER) and TTS (MOS), plus response-time and footprint measurements.
- **Web app** — a Streamlit chat UI with language pills, a mic, a "Listen" button, source cards, and an
  analytics page that stores no question text.

---

## 3. How it works (architecture)

**The core idea.** Instead of answering from model memory (which can fabricate), the system **searches a
library of real Nigerian law**, pulls the most relevant passages, and asks the model to answer **using only
those passages** — then verifies the answer against them. This is retrieval-augmented generation (RAG).

```text
Question (typed or spoken)
   │  speech → text (NCAIR ASR)         [remote GPU, when enabled]
   │  language auto-detect (GlotLID)    [local, typed questions]
   ▼
If not English → translate to English (N-ATLaS)   [remote GPU]
   ▼
Retrieve relevant passages from the approved corpus (ChromaDB + embeddings)   [local]
   ▼
Generate a grounded English answer (llama3.2:3b)   [local]
   ▼
Citation validation + guardrails  →  cite the law, or abstain / explain the gap
   ▼
If not English → translate the answer back (N-ATLaS); citations stay English
   ▼
Answer + source cards  (optional: read aloud via MMS-TTS)
```

**Important:** the **English answer is generated locally** by `llama3.2:3b` (via Ollama); **N-ATLaS is used
for translation** (and ASR), not for the main grounded generation. This is the "Option A" design — it keeps
the careful English checks (grounding, citation validation, guardrails) in force for every language.

### Component responsibilities

| Component | Role | Where it runs |
|---|---|---|
| Streamlit UI (`ui/app.py`) | Chat, language pills, mic, Listen button, source cards | Local |
| Embedding model (`nomic-embed-text`) | Turn passages & queries into vectors | Local (Ollama) |
| Vector store (**ChromaDB**, `data/index`) | Store/retrieve ~4,519 indexed law passages (~57 MB) | Local |
| Answer model (`llama3.2:3b`) | Generate the grounded English answer | Local (Ollama) |
| Citation validator + guardrails | Check evidence support; block unsafe output; abstain | Local |
| Instant glossary | ~1 s term definitions, cited to the Act | Local |
| GlotLID (fastText) | Offline language detection for typed questions | Local |
| **N-ATLaS 8B** (Awarri / NCAIR) | Translate to/from English | Remote GPU |
| **NCAIR ASR** | Speech → text per language | Remote GPU |
| **Meta MMS-TTS** | Text → speech (Hausa/Yorùbá/English) | Remote GPU |

---

## 4. Quickstart — running it

**Prerequisites**
- Python 3.11 or 3.12
- [Ollama](https://ollama.com) with the models pulled: `ollama pull llama3.2:3b` and
  `ollama pull nomic-embed-text`
- (Optional) a running N-ATLaS + MMS-TTS endpoint for multilingual/voice — see *Deployment*

**Setup & run**
```bash
git clone <this-repo> && cd Legal-A.I-2.0

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

./run.sh                            # one command: starts Ollama, builds the index if empty, launches the app
```
Then open **http://localhost:8501**.

`run.sh` makes sure Ollama is running, builds the ChromaDB index on first run
(`python ingest/build_index.py`), and launches Streamlit. English Q&A, retrieval, citations, guardrails and
the instant glossary all work **offline** (no internet / no GPU needed).

> **macOS note (Sonoma/Tahoe):** `run.sh` exports `DYLD_LIBRARY_PATH=/opt/homebrew/opt/expat/lib` so Python
> can load `libexpat`. If `pip` fails with a `platform.mac_ver()` / truststore error on macOS 26, this venv
> ships a `_mac_ver_fix` shim that repairs it; see `docs/SPEECH_EVAL.md` and the venv notes.

---

## 5. Configuration & feature flags

Secrets and service URLs live in a local **`.env`** (never committed). The multilingual and speech features
are **off by default** and switched on with feature flags:

```dotenv
# Multilingual + speech master switches (default: false)
MULTILINGUAL_ENABLED=true
ASR_ENABLED=true
TTS_ENABLED=true

# Remote GPU service (N-ATLaS translation/ASR; MMS-TTS). Set after you start it (see Deployment).
NATLAS_BASE_URL=https://<your-tunnel>.trycloudflare.com/v1
NATLAS_API_KEY=                 # if your endpoint requires auth
TTS_BASE_URL=                   # optional; falls back to NATLAS_BASE_URL
```

With the flags off, the app runs as the English-only local assistant. With them on **and** a reachable
`NATLAS_BASE_URL`, Hausa/Yorùbá text, voice input and spoken answers activate. If the endpoint is unreachable,
the app degrades gracefully to English with a notice rather than breaking.

---

## 6. Deployment (laptop + cloud GPU)

The system is split by how much compute each part needs:

- **Laptop (local):** the Streamlit app, the law library, embeddings, retrieval, the `llama3.2:3b` answer
  model, citation checking, guardrails and the glossary. Runs offline.
- **Cloud GPU (remote):** the **N-ATLaS 8B** model (translation + ASR) and **MMS-TTS** — too large for a
  laptop. We run them on a **Lightning AI GPU Studio** (T4, 4-bit quantised) exposed through a **cloudflared**
  quick tunnel, and the laptop calls them over HTTPS.

**Caveat (honest):** the cloudflared quick tunnel is **temporary** — its URL changes each restart and it
stops when the Studio sleeps. Fine for a demo; a production deployment would need a permanent endpoint. When
the tunnel restarts, update `NATLAS_BASE_URL` in `.env`.

A combined launcher that serves N-ATLaS + MMS-TTS from one process lives in `deployment/serve_all.py`.

---

## 7. Evaluation

Measured across the whole pipeline, not just the final answer. Full methodology and runnable notebooks are in
`docs/` (see *Deliverables*).

**Answer quality** (`scripts/evaluate.py`, 31-question set → `data/eval/eval_report.md`):
- **71%** overall pass · **92%** correct citation · **86%** correct safe-decline · **100%** answer structure.

**Retrieval** (`docs/Additional_Evaluations.ipynb`, real IR metrics on the search-driven questions):
- Document **Recall@5 = 0.73** · Section **Recall@5 = 0.60** · **MRR = 0.56** · **nDCG@5 = 0.57**.

**Translation** (`multilingual/evaluation/`, BLEU / chrF): En→Hausa 35.6 / 61.3 · En→Igbo 37.8 / 55.2 ·
En→Yorùbá 31.1 / 37.8.

**Response time** (measured): instant glossary **< 0.1 s** · retrieval **~4 s** · full AI answer **~47 s** ·
voice transcription **~8 s/clip**. **Footprint:** 4,519 passages · 57 MB index · runs on a laptop CPU.

**Speech (ASR WER/CER, TTS MOS).** The scoring harnesses are built (`scripts/evaluate_asr.py`,
`scripts/score_mos.py`; notebooks `docs/ASR_Evaluation.ipynb`, `docs/TTS_Evaluation.ipynb`). A trustworthy ASR
number needs the test audio re-labelled with matching reference transcripts (the pilot labels are
placeholders), and TTS **MOS** needs a short human listening panel — both can also be bootstrapped by a
TTS↔ASR round-trip when the GPU endpoint is live. See `docs/SPEECH_EVAL.md`.

> Honest reporting: answer quality, retrieval and response time are measured now; the two speech scores need
> one additional step each (corrected labels / a listening panel). Do not present baseline numbers as
> Legal-AI 2.0 numbers, and do not report a language as validated without language-specific evidence.

---

## 8. Project structure

```text
assistant/        the English RAG engine + multilingual/speech clients
  pipeline.py        orchestrates: glossary → retrieve → generate → validate → guard
  retrieval is in retrieval/ ; generation via llm.py (Ollama llama3.2:3b)
  glossary.py        instant term answers (387 terms, Act-cited)
  citation_validator.py, guardrails.py, guidance_*.py   grounding & safety
  translate.py       N-ATLaS translation client (Option A)
  language_detect.py offline GlotLID language detection (typed questions)
  asr.py, tts.py     speech-to-text / text-to-speech clients
  config.py          settings + feature flags (.env loader)
retrieval/        ChromaDB search + embeddings
ingest/           build_index.py — builds the vector index from the register
ui/               Streamlit app (app.py) + styles
data/             source_register.csv, clean/ text, index/ (ChromaDB),
                  legal_glossary.json, eval/ , test_sets/ (audio)
scripts/          evaluate.py, evaluate_asr.py, generate_tts_samples.py, score_mos.py, benchmarks …
multilingual/     Team-3 standalone pipeline + translation evaluation (BLEU/chrF)
deployment/       serve_all.py (N-ATLaS + MMS-TTS launcher) and integration scripts
app/              standalone FastAPI speech-service scaffold
docs/             guides, evaluation notebooks, slides (see Deliverables)
tests/            pytest unit tests (guardrails, citations, guidance)
run.sh            one-command launcher
```

---

## 9. Branches & team

Five parallel workstreams, integrated through reviewed pull requests into `main`.

| # | Branch / workstream | Team members |
|---|---|---|
| 1 | Legal Data Collection & Database Development | Salma-Yusuf Yusuf |
| 2 | Data Preprocessing & Multilingual Speech Processing | Abdulateef Ahmed · Akachukwu Onodingene |
| 3 | Multilingual NLP & Translation | Daniel Idemudia · Faith Aduloju |
| 4 | RAG, Embeddings & AI Model Integration | Muhammad Usman · Victor |
| 5 | Model Evaluation, Optimisation & Deployment | Abubakar Saidu · Salma-Yusuf Yusuf |

Branch names in the repository include `feature/legal-data-collection`, `feature/multilingual`,
`speech-pipeline/abdulateef`, `feature/model-evaluation-optimization-deployment`, and the integration work on
`main` / `demo-fast`.

---

## 10. Limitations & future work

**Limitations (and why):**
- Answers can be slow (up to ~2 min) and sometimes over-cautious — the answer model is a **small local model**
  and the guardrails are strict.
- **Yorùbá is weaker than Hausa; Igbo is unreliable** — the translation model saw far more Hausa, and there is
  no solid open **Igbo TTS** model (Igbo speech is intentionally disabled).
- **Multilingual & voice need the cloud GPU on** — those models are too large for a laptop; the cloudflared
  tunnel is temporary.
- **Retrieval is weaker on family / consumer** questions, and some evaluation labels are approximate.
- **ASR & TTS numbers** still need a human step (corrected transcripts / a listening panel).
- **Nigerian Pidgin** is not implemented (no configured Pidgin ASR/translation).

**Future work:** permanent always-on deployment; speaker-corrected ASR labels + a TTS listening panel;
retrieval tuning for weak areas; end-to-end multilingual evaluation; an adversarial safety red-team; and a
legal review of answer content before any real-world use.

---

## 11. Deliverables & documentation

- **Presentation guide** — plain-English write-up: [docs/PRESENTATION_GUIDE.md](docs/PRESENTATION_GUIDE.md) ·
  [PDF](docs/PRESENTATION_GUIDE.pdf)
- **Slides** — [docs/Legal-AI_2.0_Slides.pptx](docs/Legal-AI_2.0_Slides.pptx) ·
  [PDF](docs/Legal-AI_2.0_Slides.pdf)
- **RAG engine guide** — [docs/RAG_README.md](docs/RAG_README.md)
- **Speech evaluation** — [docs/SPEECH_EVAL.md](docs/SPEECH_EVAL.md)
- **Evaluation notebooks** — [ASR (WER/CER)](docs/ASR_Evaluation.ipynb) ·
  [TTS (MOS)](docs/TTS_Evaluation.ipynb) ·
  [Retrieval / safety / footprint](docs/Additional_Evaluations.ipynb)

---

## 12. Collaboration rules

1. Keep `main` as the shared integration branch; don't do routine development directly on it.
2. Work on the branch for your workstream; pull the latest `main` before submitting and resolve conflicts
   carefully.
3. Never commit API keys, tokens, passwords, private audio, or sensitive user data (`.env` is git-ignored).
4. Don't commit large model weights or large source PDFs without agreement — use source links/checksums.
5. Include tests or reproducible evidence for new functionality; state known limitations honestly.
6. Open a pull request into `main`, describe what changed and how it was tested, and get review before merge.
7. Do not present mock responses, placeholder adapters, or simulated output as evidence that a real model or
   service works.

---

## 13. References & credits

- **LegalAidGPT** — baseline project and the source of much of our code:
  https://github.com/lxffyhatescodes/LegalAidGPT
- **N-ATLaS** multilingual model — Awarri / NCAIR (*"Powered by Awarri"*, per its licence).
- **NCAIR** speech-recognition models (Yorùbá / Hausa / Igbo / Nigerian-accented English).
- **Meta MMS-TTS** (text-to-speech); **GlotLID** (cis-lmu) language identification.
- **ChromaDB** (vector store); **Ollama** with `llama3.2:3b` (answer model) and `nomic-embed-text`
  (embeddings); **Streamlit** (web app).

> **Disclaimer:** Legal-AI 2.0 provides general legal *information*, not legal *advice*. It is a research /
> demonstration build and is not a substitute for a qualified lawyer.
