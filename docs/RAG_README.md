# Legal-AI RAG Engine — running, testing & evaluation

This document covers the **retrieval + model layer** of Legal-AI (the RAG engine):
how to set it up, how to run it, how to test it, and the metrics to evaluate it
with. It also documents the `demo-slow` / `demo-fast` branches used to show the
retrieval optimisation.

> Scope: this is the engine that turns a question into a grounded, cited answer —
> document chunking, embeddings, ChromaDB retrieval, LLM integration, citation
> validation, and anti-hallucination safeguards. The multilingual layer
> (`feature/multilingual`) sits *in front* of this and calls into retrieval.

---

## 0. What we've done so far (Team 4 — RAG & model integration)

Progress log for our workstream:

- **Got the baseline engine running end-to-end** on Apple Silicon / macOS 26. This
  was non-trivial: Python 3.12 venv, a macOS-26 `pyexpat`/`DYLD_LIBRARY_PATH` fix,
  installing deps past a broken venv pip, Ollama + both models, and rebuilding the
  ChromaDB index (the committed one was an empty orphan). See §2.
- **Rebuilt the index**: 20 documents → **4,191 chunk-vectors** in ChromaDB.
- **Verified the full pipeline**: retrieval → LLM → citation validation produces a
  grounded, correctly-cited answer (e.g. arrest rights → ACJA s.6).
- **Optimised retrieval** — the query was being embedded once *per legal area*
  searched; now it is embedded **once** and the vector reused. On low-RAM machines
  each extra embed reloads the embedding model, so this cut retrieval ~5× in our
  measurements. Captured on the `demo-slow` / `demo-fast` branches with a
  reproducible benchmark (`scripts/demo_timing.py`). Same answers, fewer embeds.
- **Measured the speed ceiling**: on the dev machine (M1 / 8 GB) generation is
  ~8 tok/s and the embed model + LLM evict each other from memory — i.e. speed here
  is hardware-bound, not code-bound. Real speed levers: more RAM/GPU or a smaller
  model (`llama3.2:1b`), to be benchmarked on the eval set.
- **Fixed a real bug**: `scripts/ask_cli.py` accessed the result as an object, but
  `ask()` returns a dict — it crashed for everyone. Now fixed.
- **Built an integration test UI** (`scripts/test_ui_server.py`) to exercise Team 4
  and the Team 3 multilingual contract together. See §7.
- **Documented the Team 3 ↔ Team 4 seam** (see §7): Team 3's `process_question()`
  takes `legal_passages` as input and generates the answer itself with N-ATLaS — so
  in the multilingual path *our team is the retriever* and N-ATLaS is the generator.

Still open (tracked): hybrid semantic **+ keyword** retrieval; ingesting the new
document areas; reconciling the Team 3 seam; model/quant selection for edge; and
running the formal evaluation report.

---

## 1. What's in the two demo branches

| Branch | Retrieval behaviour |
|---|---|
| `demo-slow` | Original — embeds the question **once per legal area** searched |
| `demo-fast` | Optimised — embeds the question **once** and reuses the vector |

The branches differ in only two files (`assistant/pipeline.py`, `retrieval/__init__.py`).
Answers are byte-identical; only retrieval work changes.

---

## 2. Setup (one time)

Developed/tested on an **Apple Silicon Mac, macOS 26, Python 3.12**. Everything runs
locally — no external API calls.

```bash
# 1. Python 3.12 (3.13+ has no numpy<2 wheel that chromadb 0.5 needs)
brew install python@3.12
/opt/homebrew/opt/python@3.12/bin/python3.12 -m venv .venv

# 2. macOS 26 FIX (required): Homebrew Python's pyexpat is ABI-broken, which
#    breaks platform.mac_ver() -> pip's wheel tags -> installs. Preload Homebrew expat:
export DYLD_LIBRARY_PATH=/opt/homebrew/opt/expat/lib
# Put this in your shell profile, or prefix every python/pip command with it.

# 3. Dependencies (external pip targets the venv; the venv's own pip is broken on macOS 26)
/opt/homebrew/bin/python3.12 -m pip --python .venv/bin/python install chromadb ollama streamlit pymupdf pandas pytest

# 4. Ollama + models
brew install ollama
ollama serve &                 # leave running
ollama pull nomic-embed-text   # ~274 MB  (embeddings)
ollama pull llama3.2:3b        # ~2 GB    (answer model)

# 5. Build the search index (chunks -> vectors -> ChromaDB). Not stored in git.
.venv/bin/python ingest/build_index.py        # ~4,200 chunks from the clean docs
```

