# Legal-AI 2.0 — Voice-First, Multilingual Nigerian Legal Information Assistant

> Research and development project. Not legal advice. The architecture below describes the intended integrated system; only features with committed implementation and test evidence should be called operational.

## Overview
Legal-AI 2.0 builds on the English-focused LegalAidGPT baseline. It aims to let users type or speak legal-information questions in Yoruba, Hausa, Igbo and Nigerian Pidgin and receive plain-language responses with traceable Nigerian legal sources. The system is designed around approved-corpus retrieval, grounded generation, citation verification and safe abstention.

## Core workflow
1. User submits text or speech.
2. ASR transcribes speech and identifies language (where a validated model is available).
3. N-ATLaS translates the question to English.
4. The RAG layer retrieves only documents with explicit approved admission status.
5. N-ATLaS generates an answer from retrieved provisions.
6. Citation/evidence checks verify statutory references and support.
7. The answer is translated back to the user's language.
8. TTS reads the answer aloud where a real, validated provider is available.
9. If evidence is insufficient, the system abstains.

## Branches and responsibilities

| Branch | Current branch name | Responsibility | Handoff |
|---|---|---|---|
| 1. Legal data collection and database development | `feature/legal-data-collection` | Source audit, collection, PDF extraction, OCR, cleaning, categorisation, provenance, schedule verification, correction records and RAG admission. | Approved/held source register, clean text, metadata, provenance and QA evidence. |
| 2. Language and translation | `feature/multilingual` | N-ATLaS loading, language validation, translation to English, grounded answer generation and translation back. | Tested language interfaces and per-language evaluation. |
| 3. Speech processing | `speech-pipeline/abdulateef` | Audio handling, NCAIR ASR integration, language-specific tests and TTS. | Supported-language matrix, API interfaces, transcripts and audio evidence. |
| 4. RAG and application integration | Proposed: `feature/rag-integration` (not present in current branch list) | Approved-only ingestion, chunking, embeddings, ChromaDB, semantic/keyword retrieval, metadata filters, N-ATLaS generation, citation verification and abstention. | Runnable integrated pipeline and logs. |
| 5. Model evaluation, optimisation and deployment | `feature/model-evaluation-optimization-deployment` | Baseline and new-system evaluation, retrieval/ASR/translation/TTS/grounding metrics, latency/memory tests, optimisation and deployment notes. | Reproducible evaluation and deployment report. |

## Branch 1 — document additions
The Project Guide reports nine new schedule/document entries and an approved-document register growth from 24 to 33:
1. Constitution of Nigeria (Fifth Alteration) 2023 — Schedules
2. Labour Act (Cap L1) — Schedule
3. Employees' Compensation Act 2010 — Schedules
4. Marriage Act (Cap M6) — Schedules
5. Legal Aid Act 2011 — Schedules
6. Police Act 2020 — Schedules
7. Nigeria Data Protection Act 2023 — Schedule
8. NDP General Application and Implementation Directive 2025 — Schedules
9. Nigerian Insurance Industry Reform Act 2025 — Schedules

New subject areas: data protection and insurance.

**Admission caution:** The detailed schedule verification report says only FCCPA First and Second Schedules have recorded source-image review completion at the stated checkpoint. Most other schedules remain held pending primary-source image verification. The Legal Aid Act copy currently held is Bill-labelled/scanned and must be excluded from operative-law RAG until an authoritative gazetted Act is obtained. An exposure draft must remain labelled DRAFT / NOT IN FORCE. A source-register row or clean text file alone does not prove RAG approval.

## Branch 1 archive assets
- `01_Source_Registers.zip`
- `02_Cleaned_Text.zip`
- `03_Categorized_Dataset.zip`
- `04_QA_and_Handoff.zip`
- `05_Correction_Assets.zip`
- `07_RAG_and_Production_Gate.zip`
- `08_Schedule_Transcriptions.zip`
- `Corpus_Scan.zip`, `FCCPA_2018.zip`, `Supporting.zip`
- `LEGAL_AI_2_0_MASTER_SCHEDULE_VERIFICATION_REGISTER.csv`
- `LEGAL_AI_2_0_MASTER_SCHEDULE_VERIFICATION_REPORT.md`

## Deployment and integration status
The Project Guide describes a split deployment: the English core runs locally on a laptop, while larger multilingual and voice models run on a cloud GPU service. The current demo endpoint is temporary and may sleep or change address. The English part can continue when the cloud service is off; cloud-dependent language/voice features pause.

Repository checks identify work still required:
- Branch 4 RAG integration is not present in the current branch list.
- `assistant/llm.py` still calls Ollama, while the revised architecture specifies N-ATLaS as the central grounded answer model.
- `app/tts.py` is a placeholder and does not return generated audio.
- Pidgin ASR is not configured in the current ASR model map.
- ASR provider API/authentication details still require confirmation.
- The corpus is a working research collection, not production-approved.

## Evaluation
The original baseline evaluation (10 November 2026) used 31 questions: 22 passed (71%). Other baseline figures: 92% correct source citation for expected-source questions, 86% correct decline/redirect behaviour, 25% wrong refusals, 100% answer-structure compliance and 47 seconds average for model-required answers. These are **baseline results, not Legal-AI 2.0 end-to-end results**.

The new repository contains a translation pilot with five examples per direction. This is exploratory only. A full evaluation must include legal-source QA, retrieval Recall@k/MRR/nDCG, claim-level grounding, citation correctness, per-language translation review, ASR WER, TTS intelligibility, safety and per-stage latency/memory.

## Setup
Use the maintained dependency file and `.env.example` in the repository. Never commit API keys, access tokens, private audio or sensitive user data. Follow each provider's current access and licensing terms.

## Key project references
- New repository: https://github.com/Salma-Yusuf/Legal-A.I-2.0
- Original baseline: https://github.com/lxffyhatescodes/LegalAidGPT
- Project Guide: uploaded `PRESENTATION_GUIDE.pdf`
- Branch 1: https://github.com/Salma-Yusuf/Legal-A.I-2.0/tree/feature/legal-data-collection
- Branch 5: https://github.com/Salma-Yusuf/Legal-A.I-2.0/tree/feature/model-evaluation-optimization-deployment
