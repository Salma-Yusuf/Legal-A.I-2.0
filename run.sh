#!/usr/bin/env bash
# One-command launcher for the Legal-AI Streamlit app.
#   ./run.sh
set -e
cd "$(dirname "$0")"

# macOS: let Python read the OS version / expat (see docs/RAG_README.md)
export DYLD_LIBRARY_PATH="${DYLD_LIBRARY_PATH:-/opt/homebrew/opt/expat/lib}"

# 1. Make sure Ollama is running (serves the answer model + embeddings)
if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo "Starting Ollama..."
  ollama serve >/dev/null 2>&1 &
  for _ in $(seq 1 20); do
    curl -s http://localhost:11434/api/tags >/dev/null 2>&1 && break
    sleep 0.5
  done
fi

# 2. Build the index once if it is empty (the committed one is an orphaned stub)
CHUNKS=$(.venv/bin/python -c "import sys;sys.path.insert(0,'.');from retrieval import collection;print(collection.count())" 2>/dev/null || echo 0)
if [ "${CHUNKS:-0}" = "0" ]; then
  echo "Index empty — building it (one time, a few minutes)..."
  .venv/bin/python ingest/build_index.py
fi

# 3. Launch the app
echo "Opening Legal-AI at http://localhost:8501  (Ctrl+C to stop)"
exec .venv/bin/streamlit run ui/app.py
