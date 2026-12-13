# Legal-AI 2.0 — Presentation & Documentation Guide

**Voice-first, multilingual Nigerian legal-information assistant.**
A person asks a legal question — by text or voice, in **English, Hausa, Yorùbá or Igbo** — and gets a
plain-language answer grounded in actual Nigerian statutes, with citations to the exact Act and section.

This guide documents **what each team (branch) built, how it works, its current status, and how the
pieces fit together** — so every group can speak to their part and to the whole.

---

## 1. The 30-second pitch

> The original *LegalAidGPT* answered English legal questions from a small corpus.
> **Legal-AI 2.0** rebuilds it into a **voice-first, multilingual, grounded** assistant for Nigeria:
> a larger verified legal corpus, retrieval-augmented answers that always cite their source and
> safely refuse when unsure, Nigerian-language translation (N-ATLaS), speech-to-text (NCAIR ASR),
> and text-to-speech (MMS-TTS) — all behind one chat interface.

## 2. System architecture (how a question flows)

```
                           ┌──────────────── UI (Streamlit) ────────────────┐
  speak ──► 🎤 mic ─┐      │  language pills · text box · mic · Listen       │
                    │      └───────────────────────┬─────────────────────────┘
  type ────────────┤                               │ ask_in_language(q, language)
                    ▼                               ▼
         ASR (NCAIR Whisper)              ┌── MULTILINGUAL SHELL (Option A) ──┐
         speech → text                    │ 1. translate question → English   │  ◄─ N-ATLaS (Lightning)
                                          │ 2. run the ENGLISH RAG pipeline    │
                                          │ 3. translate answer → user language│
                                          └───────────────┬────────────────────┘
                                                          ▼
                       ┌───────────── ENGLISH RAG ENGINE (the core) ─────────────┐
                       │ scope gate → retrieve (Chroma + embeddings) → draft      │
                       │ (local LLM) → citation check → safe answer or abstain    │
                       └───────────────────────┬──────────────────────────────────┘
                                               ▼
                               grounded answer + source cards
                                       │
                           🔊 Listen ──► TTS (MMS-TTS) → audio
```

The **English RAG engine is the hub**; multilingual and voice are shells around it, so every safety
check and citation runs once, in English, where they were built and tested.

---

## 3. Team-by-team documentation

> Branch numbering follows the project workstreams. Each section: **what they owned → what they built →
> how it works → status → integration → talking points.**

### Branch 1 — Legal Data Collection & Corpus
**Branch:** `feature/legal-data-collection` · **Leads:** Joseph, Softmahmud (+ data team)

- **Owned:** Sourcing, cleaning, categorising, and verifying the legal documents the system is allowed to cite.
- **Built:**
  - A **cleaned corpus** of ~30 Nigerian legal texts in [data/clean/](../data/clean/) — Constitution 1999 (+ 5th Alteration),
    ACJA 2015, Labour Act, Child Rights Act, FCCPA 2018, Matrimonial Causes Act, Land Use Act, Legal Aid Act,
    consumer/lending regulations, and more.
  - A **source register** ([data/source_register.csv](../data/source_register.csv)) — one row per document with
    `doc_id, title, problem_area, doc_type, status, source_url, canonical` — this is the **admission gate**: the
    indexer only ingests documents listed here.
  - **Provenance & QA trail** ([docs/data-provenance/](../data-provenance/)) — source registers, OCR correction
    assets, schedule transcriptions, SHA-256 manifests, and verification reports proving where each text came from.
- **How it works:** documents are categorised into **problem areas** (arrest, tenant, land, consumer, marriage,
  employment, legal_assistance, data_protection, insurance, all_areas). The retriever filters by these areas.
- **Status:** ✅ Working corpus (**4,519 indexed chunks**). ⚠️ Some source-authenticity / schedule-verification
  gates remain open — *not production-certified*, but demo-ready.
- **Documents added this cycle (9 new legal texts):**
  1. Constitution of Nigeria (Fifth Alteration) 2023 — Schedules
  2. Labour Act (Cap L1) — Schedule
  3. Employees' Compensation Act 2010 — Schedules
  4. Marriage Act (Cap M6) — Schedules
  5. Legal Aid Act 2011 — Schedules
  6. Police Act 2020 — Schedules
  7. Nigeria Data Protection Act 2023 — Schedule
  8. NDP General Application and Implementation Directive 2025 — Schedules
  9. Nigerian Insurance Industry Reform Act 2025 — Schedules
- **Source register update:** grew from **24 → 33 entries** (the nine documents above). Documents 7–9 introduced
  two **new problem areas** — **Data protection** and **Insurance** — wired end-to-end through the system
  (register → retrieval filter → classifier → UI topic picker).
