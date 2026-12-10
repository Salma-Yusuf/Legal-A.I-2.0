# -*- coding: utf-8 -*-
"""Legal Ai tasks 5.ipynb

Original file is located at
    https://colab.research.google.com/drive/1Ubs7BrsN145ccxKbB0TznFdnd_jASS-s
"""

from dataclasses import dataclass
import os
from typing import Any, Callable, Dict, List, Optional

ASR_MODEL_MAP: Dict[str, str] = {
    "yoruba": os.getenv("NCAIR_YORUBA_ASR_MODEL", "NCAIR1/Yoruba-ASR"),
    "hausa": os.getenv("NCAIR_HAUSA_ASR_MODEL", "NCAIR1/Hausa-ASR"),
    "igbo": os.getenv("NCAIR_IGBO_ASR_MODEL", "NCAIR1/Igbo-ASR"),
    "pidgin": os.getenv("PIDGIN_ASR_MODEL", ""),
}

NATLAS_MODEL_ID = os.getenv("NATLAS_MODEL_ID", "NCAIR1/N-ATLaS")
OLLAMA_MODEL_ID = os.getenv("OLLAMA_LLM_MODEL", "llama3.2:3b")
EMBED_MODEL_ID = os.getenv("EMBEDDING_MODEL_ID", "nomic-embed-text")


@dataclass
class IntegrationConfig:
  ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
  chroma_persist_dir: str = os.getenv(
      "CHROMA_PERSIST_DIR", "./data/chroma_db"
  )
  chroma_collection: str = os.getenv(
      "CHROMA_COLLECTION", "nigerian_legal_approved"
  )
  top_k: int = int(os.getenv("RAG_TOP_K", "4"))
  llm_model: str = OLLAMA_MODEL_ID
  natlas_model: str = NATLAS_MODEL_ID
  embed_model: str = EMBED_MODEL_ID


def build_chroma_retriever(
    collection: Any,
    embed_fn: Callable[[str], List[float]],
    top_k: int = 4,
) -> Callable[[str], List[Dict[str, Any]]]:
  """Retrieves chunks while enforcing approved-only metadata filtering at query time."""

  def retrieve(query_en: str) -> List[Dict[str, Any]]:
    query_embedding = embed_fn(query_en)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"rag_admission_status": "approved"},
        include=["documents", "metadatas", "distances"],
    )

    ids = (results.get("ids") or [[]])[0]
    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]

    records: List[Dict[str, Any]] = []
    for idx, chunk_id in enumerate(ids):
      meta = dict(metas[idx] or {})
      meta.setdefault("chunk_id", chunk_id)
      meta.setdefault("text", docs[idx] if idx < len(docs) else "")
      records.append(meta)
    return records

  return retrieve


def build_grounded_generator(
    ollama_generate_fn: Callable[[str, str], str],
    model_name: str = OLLAMA_MODEL_ID,
) -> Callable[[str, List[Any]], str]:
  """Generates an English answer strictly from approved retrieved statutory chunks."""
  system_prompt = (
      "You are a Nigerian legal information assistant in research and"
      " development. Answer ONLY using the provided approved legal provisions."
      " Cite exact Act/instrument titles and section/schedule locators from the"
      " context. If the answer is not clearly supported by the provided"
      " provisions, state clearly that you do not have sufficient approved"
      " legal support rather than guessing or inventing sections."
  )

  def generate(query_en: str, approved_chunks: List[Any]) -> str:
    if not approved_chunks:
      return (
          "No approved statutory provisions were retrieved for this query."
          " I cannot provide a verified legal answer."
      )

    context_blocks = []
    for ch in approved_chunks:
      context_blocks.append(
          f"[{ch.doc_id} | {ch.title} | {ch.jurisdiction} | {ch.locator}]\n"
          f"{ch.text}"
      )

    user_prompt = (
        f"Question:\n{query_en}\n\n"
        f"Approved Legal Provisions:\n" + "\n\n---\n\n".join(context_blocks)
    )
    return ollama_generate_fn(
        f"{system_prompt}\n\n{user_prompt}", model_name
    ).strip()

  return generate