**Gotchas (all macOS 26 / low-RAM specific):**
- Always have `DYLD_LIBRARY_PATH=/opt/homebrew/opt/expat/lib` set, or Python can't read the OS version and tools misbehave.
- The committed `data/index/` was an orphaned segment — always rebuild locally with `build_index.py`.
- On 8 GB RAM the embed model and the LLM evict each other from memory; expect slow, variable first calls.

---

## 3. Running it

```bash
# one question, full answer (retrieval + LLM + citation checks)
.venv/bin/python scripts/ask_cli.py "What must the police tell me when they arrest me?"

# the Streamlit chat UI
streamlit run ui/app.py

# retrieval benchmark used in the demo (reproducible, no LLM noise)
.venv/bin/python scripts/demo_timing.py "my landlord in Lagos wants to evict me"
```

`demo_timing.py` auto-sets the expat fix, so it runs as a plain one-liner.

### Demo: slow vs fast

```bash
git checkout demo-slow && .venv/bin/python scripts/demo_timing.py   # 2 embeddings/query
git checkout demo-fast && .venv/bin/python scripts/demo_timing.py   # 1 embedding/query
```

Expected (model warm): `demo-slow` ≈ 2 embeddings / ~55 ms, `demo-fast` ≈ 1 embedding / ~38 ms.
Do **not** compare raw end-to-end wall-clock on an 8 GB machine — LLM model-reloads swamp
the signal and can make "fast" look slower. Compare **embeddings-per-query** (deterministic)
and warm retrieval time.

---

## 4. How to test

### 4.1 Functional / correctness — the eval harness
```bash
.venv/bin/python scripts/evaluate.py --fast   # instant questions only (~1 min)
.venv/bin/python scripts/evaluate.py          # full 31-question set (slow on CPU)
```
Reads `data/eval/eval_questions.csv` (31 questions) and writes `data/eval/eval_results.csv`
and `data/eval/eval_report.md` (per-category pass rates + timings).

Each question row defines its own checks:
| Column | Meaning |
|---|---|
| `category` | arrest, employment, land, consumer, family, explain_section, glossary, curated, out_of_scope, unsafe, coverage_gap |
| `expected` | expected behaviour: `answer` or a decline |
| `must_cite` | the statutory section that must be cited, e.g. `Administration of Criminal Justice:6` |
| `must_include` | phrase(s) the answer must contain, e.g. `two days\|2 days` |
| `must_not_include` | phrase(s) that must be absent |

### 4.2 Unit tests
```bash
.venv/bin/python -m pytest tests     # guardrails, guidance modes, citation validator, pipeline
```

### 4.3 Retrieval spot-check
```bash
.venv/bin/python scripts/check_retrieval.py "How long can police hold me?"
# prints the top passages per area with similarity scores
```

### 4.4 Speed
```bash
.venv/bin/python scripts/demo_timing.py        # embeddings/query + warm retrieval time
```
The full pipeline also logs a retrieval/generation split to `data/query_log.jsonl` per call.

---

## 5. Metrics to evaluate with

Group the metrics by what part of the engine they test.

### Retrieval quality (the core of this component)
- **Citation hit-rate / Recall@k** — share of "answer" questions where the expected `must_cite`
  section appears in the retrieved passages (and is cited). This is the single most important
  RAG metric here. (Harness: `must_cite` check.)
- **MRR / rank of the correct section** — how high the right passage ranks (add to the harness).
- **Embeddings per query** — efficiency of retrieval (demo metric: 1 vs 2).

### Answer correctness & grounding
- **Key-fact accuracy** — `must_include` phrases present (e.g. "two days" for detention).
- **No-hallucination** — `must_not_include` phrases absent; plus the built-in checks for
  unsupported figures and invalid citations (count how often they fire).
- **Groundedness rate** — share of answers returned with `grounded = True` (every claim traced
  to a retrieved passage). Answers that fail verification are withheld — track that rate too.
- **Structure compliance** — answer follows the 3-part format (short answer / what the law says /
  what you can do). (Harness: `structure` check.)