- **Talking points:** "Grounded" only means something if the corpus is trustworthy — hence the provenance trail
  and the register-driven admission gate. We never let the model answer from documents that aren't admitted.

### Branch 4 — RAG Engine & Application (the core)
**Branch:** integrated via `demo-fast` · **Leads:** Joseph (pipeline), sirmeking + Joseph (UI), vic-3 (integration)

- **Owned:** The retrieval-augmented pipeline and the chat application — the part that actually answers.
- **Built** ([assistant/](../assistant/), [retrieval/](../retrieval/), [ui/](../ui/)):
  - **Retrieval** — documents are chunked, embedded with **`nomic-embed-text`** (via Ollama) and stored in
    **ChromaDB** (cosine). A question is embedded once and searched, filtered by problem area.
  - **Grounded generation** — a **local LLM (`llama3.2:3b` via Ollama)** drafts the answer *only* from the
    retrieved passages, following a structured prompt (short answer → what the law says → what you can do).
  - **Answer verification** — a **citation validator** checks the answer's claims map to cited passages;
    **guardrails** block outcome predictions ("you will win"), personal-data echoes, and prompt injection; a
    **similarity floor** (0.62) makes it **abstain** when nothing relevant is found.
  - **Instant paths** — a **glossary** (~36 legal terms, no model) and **curated answers** for a few high-stakes
    questions return in ~1 s.
  - **The chat UI** — Streamlit app (sidebar, chat, source cards, suggestion cards), the "Explain a document"
    page, and the "Analytics" page.
- **How it works:** `assistant/pipeline.py::ask()` is the single entry point — scope gate → retrieve → draft →
  verify → return a grounded answer **or** a safe refusal, always with source cards.
- **Status:** ✅ **Fully working** — this is what the live demo runs on.
- **Talking points:** The design principle is *"cite or abstain."* Every answer shows its sources; when the law
  isn't there, it says so instead of guessing. Speed was optimised by embedding each query once and reusing it.

### Branch 2 — Multilingual / N-ATLaS Translation
**Branch:** `feature/multilingual` · **Leads:** adugbemi, Salma-Yusuf (+ language team)

- **Owned:** Letting people ask in Hausa / Yorùbá / Igbo and get answers back in their language.
- **Built** ([multilingual/](../multilingual/)): N-ATLaS model loading, `translate_to_english` /
  `translate_from_english`, a **language validator** (GlotLID fasttext), a legal **glossary** for consistent
  term translation, and a standalone multilingual pipeline — plus a translation-quality **evaluation notebook**.
- **How it works (integrated design — "Option A"):** rather than let N-ATLaS answer directly (which would bypass
  all the safety checks), the app **translates the question to English → runs the English RAG engine unchanged →
  translates the answer back**, keeping citations in English. See
  [assistant/multilingual_wrapper.py](../assistant/multilingual_wrapper.py).
- **How N-ATLaS runs:** N-ATLaS is an **8B model needing a GPU**, so it runs as a **remote service on Lightning AI**
  (exposed via a Cloudflare tunnel) and the app calls it over an **OpenAI-compatible HTTP endpoint**
  ([assistant/translate.py](../assistant/translate.py)). The app's Mac never loads the model.