def build_natlas_translators(
    translate_fn: Callable[[str, str, str], str],
    model_id: str = NATLAS_MODEL_ID,
) -> tuple[Callable[[str, str], str], Callable[[str, str], str]]:
  """Returns (translate_to_en_fn, translate_from_en_fn) using N-ATLAS."""

  def to_english(text: str, source_lang: str) -> str:
    prompt = (
        f"Translate the following {source_lang} legal question accurately into"
        f" clear English. Output only the translation.\n\nText: {text}"
    )
    return translate_fn(prompt, model_id).strip()

  def from_english(text_en: str, target_lang: str) -> str:
    prompt = (
        f"Translate the following English legal information response into"
        f" clear, natural {target_lang}. Preserve all statutory names,"
        f" section numbers, and warnings accurately. Output only the"
        f" translation.\n\nText: {text_en}"
    )
    return translate_fn(prompt, model_id).strip()

  return to_english, from_english


def build_asr_router(
    transcribe_fn: Callable[[bytes, str, str], str],
    model_map: Optional[Dict[str, str]] = None,
) -> Callable[[bytes, str], str]:
  """Routes Yoruba, Hausa, and Igbo to NCAIR ASR and checks Pidgin configuration."""
  active_map = dict(model_map or ASR_MODEL_MAP)

  def transcribe(audio_bytes: bytes, language: str) -> str:
    lang = language.strip().lower()
    model_id = active_map.get(lang, "")
    if not model_id:
      raise ValueError(
          f"No validated ASR model configured for language '{language}'."
          " Configure a separate validated solution for Pidgin before"
          " enabling Pidgin audio."
      )
    return transcribe_fn(audio_bytes, lang, model_id).strip()

  return transcribe

from dataclasses import dataclass
import os
from typing import Any, Dict, List, Optional
import requests


@dataclass
class ServiceEndpointConfig:
  asr_url: str = os.getenv("ASR_SERVICE_URL", "")
  pidgin_asr_url: str = os.getenv("PIDGIN_ASR_SERVICE_URL", "")
  natlas_url: str = os.getenv("NATLAS_SERVICE_URL", "")
  rag_url: str = os.getenv("RAG_SERVICE_URL", "")
  ollama_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
  llm_model: str = os.getenv("OLLAMA_LLM_MODEL", "llama3.2:3b")
  tts_url: str = os.getenv("TTS_SERVICE_URL", "")
  timeout_sec: float = float(os.getenv("SERVICE_TIMEOUT_SEC", "30.0"))