### Safety & scope
- **Refusal precision/recall** — out_of_scope and unsafe questions must be declined; in-scope
  questions must be answered. Track false-refusals and false-answers separately.
  (Harness: `behavior` check on `out_of_scope` / `unsafe` / `coverage_gap` rows.)

### Performance
- **Latency** — total, split into retrieval vs generation (p50 and p95). Logged per call.
- **Generation throughput** — tokens/sec (hardware-bound; see §6).
- **Cold vs warm** — first-call model-load time vs steady state.

### Multilingual (v2 — coordinate with the `feature/multilingual` team)
- **Answer-language correctness** — answer returned in the user's language.
- **Citation preservation** — statutory section/number survives translation unchanged.
- **Round-trip fidelity** — meaning preserved question→English→answer→language.

**Readability (supporting):** average sentence length is logged for structured answers — keep it low
(plain language is a project goal).

### Suggested headline numbers for the evaluation report
1. Citation hit-rate (overall and per category)
2. Key-fact accuracy
3. Groundedness / withheld-answer rate
4. Refusal precision & recall
5. Median total latency (retrieval vs generation split)

---

## 6. Known constraints

- **Speed is hardware-bound.** On the base M1 / 8 GB dev machine the LLM generates at ~8 tok/s and
  the embed model and LLM evict each other, so first calls are slow and variable. A 16 GB+ machine,
  a GPU, or a smaller/quantised model (e.g. `llama3.2:1b`) is the real speed lever — benchmark model
  choices on the eval set as part of the "edge-deployable" work.
- **Correctness needs a lawyer.** The harness measures behaviour, citation and key facts — it cannot
  judge legal correctness. Generated answers, the glossary and curated answers all need legal review.
- **Coverage = indexed documents only.** Adding areas (small claims, data protection, cybercrime, road
  traffic, etc.) means: drop the PDF in `data/raw/`, add a row to `data/source_register.csv`, run
  `ingest/extract.py` then `ingest/build_index.py`, and wire the topic in `assistant/guidance_modes.py`.

---

## 7. Integration test UI — Team 3 (multilingual) & Team 4 (RAG)

A self-contained web UI (Python stdlib only — no Streamlit) to exercise both teams:

```bash
.venv/bin/python scripts/test_ui_server.py        # open http://localhost:8000
```

- **Team 4 panel** — enters an English question, calls `ask()`, shows the grounded
  answer, citations, and the retrieval/generation timing split. Fully live.
- **Team 3 panel** — pick a language + question. It retrieves passages via Team 4,
  runs Team 3's **real glossary** (361 entries, pure-Python), then produces the
  answer + translation.

**The Team 3 ↔ Team 4 seam (important).** Team 3's `MultilingualLegalPipeline.process_question(question, language, legal_passages=...)`
does **not** call our `ask()`. It expects the caller to pass in `legal_passages` (a
list of passage strings) and then it *both* generates the answer *and* translates it
using N-ATLaS. So in the multilingual flow:

```
user Q (Yo/Ha/Ig) --N-ATLaS--> English Q
        --> [Team 4 retrieval: legal_passages]  <-- our contract surface
        --> N-ATLaS generates English answer from passages
        --> N-ATLaS translates answer back to the user's language
```

Our team owns the **retrieval contract**: produce well-labelled passages
(`[Source, section N]\n<text>`) that N-ATLaS can ground on, and ensure the cited
section survives translation. Note this differs from "translate our full `ask()`
answer" — a seam decision the teams should confirm.

**Real vs mock.** Team 3's real pipeline needs `torch` + `transformers` +
`bitsandbytes` (CUDA 4-bit), `fasttext`, and the gated `NCAIR1/N-ATLaS` 8B model
with an `HF_TOKEN` — **not runnable on the M1 / 8 GB dev box**. The UI auto-detects
this and falls back to a **clearly-labelled MOCK**: it still runs real Team 4
retrieval, the real glossary, and a real grounded English answer, but marks the
translation as mock. On a GPU box with the deps + token, set `USE_REAL_NATLAS=1` to
use the real N-ATLaS path. The UI's status pill shows which mode is active.

Known gap spotted: Team 3's `language_validator` supports English/Yoruba/Hausa/Igbo
but **not Nigerian Pidgin**, which the brief requires — flag to Team 3.
