#!/usr/bin/env python3
"""Timed demo runner for presentations.

Asks one question through the full pipeline and prints the answer, its sources,
and how long it took (with the retrieval vs generation split). Use it to compare
the 'demo-slow' and 'demo-fast' branches live:

    .venv/bin/python scripts/demo_timing.py "What must the police tell me when they arrest me?"

The answer is identical on both branches; only the retrieval time changes.
"""
import os
import sys

# macOS 26 + Homebrew Python need Homebrew's expat on the library path so that
# plistlib/pyexpat load. Set it before anything heavy imports, re-exec once.
_EXPAT = "/opt/homebrew/opt/expat/lib"
if _EXPAT not in os.environ.get("DYLD_LIBRARY_PATH", ""):
    existing = os.environ.get("DYLD_LIBRARY_PATH", "")
    os.environ["DYLD_LIBRARY_PATH"] = _EXPAT + (":" + existing if existing else "")
    os.execv(sys.executable, [sys.executable] + sys.argv)

import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import ask


def current_branch():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "?"


def main():
    question = " ".join(sys.argv[1:]) or "What must the police tell me when they arrest me?"
    print(f"\n=== LegalAidGPT demo   [branch: {current_branch()}] ===")
    print(f"Q: {question}")
    print("(working... the first call of a session also loads the model into memory)\n")

    t0 = time.perf_counter()
    result = ask(question)
    total = time.perf_counter() - t0

    # The pipeline logs the retrieval/generation split to data/query_log.jsonl.
    split = ""
    try:
        last = (ROOT / "data" / "query_log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1]
        e = json.loads(last)
        split = f"   (retrieval {e['retrieval_ms'] / 1000:.1f}s  |  generation {e['generation_ms'] / 1000:.1f}s)"
    except Exception:
        pass

    print(result["answer"])
    print()
    for c in result.get("citations", []):
        print(f"SOURCE: {c['doc_title']}, section {c['section']}")
    for w in result.get("warnings", []):
        print(f"NOTE: {w}")
    print(f"\n==>  TOTAL: {total:.1f}s{split}\n")


if __name__ == "__main__":
    main()