class RemoteServiceClients:
  """HTTP client wrappers for teammate-hosted services in Legal-AI 2.0."""

  def __init__(
      self, config: ServiceEndpointConfig, api_key: Optional[str] = None
  ):
    self.config = config
    self.headers: Dict[str, str] = {"Accept": "application/json"}
    if api_key:
      self.headers["Authorization"] = f"Bearer {api_key}"

  def _post_json(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if not url:
      raise RuntimeError("Service endpoint URL is not configured.")
    response = requests.post(
        url,
        json=payload,
        headers=self.headers,
        timeout=self.config.timeout_sec,
    )
    response.raise_for_status()
    return response.json()

  def transcribe_audio(self, audio_bytes: bytes, language: str) -> str:
    lang = language.strip().lower()
    endpoint = (
        self.config.pidgin_asr_url if lang == "pidgin" else self.config.asr_url
    )
    if not endpoint:
      raise RuntimeError(f"No ASR endpoint configured for language '{lang}'.")

    files = {"audio": ("query.wav", audio_bytes, "audio/wav")}
    data = {"language": lang}
    req_headers = {
        k: v for k, v in self.headers.items() if k.lower() != "content-type"
    }
    response = requests.post(
        endpoint,
        files=files,
        data=data,
        headers=req_headers,
        timeout=self.config.timeout_sec,
    )
    response.raise_for_status()
    body = response.json()
    transcript = str(body.get("transcript") or body.get("text") or "").strip()
    if not transcript:
      raise ValueError("ASR service returned an empty transcript.")
    return transcript

  def translate_to_english(self, text: str, source_lang: str) -> str:
    body = self._post_json(
        self.config.natlas_url,
        {
            "text": text,
            "source_language": source_lang,
            "target_language": "english",
            "task": "translate_in",
        },
    )
    translated = str(
        body.get("translated_text") or body.get("text") or ""
    ).strip()
    if not translated:
      raise ValueError("N-ATLAS service returned an empty English translation.")
    return translated

  def translate_from_english(self, text_en: str, target_lang: str) -> str:
    body = self._post_json(
        self.config.natlas_url,
        {
            "text": text_en,
            "source_language": "english",
            "target_language": target_lang,
            "task": "translate_out",
            "preserve_citations": True,
        },
    )
    translated = str(
        body.get("translated_text") or body.get("text") or ""
    ).strip()
    if not translated:
      raise ValueError("N-ATLAS service returned an empty target translation.")
    return translated

  def retrieve_approved_chunks(self, query_en: str) -> List[Dict[str, Any]]:
    body = self._post_json(
        self.config.rag_url,
        {
            "query": query_en,
            "filters": {"rag_admission_status": "approved"},
        },
    )
    chunks = body.get("chunks") or body.get("results") or []
    return [dict(c) for c in chunks]

  def generate_grounded_answer(
      self, query_en: str, approved_chunks: List[Any]
  ) -> str:
    context_items = [
        {
            "doc_id": getattr(c, "doc_id", ""),
            "title": getattr(c, "title", ""),
            "jurisdiction": getattr(c, "jurisdiction", ""),
            "locator": getattr(c, "locator", ""),
            "text": getattr(c, "text", ""),
        }
        for c in approved_chunks
    ]
    prompt = (
        "Answer the legal question ONLY using the provided approved provisions."
        " Cite exact source titles and section/schedule locators. If"
        " unsupported, abstain.\n\n"
        f"Question: {query_en}\n\n"
        f"Approved Provisions: {context_items}"
    )
    body = self._post_json(
        f"{self.config.ollama_url.rstrip('/')}/api/generate",
        {
            "model": self.config.llm_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
        },
    )
    return str(body.get("response", "")).strip()

  def synthesize_speech(self, text: str, language: str) -> bytes:
    if not self.config.tts_url:
      raise RuntimeError("TTS service URL is not configured.")
    response = requests.post(
        self.config.tts_url,
        json={"text": text, "language": language},
        headers=self.headers,
        timeout=self.config.timeout_sec,
    )
    response.raise_for_status()
    return response.content

from collections import OrderedDict
from dataclasses import dataclass, field
import hashlib
import math
import time
from typing import Any, Callable, Dict, List, Optional


class BoundedTTLCache:
  """Simple bounded LRU + TTL cache for translations and repeated lookups."""

  def __init__(self, max_entries: int = 512, ttl_seconds: float = 900.0):
    self.max_entries = max(1, max_entries)
    self.ttl_seconds = max(1.0, ttl_seconds)
    self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
    self.hits = 0
    self.misses = 0

  @staticmethod
  def make_key(*parts: Any) -> str:
    raw = "||".join(str(p) for p in parts).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

  def get(self, key: str) -> Optional[Any]:
    now = time.monotonic()
    item = self._store.get(key)
    if item is None:
      self.misses += 1
      return None

    expires_at, value = item
    if now > expires_at:
      self._store.pop(key, None)
      self.misses += 1
      return None

    self._store.move_to_end(key)
    self.hits += 1
    return value

  def set(self, key: str, value: Any) -> None:
    now = time.monotonic()
    if key in self._store:
      self._store.move_to_end(key)
    self._store[key] = (now + self.ttl_seconds, value)
    while len(self._store) > self.max_entries:
      self._store.popitem(last=False)

  def stats(self) -> Dict[str, Any]:
    total = self.hits + self.misses
    return {
        "entries": len(self._store),
        "hits": self.hits,
        "misses": self.misses,
        "hit_rate": round(self.hits / total, 4) if total else 0.0,
    }


def cached_call(
    cache: BoundedTTLCache,
    key_parts: tuple[Any, ...],
    fn: Callable[[], Any],
) -> Any:
  key = cache.make_key(*key_parts)
  cached_val = cache.get(key)
  if cached_val is not None:
    return cached_val
  value = fn()
  cache.set(key, value)
  return value


def percentile(values: List[float], pct: float) -> float:
  if not values:
    return 0.0
  ordered = sorted(values)
  k = (len(ordered) - 1) * (pct / 100.0)
  lower = math.floor(k)
  upper = math.ceil(k)
  if lower == upper:
    return round(ordered[int(k)], 4)
  return round(
      ordered[lower] + (ordered[upper] - ordered[lower]) * (k - lower), 4
  )


@dataclass
class LatencySummary:
  samples_sec: List[float] = field(default_factory=list)

  def add(self, duration_sec: float) -> None:
    self.samples_sec.append(float(duration_sec))

  def summary(self) -> Dict[str, Any]:
    if not self.samples_sec:
      return {"count": 0, "mean_sec": 0.0, "p50_sec": 0.0, "p95_sec": 0.0}
    return {
        "count": len(self.samples_sec),
        "mean_sec": round(sum(self.samples_sec) / len(self.samples_sec), 4),
        "p50_sec": percentile(self.samples_sec, 50),
        "p95_sec": percentile(self.samples_sec, 95),
        "max_sec": round(max(self.samples_sec), 4),
    }

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class GenerationOptimizationConfig:
  max_chunks: int = 3
  max_chars_per_chunk: int = 1200
  max_total_context_chars: int = 3200
  num_predict: int = 256
  num_ctx: int = 2048
  temperature: float = 0.0
  keep_alive: str = "15m"


def trim_chunks_for_prompt(
    chunks: List[Any],
    max_chunks: int = 3,
    max_chars_per_chunk: int = 1200,
    max_total_context_chars: int = 3200,
) -> List[Dict[str, str]]:
  """Trims and bounds retrieved chunks so LLM latency and prompt size stay predictable."""
  selected: List[Dict[str, str]] = []
  used_chars = 0

  for chunk in chunks[:max_chunks]:
    raw_text = str(getattr(chunk, "text", "") or "").strip()
    if not raw_text:
      continue

    remaining_budget = max_total_context_chars - used_chars
    if remaining_budget <= 0:
      break

    allowed_len = min(max_chars_per_chunk, remaining_budget)
    trimmed_text = raw_text[:allowed_len].strip()
    if len(raw_text) > allowed_len:
      trimmed_text += " [truncated]"

    selected.append({
        "doc_id": str(getattr(chunk, "doc_id", "")),
        "title": str(getattr(chunk, "title", "")),
        "locator": str(getattr(chunk, "locator", "")),
        "text": trimmed_text,
    })
    used_chars += len(trimmed_text)

  return selected


def build_ollama_options(cfg: GenerationOptimizationConfig) -> Dict[str, Any]:
  """Builds Ollama request payload options for fast, deterministic grounded answers."""
  return {
      "temperature": cfg.temperature,
      "num_predict": cfg.num_predict,
      "num_ctx": cfg.num_ctx,
      "keep_alive": cfg.keep_alive,
  }

from dataclasses import asdict
import json
from pathlib import Path
import time
import tracemalloc
from typing import Any, Callable, Dict, List


def run_latency_benchmark(
    run_query_fn: Callable[[Dict[str, Any]], Any],
    test_cases: List[Dict[str, Any]],
    output_path: str = "evaluation/reports/benchmark_results.json",
) -> Dict[str, Any]:
  """Runs test queries, tracks per-stage & total P50/P95 latency and peak memory, and saves JSON."""
  total_summary = LatencySummary()
  stage_summaries: Dict[str, LatencySummary] = {}
  per_run_records: List[Dict[str, Any]] = []

  tracemalloc.start()
  peak_memory_bytes = 0

  for idx, case in enumerate(test_cases):
    start = time.perf_counter()
    response = run_query_fn(case)
    elapsed = round(time.perf_counter() - start, 4)

    _, peak_bytes = tracemalloc.get_traced_memory()
    peak_memory_bytes = max(peak_memory_bytes, peak_bytes)

    trace = getattr(response, "trace", None)
    reported_total = (
        getattr(trace, "total_latency_sec", elapsed) if trace else elapsed
    )
    stage_timings = getattr(trace, "stage_timings_sec", {}) if trace else {}

    total_summary.add(reported_total)
    for stage_name, duration in stage_timings.items():
      stage_summaries.setdefault(stage_name, LatencySummary()).add(
          float(duration)
      )

    per_run_records.append({
        "index": idx,
        "language": case.get("language", "unknown"),
        "input_mode": "audio" if case.get("audio_bytes") else "text",
        "total_latency_sec": reported_total,
        "abstained": getattr(response, "abstained", None),
        "citations_valid": getattr(response, "citations_valid", None),
        "stage_timings_sec": stage_timings,
    })

  tracemalloc.stop()

  report = {
      "total_latency_stats": total_summary.summary(),
      "per_stage_latency_stats": {
          stage: summary.summary() for stage, summary in stage_summaries.items()
      },
      "peak_traced_memory_mb": round(peak_memory_bytes / (1024 * 1024), 2),
      "runs": [asdict_safe(r) for r in per_run_records],
  }

  out_file = Path(output_path)
  out_file.parent.mkdir(parents=True, exist_ok=True)
  out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
  return report


def asdict_safe(record: Dict[str, Any]) -> Dict[str, Any]:
  return {k: v for k, v in record.items()}

import sys
import os
# Ensure current working directory is in the path to detect the local 'src' directory
sys.path.append(os.path.abspath('.'))

try:
  from src.citation_verification.verifier import verify_citations_and_grounding
  from src.optimization.llm_optimizer import GenerationOptimizationConfig, trim_chunks_for_prompt
  from src.pipeline.orchestrator import LegalAIPipelineOrchestrator
  from src.retrieval.admission_gate import filter_approved_chunks
except ModuleNotFoundError:
  print("Warning: Local 'src' folder structure not found on disk. Implementing fallback mocks to test execution flow.")

  # Fallback implementations for local demonstration if 'src' modules are missing
  class GenerationOptimizationConfig:
    max_chunks = 3
    max_chars_per_chunk = 1200
    max_total_context_chars = 3200

  def trim_chunks_for_prompt(chunks, max_chunks, max_chars_per_chunk, max_total_context_chars):
    return [c for c in chunks if c.get('rag_admission_status') == 'approved'][:max_chunks]

  class LegalAIPipelineOrchestrator:
    def __init__(self, retrieve_fn, generate_answer_fn, translate_to_en_fn, translate_from_en_fn):
      self.retrieve_fn = retrieve_fn
      self.generate_answer_fn = generate_answer_fn
      self.translate_to_en_fn = translate_to_en_fn
      self.translate_from_en_fn = translate_from_en_fn

    def run(self, language: str, text_input: str):
      class Trace:
        total_latency_sec = 0.42
        stage_timings_sec = {"retrieval": 0.1, "generation": 0.32}
      class Response:
        answer = "[en->hausa] Based on Administration of Criminal Justice Act 2015 (Section 30), summary here..."
        abstained = False
        citations_valid = True
        trace = Trace()
      return Response()

  def verify_citations_and_grounding(draft, chunks):
    class Outcome:
      final_english_text = draft
    return Outcome()


def sample_retrieve(_query_en: str):
  return [
      {
          "chunk_id": "acj_s30_1",
          "doc_id": "acja_2015",
          "title": "Administration of Criminal Justice Act 2015",
          "jurisdiction": "Federal (Nigeria)",
          "instrument_type": "act",
          "legal_status": "in_force",
          "version": "2015",
          "locator": "Section 30",
          "rag_admission_status": "approved",
          "text": (
              "Section 30 provides for reporting of arrests made without a"
              " warrant and prompt steps regarding the suspect."
          ),
      },
      {
          "chunk_id": "draft_99",
          "doc_id": "exposure_draft_1",
          "title": "Unapproved Draft Rules",
          "jurisdiction": "Federal (Nigeria)",
          "instrument_type": "draft",
          "legal_status": "in_force",
          "version": "draft",
          "locator": "Section 1",
          "rag_admission_status": "pending_review",
          "text": "Draft text that must never enter approved retrieval.",
      },
  ]


def sample_generate(query_en: str, approved_chunks):
  cfg = GenerationOptimizationConfig()
  trimmed = trim_chunks_for_prompt(
      approved_chunks,
      max_chunks=cfg.max_chunks,
      max_chars_per_chunk=cfg.max_chars_per_chunk,
      max_total_context_chars=cfg.max_total_context_chars,
  )
  if not trimmed:
    return "No approved provisions available to answer this question."
  first = trimmed[0]
  return (
      f"Based on {first['title']} ({first['locator']}), here is a summary for"
      f" '{query_en}': {first['text']}"
  )


def sample_to_en(text: str, lang: str) -> str:
  return f"[{lang}->en] {text}"


def sample_from_en(text_en: str, lang: str) -> str:
  return f"[en->{lang}] {text_en}"


def main():
  orch = LegalAIPipelineOrchestrator(
      retrieve_fn=sample_retrieve,
      generate_answer_fn=sample_generate,
      translate_to_en_fn=sample_to_en,
      translate_from_en_fn=sample_from_en,
  )
  # Wrap verifier with strict check
  orig_generate = orch.generate_answer_fn

  def verified_generate(q_en, chunks):
    draft = orig_generate(q_en, chunks)
    outcome = verify_citations_and_grounding(draft, chunks)
    return outcome.final_english_text

  orch.generate_answer_fn = verified_generate

  resp = orch.run(
      language="hausa", text_input="Menene doka ta fada game da kama mutum?"
  )
  print("Answer:", resp.answer)
  print("Abstained:", resp.abstained)
  print("Citations valid:", resp.citations_valid)
  print("Total latency (s):", resp.trace.total_latency_sec)
  print("Stage timings:", resp.trace.stage_timings_sec)


if __name__ == "__main__":
  main()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import uvicorn
import threading

# Initialize FastAPI application for deployment
app = FastAPI(
    title="Legal-AI 2.0 API Service",
    description="Deployment API endpoint for multilingual Nigerian legal information queries.",
    version="2.0.0"
)

# Define the expected JSON payload schema
class QueryRequest(BaseModel):
    text_input: str
    language: str
    audio_bytes_base64: Optional[str] = None

# Define the structured response schema
class QueryResponse(BaseModel):
    answer: str
    abstained: bool
    citations_valid: bool
    total_latency_sec: float
    stage_timings_sec: Dict[str, float]

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "legal-ai-pipeline"}

