#!/usr/bin/env python3
"""Integration test UI for Team 4 (RAG engine) and Team 3 (multilingual layer).

A self-contained web UI (Python stdlib only — no Streamlit needed) to exercise:

  * Team 4  : assistant.pipeline.ask()  -> grounded English answer + citations
  * Team 3  : the multilingual contract -> retrieve passages (Team 4) then
              translate + answer. Real N-ATLaS runs only on a GPU box with
              torch/transformers/bitsandbytes + HF_TOKEN; everywhere else this
              UI uses a clearly-labelled MOCK so the data-flow is still testable.
              Team 3's real, pure-Python legal glossary (361 entries) is used live.

Run:
    .venv/bin/python scripts/test_ui_server.py          # then open http://localhost:8000
    .venv/bin/python scripts/test_ui_server.py 8750     # custom port
"""
import os
import sys

# macOS 26 + Homebrew Python need Homebrew's expat so plistlib/pyexpat load.
_EXPAT = "/opt/homebrew/opt/expat/lib"
if _EXPAT not in os.environ.get("DYLD_LIBRARY_PATH", ""):
    _ex = os.environ.get("DYLD_LIBRARY_PATH", "")
    os.environ["DYLD_LIBRARY_PATH"] = _EXPAT + ((":" + _ex) if _ex else "")
    os.execv(sys.executable, [sys.executable] + sys.argv)

import importlib.util
import json
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# --- Team 4 (RAG engine) -----------------------------------------------------
from assistant.pipeline import ask, _search_areas, _expand_query  # noqa: E402
from assistant.guidance_modes import classify_question  # noqa: E402
from assistant import config  # noqa: E402

SUPPORTED_LANGUAGES = ["english", "yoruba", "hausa", "igbo"]  # Team 3 validator set (note: no Pidgin yet)


def retrieve_passages(question):
    """Run Team 4 retrieval and format hits the way Team 3's process_question expects:
    a list of labelled passage strings."""
    areas = classify_question(question)["problem_areas"]
    hits = _search_areas(question, areas, config.TOP_K)
    passages = []
    for h in hits:
        m = h.get("metadata", {})
        label = f"[{m.get('source', '?')}, section {m.get('section', '?')}]"
        passages.append(f"{label}\n{h.get('text', '').strip()}")
    return passages, areas


