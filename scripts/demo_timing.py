#!/usr/bin/env python3
"""Reproducible retrieval benchmark: demo-slow vs demo-fast.

It measures the one thing the two branches change: how many times the user's
question is turned into a vector ("embedded") during retrieval, and how long
retrieval takes once the embedding model is warm.

    demo-slow: embeds the question once PER legal area searched (e.g. 2x)
    demo-fast: embeds the question ONCE and reuses the vector

The LLM answer is intentionally excluded: on a low-RAM machine its timing is
dominated by random model reloads and is too noisy to compare fairly. To show a
full answer, use:  python scripts/ask_cli.py "your question"

Usage:
    .venv/bin/python scripts/demo_timing.py
    .venv/bin/python scripts/demo_timing.py "my landlord wants to evict me in Lagos"
"""
import os
import sys

# macOS 26 + Homebrew Python need Homebrew's expat so plistlib/pyexpat load.
_EXPAT = "/opt/homebrew/opt/expat/lib"
if _EXPAT not in os.environ.get("DYLD_LIBRARY_PATH", ""):
    _existing = os.environ.get("DYLD_LIBRARY_PATH", "")
    os.environ["DYLD_LIBRARY_PATH"] = _EXPAT + ((":" + _existing) if _existing else "")
    os.execv(sys.executable, [sys.executable] + sys.argv)

import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import config
from assistant import pipeline
from assistant.guidance_modes import classify_question
import retrieval
import retrieval.embeddings as embeddings

# Count and time every query-embedding call. We patch the name in BOTH places it
# can be looked up: the embeddings module, and the retrieval package (slow branch
# calls embed_query that was imported into retrieval/__init__.py at import time).
_stats = {"calls": 0, "secs": 0.0}
_real_embed_query = embeddings.embed_query


def _counting_embed_query(text):
    _stats["calls"] += 1
    t0 = time.perf_counter()
    vec = _real_embed_query(text)
    _stats["secs"] += time.perf_counter() - t0
    return vec


embeddings.embed_query = _counting_embed_query
retrieval.embed_query = _counting_embed_query


def current_branch():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "?"


def main():
    question = " ".join(sys.argv[1:]) or "What must the police tell me when they arrest me?"
    areas = classify_question(question)["problem_areas"]
    runs = 5

    # Warm-up: first call loads nomic-embed-text into memory (ignored in the stats).
    pipeline._search_areas(question, areas, config.TOP_K)

    _stats["calls"] = 0
    _stats["secs"] = 0.0
    t0 = time.perf_counter()
    hits = []
    for _ in range(runs):
        hits = pipeline._search_areas(question, areas, config.TOP_K)
    wall = time.perf_counter() - t0

    print(f"\n=== retrieval benchmark   [branch: {current_branch()}] ===")
    print(f"Q: {question}")
    print(f"legal areas searched : {areas}")
    print(f"query-embeddings per retrieval : {_stats['calls'] / runs:.0f}")
    print(f"avg retrieval time   : {wall / runs * 1000:.0f} ms   ({runs} runs, model warm)")
    print(f"passages returned    : {len(hits)}\n")


if __name__ == "__main__":
    main()