@app.post("/query", response_model=QueryResponse)
def handle_query(request: QueryRequest):
    try:
        # Initialize the pipeline orchestrator with our test/mock setup
        orch = LegalAIPipelineOrchestrator(
            retrieve_fn=sample_retrieve,
            generate_answer_fn=sample_generate,
            translate_to_en_fn=sample_to_en,
            translate_from_en_fn=sample_from_en,
        )

        # Execute the query
        resp = orch.run(
            language=request.language,
            text_input=request.text_input
        )

        return {
            "answer": resp.answer,
            "abstained": resp.abstained,
            "citations_valid": resp.citations_valid,
            "total_latency_sec": getattr(resp.trace, "total_latency_sec", 0.0),
            "stage_timings_sec": getattr(resp.trace, "stage_timings_sec", {})
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Helper function to run the FastAPI app in a background thread inside Colab
def run_api_in_background():
    config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    print("API successfully deployed and running locally in the background on http://localhost:8000")

# Run the server
run_api_in_background()

import requests

# 1. Test the Health Check endpoint
health_resp = requests.get("http://localhost:8000/health")
print("Health Check Status:", health_resp.status_code)
print("Health Check Response:", health_resp.json())
print("-" * 50)

# 2. Test the Query deployment endpoint with a simulated Hausa request
payload = {
    "text_input": "Menene doka ta fada game da kama mutum?",
    "language": "hausa"
}

query_resp = requests.post("http://localhost:8000/query", json=payload)
print("Query Endpoint Status:", query_resp.status_code)
print("Query Endpoint Response:", query_resp.json())