# --- Team 3 (multilingual) : glossary is pure-python and loads without torch ---
def _load_team3_glossary():
    """Load Team 3's real glossary.py directly, bypassing the package __init__
    (which imports torch/transformers)."""
    try:
        spec = importlib.util.spec_from_file_location(
            "team3_glossary", ROOT / "multilingual" / "glossary.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        entries = mod.load_glossary(mod.GLOSSARY_PATH)
        return mod, mod.build_glossary_search(entries), len(entries)
    except Exception as exc:
        return None, None, f"glossary unavailable: {exc}"


_GLOSSARY_MOD, _GLOSSARY_SEARCH, _GLOSSARY_INFO = _load_team3_glossary()


def team3_status():
    """What of Team 3 can actually run here?"""
    def importable(name):
        return importlib.util.find_spec(name) is not None

    env_file = ROOT / "multilingual" / ".env"
    hf_token = False
    if env_file.exists():
        hf_token = "HF_TOKEN=" in env_file.read_text(encoding="utf-8") and \
                   "your_huggingface_token_here" not in env_file.read_text(encoding="utf-8")
    deps = {d: importable(d) for d in ("torch", "transformers", "fasttext", "huggingface_hub")}
    real_ready = all(deps.values()) and hf_token
    return {
        "glossary_entries": _GLOSSARY_INFO if isinstance(_GLOSSARY_INFO, int) else 0,
        "deps": deps,
        "hf_token_set": hf_token,
        "real_natlas_ready": real_ready,
        "mode": "REAL N-ATLaS" if real_ready else "MOCK (N-ATLaS deps/token/GPU not present here)",
    }


def run_team3(question, language):
    """The multilingual contract. Uses Team 4 for retrieval always; uses real
    N-ATLaS if available, otherwise a labelled mock (real grounded English answer
    from Team 4 + clearly-marked mock translation)."""
    language = (language or "english").strip().lower()
    trace = {"original_question": question, "selected_language": language}

    # Team 3's glossary (real) — matches that would be injected into translation/answer
    glossary_defs = []
    if _GLOSSARY_SEARCH:
        glossary_defs = _GLOSSARY_SEARCH(question, max_results=8)
    trace["glossary_matches"] = glossary_defs

    # Step 1: retrieval (Team 4) — this is the seam
    passages, areas = retrieve_passages(question)
    trace["areas_searched"] = areas
    trace["legal_passages"] = passages

    status = team3_status()
    trace["mode"] = status["mode"]

    if status["real_natlas_ready"] and os.environ.get("USE_REAL_NATLAS") == "1":
        # Real Team 3 pipeline (GPU boxes only). Guarded so we never load 8B by accident.
        try:
            from multilingual.pipeline import MultilingualLegalPipeline
            pipe = MultilingualLegalPipeline()
            result = pipe.process_question(question, language, legal_passages=passages)
            trace.update({
                "english_question": result.get("english_question"),
                "english_answer": result.get("english_answer"),
                "final_answer": result.get("final_answer"),
                "validation": result.get("validation"),
            })
            return trace
        except Exception as exc:
            trace["real_error"] = f"{exc}\n{traceback.format_exc()}"
            # fall through to mock

    # MOCK path -------------------------------------------------------------
    trace["validation"] = {"status": "skipped",
                           "message": "language validator needs fasttext (not installed here)"}
    english_q = question if language == "english" else question  # no translator -> passthrough
    trace["english_question"] = english_q + (
        "" if language == "english" else "   (mock: N-ATLaS translation not run)")

    # Real grounded English answer from Team 4 over the SAME retrieved passages:
    r = ask(english_q)
    trace["english_answer"] = r["answer"]
    trace["citations"] = r.get("citations", [])
    trace["grounded"] = r.get("grounded")

    if language == "english":
        trace["final_answer"] = r["answer"]
    else:
        trace["final_answer"] = (f"[MOCK {language.title()} translation — real N-ATLaS "
                                 f"would render this in {language.title()}]\n\n" + r["answer"])
    return trace


# --- HTTP server -------------------------------------------------------------
PAGE = """<!doctype html><html><head><meta charset="utf-8">
<title>Legal-AI 2.0 — Team 3 & 4 test UI</title>
<style>
 body{font-family:system-ui,Segoe UI,Roboto,sans-serif;max-width:1100px;margin:0 auto;padding:18px;background:#f6f7f9;color:#14281d}
 h1{color:#008751} .sub{color:#555;margin-top:-6px}
 .grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
 .card{background:#fff;border:1px solid #e2e5e9;border-radius:12px;padding:16px}
 .card h2{margin:0 0 4px;font-size:1.05rem}
 textarea,select,input{width:100%;box-sizing:border-box;padding:9px;border:1px solid #cfd4da;border-radius:8px;font-size:14px}
 button{background:#008751;color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:14px;cursor:pointer;margin-top:8px}
 button:disabled{opacity:.5}
 pre{white-space:pre-wrap;background:#0f1a14;color:#e6f2ea;padding:12px;border-radius:8px;overflow:auto;font-size:12.5px}
 .pill{display:inline-block;font-size:11px;padding:2px 8px;border-radius:20px;background:#e7f3ec;color:#036}
 .warn{background:#fff3cd;color:#664d03;border:1px solid #ffe69c;padding:8px;border-radius:8px;font-size:13px;margin-top:8px}
 .src{font-size:12.5px;border-left:3px solid #008751;padding:4px 8px;margin:6px 0;background:#f2f8f4}
 label{font-size:13px;font-weight:600;display:block;margin-top:8px}
 .muted{color:#777;font-size:12px}
</style></head><body>
<h1>Legal-AI 2.0 — integration test UI</h1>
<p class="sub">Test <b>Team 4</b> (RAG engine) and <b>Team 3</b> (multilingual layer) side by side. <span id="status" class="pill">checking…</span></p>
<div class="grid">
 <div class="card">
  <h2>Team 4 — RAG engine (English)</h2>
  <p class="muted">Calls <code>assistant.pipeline.ask()</code> directly. Slow on CPU (~30–50s).</p>
  <textarea id="q4" rows="3">What must the police tell me when they arrest me?</textarea>
  <button onclick="run4()">Ask Team 4</button>
  <div id="out4"></div>
 </div>
 <div class="card">
  <h2>Team 3 — Multilingual (+ Team 4 retrieval)</h2>
  <p class="muted">Retrieves passages via Team 4, then translates/answers. Uses MOCK translation unless real N-ATLaS is available.</p>
  <label>Language</label>
  <select id="lang"><option>english</option><option>yoruba</option><option>hausa</option><option>igbo</option></select>
  <label>Question</label>
  <textarea id="q3" rows="3">What must the police tell me when they arrest me?</textarea>
  <button onclick="run3()">Run Team 3 flow</button>
  <div id="out3"></div>
 </div>
</div>
<script>
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;');}
function cites(cs){return (cs||[]).map(c=>`<div class="src">${esc(c.doc_title)}, s.${esc(c.section)}</div>`).join('');}
async function post(url,body){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});return r.json();}
async function run4(){
 const b=event.target;b.disabled=true;const o=document.getElementById('out4');o.innerHTML='<p class="muted">working… (model generating)</p>';
 try{const d=await post('/api/team4',{question:document.getElementById('q4').value});
  o.innerHTML=`<p><b>grounded:</b> ${d.grounded} &nbsp; <span class="muted">retrieval ${d.retrieval_ms}ms · generation ${d.generation_ms}ms · total ${d.total_ms}ms</span></p>`+
  `<pre>${esc(d.answer)}</pre>`+cites(d.citations)+(d.warnings||[]).map(w=>`<div class="warn">${esc(w)}</div>`).join('');
 }catch(e){o.innerHTML='<div class="warn">'+esc(''+e)+'</div>';}b.disabled=false;
}
async function run3(){
 const b=event.target;b.disabled=true;const o=document.getElementById('out3');o.innerHTML='<p class="muted">working… (retrieval + answer)</p>';
 try{const d=await post('/api/team3',{question:document.getElementById('q3').value,language:document.getElementById('lang').value});
  let g=(d.glossary_matches||[]).map(m=>`<div class="src">${esc(m.term)} — ${esc(m.meaning).slice(0,90)}…</div>`).join('');
  let p=(d.legal_passages||[]).map(x=>`<div class="src">${esc(x).slice(0,160)}…</div>`).join('');
  o.innerHTML=`<div class="warn">mode: ${esc(d.mode)}</div>`+
   `<p><b>areas:</b> ${esc((d.areas_searched||[]).join(', '))}</p>`+
   `<p><b>glossary matches (real Team 3):</b></p>${g||'<span class="muted">none</span>'}`+
   `<p><b>retrieved passages (Team 4 → Team 3):</b></p>${p||'<span class="muted">none</span>'}`+
   `<p><b>final answer (${esc(d.selected_language)}):</b></p><pre>${esc(d.final_answer)}</pre>`+cites(d.citations);
 }catch(e){o.innerHTML='<div class="warn">'+esc(''+e)+'</div>';}b.disabled=false;
}
fetch('/api/status').then(r=>r.json()).then(s=>{document.getElementById('status').textContent='Team 3: '+s.mode+' · glossary '+s.glossary_entries+' entries';});
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass  # quiet

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            return self._send(200, PAGE, "text/html; charset=utf-8")
        if self.path == "/api/status":
            return self._send(200, json.dumps(team3_status()))
        return self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        try:
            if self.path == "/api/team4":
                t0 = time.perf_counter()
                r = ask(payload.get("question", ""))
                total = int((time.perf_counter() - t0) * 1000)
                try:
                    e = json.loads((ROOT / "data" / "query_log.jsonl").read_text().strip().splitlines()[-1])
                    r["retrieval_ms"], r["generation_ms"] = e.get("retrieval_ms"), e.get("generation_ms")
                except Exception:
                    r["retrieval_ms"], r["generation_ms"] = None, None
                r["total_ms"] = total
                return self._send(200, json.dumps(r))
            if self.path == "/api/team3":
                return self._send(200, json.dumps(run_team3(payload.get("question", ""),
                                                            payload.get("language", "english"))))
        except Exception as exc:
            return self._send(500, json.dumps({"error": str(exc), "trace": traceback.format_exc()}))
        return self._send(404, json.dumps({"error": "not found"}))


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    st = team3_status()
    print(f"Team 3 mode: {st['mode']}  |  glossary entries: {st['glossary_entries']}")
    print(f"Serving test UI at http://localhost:{port}   (Ctrl-C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