- **Status:** ✅ **Working** — verified end-to-end: Hausa/Yorùbá questions → grounded answers in that language,
  with the mandatory **"Powered by Awarri"** attribution. Text **auto-detect** works (via N-ATLaS). ⚠️ N-ATLaS's
  **Yorùbá** translations are weaker than Hausa (noted in the model's own card); Igbo auto-detect is unreliable.
- **Talking points:** The clever bit is *not* translating the law — we translate the **question in** and the
  **answer out**, so grounding, citations, and refusals all still work. N-ATLaS is a sovereign Nigerian model.

### Branch 3 — Speech Processing (ASR + TTS)
**Branch:** `speech-pipeline/abdulateef` · **Lead:** Lateef Omohagbon (Abdulateef)

- **Owned:** Speaking to the assistant and hearing it speak back.
- **Built** ([app/](../app/)): a standalone FastAPI speech service with `POST /transcribe` and `POST /synthesize`,
  and an **ASR router** that sends **Pidgin → a local model**, **Yorùbá/Hausa/Igbo → NCAIR Whisper**, with an echo
  fallback. (TTS in this service was a placeholder awaiting a real provider.)
- **How it works (integrated):**
  - **ASR (speech → text):** the UI mic records audio and sends it to **NCAIR's per-language Whisper models**
    (`/v1/audio/transcriptions`); the chosen language picks the model ([assistant/asr.py](../assistant/asr.py)).
  - **TTS (text → speech):** the **Listen** button sends the answer to **Meta MMS-TTS** (Hausa / Yorùbá / English)
    at `/v1/audio/speech` and plays the audio ([assistant/tts.py](../assistant/tts.py),
    [deployment/serve_all.py](../deployment/serve_all.py)).
- **Status:** ✅ ASR working (verified on Hausa audio). 🟡 TTS wired and ready, pending the GPU service being live.
  ⚠️ **Igbo TTS is unavailable** (no reliable open model) — the app returns a clear "not available" message.
- **Talking points:** Nigerian speech is per-language — there's no single model — so the system **routes by
  language**. Voice makes the tool reachable for low-literacy users, the core accessibility goal.

### Branch 5 — Evaluation, Optimisation & Deployment
**Branch:** `feature/model-evaluation-optimization-deployment` · (research & eval team)

- **Owned:** Proving how good the system is, and how to run it.
- **Built:** an **evaluation harness** ([scripts/evaluate.py](../scripts/evaluate.py)) over a 31-question test set;
  a **retrieval benchmark** ([scripts/demo_timing.py](../scripts/demo_timing.py)); a research package
  ([docs/research/](../research/)) — previous-work review, comparative analysis, limitations, metrics; and
  deployment/integration guidance.
- **Measured results** (baseline run, `llama3.2:3b`, 31 questions — see [data/eval/eval_report.md](../../data/eval/eval_report.md)):

  | Metric | Result |
  |---|---|
  | Overall pass rate | **71%** (22/31) |
  | Correct source cited (when expected) | **92%** |
  | Correctly declined / redirected | **86%** |
  | Wrongly refused (should have answered) | **25%** |
  | Answer structure followed | **100%** |
  | Avg latency (model answers) | **~47 s** |

- **Status:** 🟡 Framework ready; fresh whole-system numbers (post-integration, incl. multilingual/voice) still to
  be run and recorded.
- **Talking points:** The checks are automatic (right behaviour, right source, banned phrases) — they **can't**
  judge whether the law is explained correctly; that needs human review. Treat the rates as a snapshot.

### Integration & Infrastructure (this cycle)
**Lead:** vic-3

- Merged all six branches into `main` (the "full picture").
- Stood up **N-ATLaS on Lightning AI** + Cloudflare tunnel; wired **translation, ASR, and MMS-TTS** behind feature
  flags (`MULTILINGUAL_ENABLED`, `ASR_ENABLED`, `TTS_ENABLED`) so the English core always runs even when services
  are down.
- **UI redesign** — professional palette, serif headings, language **pills**, in-bar **mic + send**, per-answer
  **source-match confidence**, and a **Listen** button.
- Fixed the Analytics page; added schedules + data-protection/insurance areas; added text **auto-detect**.

---

## 4. Deployment & infrastructure (how it's hosted)

The system is split in two, by **what needs a GPU**:

**A. Local — the English core (runs on a laptop)**
The **Streamlit app**, **Ollama** (`llama3.2:3b` + `nomic-embed-text`), and **ChromaDB** all run locally. So
**English Q&A, retrieval, citations, guardrails and the glossary work fully offline** — no cloud, no API keys.

**B. Remote GPU service — the Nigerian-language models**
N-ATLaS (8B translation), NCAIR Whisper (ASR) and MMS-TTS are **too large for a laptop**, so they run on a
**Lightning AI GPU Studio (NVIDIA T4, 16 GB)** as one FastAPI service exposing OpenAI-compatible endpoints:

| Endpoint | Model | Used for |
|---|---|---|
| `/v1/chat/completions` | N-ATLaS 8B (Awarri / NCAIR) | translation (question in / answer out) |
| `/v1/audio/transcriptions` | NCAIR Whisper (per language) | speech → text (ASR) |
| `/v1/audio/speech` | Meta MMS-TTS (VITS) | text → speech (TTS) |

```
  Laptop (local)                        Lightning GPU Studio (T4)
  ┌──────────────────────┐   HTTPS      ┌───────────────────────────────┐
  │ Streamlit UI         │  tunnel      │ serve_all.py (FastAPI)        │
  │ Ollama (3B + embed)  │ ───────────► │  /v1/chat/completions N-ATLaS │
  │ ChromaDB (corpus)    │ ◄─────────── │  /v1/audio/transcriptions ASR │
  │  = English RAG core   │  cloudflared │  /v1/audio/speech  MMS-TTS    │
  └──────────────────────┘              └───────────────────────────────┘
```

- The service is exposed to the internet with a **Cloudflare quick tunnel** (`cloudflared`) → a public HTTPS URL.
  The app calls it over HTTP; the URL lives in a gitignored `.env` (`NATLAS_BASE_URL`), and three **feature flags**
  (`MULTILINGUAL_ENABLED`, `ASR_ENABLED`, `TTS_ENABLED`) switch each capability — so the English core keeps working
  even when the GPU service is down.
- **One tunnel serves everything** — chat, ASR and TTS share the same URL (via [deployment/serve_all.py](../deployment/serve_all.py)).

**Key deployment decisions (worth saying out loud):**
- **Why a remote GPU, not local?** N-ATLaS is 8B with CUDA-only 4-bit quantisation — it can't run on an
  Apple-Silicon laptop. Hosting it on a GPU and calling over HTTP keeps the laptop a thin client.
- **TTS is MMS-TTS, not Chatterbox.** Chatterbox-Hausa pins `transformers==5.2.0`, which conflicts with N-ATLaS's
  `4.57`, and a Lightning Studio allows only **one** environment — so they can't coexist. **Meta MMS-TTS** is built
  into `transformers`, shares N-ATLaS's environment, and runs in the **same process/port/tunnel**.

**Honest caveat:** the Cloudflare **quick tunnel is temporary** — the URL changes on restart and dies when the
Studio sleeps. Great for a demo, **not production**. A production build would use a named tunnel or a managed
endpoint (Lightning deployment / HF Inference Endpoint / Modal). The single T4's memory is the main constraint.

## 5. Current status at a glance

| Capability | Status |
|---|---|
| English grounded RAG + citations + safe abstention | ✅ Working (live demo) |
| Expanded, verified legal corpus (now incl. data-protection, insurance) | ✅ Working |
| Multilingual **text** Q&A (Hausa / Yorùbá) | ✅ Working (needs N-ATLaS service up) |
| Language **auto-detect** (typed) | ✅ Working |
| Speech-to-text (ASR) | ✅ Working (NCAIR Whisper) |
| Text-to-speech (Hausa / Yorùbá / English) | 🟡 Wired, pending GPU service |
| Igbo translation / TTS | ⚠️ Partial / unavailable (model quality) |
| Fresh whole-system evaluation numbers | 🟡 To be run |
| Production deployment | ❌ Not certified |

## 6. Demo script (suggested 5-minute flow)

1. **English, grounded** — ask *"What must police tell me when they arrest me?"* → show the structured answer and
   the **source card** (ACJA 2015, s.6). Point out the **confidence** badge.
2. **Safe refusal** — ask something off-topic (*"best jollof recipe?"*) → it declines. Then an uncovered legal area
   → *"I could not find this in the available legal documents."* (cite-or-abstain).
3. **Instant glossary** — type *"what does bail mean?"* → ~1 s answer, no model.
4. **Multilingual** — pick **Hausa**, ask *"Menene dalilan kashe aure a Najeriya?"* → grounded answer **in Hausa**
   with citations + "Powered by Awarri".
5. **Voice** (if services up) — speak a Hausa question (ASR) and press **Listen** on the answer (TTS).
6. **Analytics page** — show usage/timing charts (no question text stored — privacy by design).

## 7. Honest limitations (say these — they build trust)

- **Small local model** (3B) → ~40–120 s answers on a laptop, and it sometimes **over-refuses** (25% wrong-refusal).
- **N-ATLaS Yorùbá** is weaker than Hausa; **Igbo** translation/TTS is unreliable.
- Voice/multilingual depend on a **GPU-hosted service** (currently a temporary Cloudflare tunnel, not production).
- Automatic eval **can't verify legal correctness** — human legal review is still required.
- **Not production-certified**; this is a research/demo build.

## 8. Credits

| Area | Contributors |
|---|---|
| Legal data & corpus (Branch 1) | Joseph, Softmahmud, data team |
| RAG engine & pipeline (Branch 4) | Joseph, vic-3 |
| Chat UI (Branch 4) | Joseph, sirmeking |
| Multilingual / N-ATLaS (Branch 2) | adugbemi, Salma-Yusuf |
| Speech ASR/TTS (Branch 3) | Lateef Omohagbon (Abdulateef) |
| Evaluation, optimisation, deployment (Branch 5) | research & eval team |
| Integration & infrastructure | vic-3 |

*Built on open-source work: Ollama, Llama 3.2, `nomic-embed-text`, ChromaDB, Streamlit, Meta MMS-TTS, and the
sovereign Nigerian models N-ATLaS (Awarri / NCAIR) and NCAIR Whisper ASR.*
