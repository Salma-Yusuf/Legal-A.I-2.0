"""Evaluate the speech-to-text (ASR) models by language.

Reports Word Error Rate (WER) and Character Error Rate (CER) against the
reference transcripts in data/test_sets/manifest.csv. Run from the project root:

    python scripts/evaluate_asr.py                 all clips in the manifest
    python scripts/evaluate_asr.py --language ha   one language only
    python scripts/evaluate_asr.py --manifest path/to/other_manifest.csv

Needs the ASR endpoint live (set NATLAS_BASE_URL in .env, and the Lightning
tunnel running). Results: data/eval/asr_results.csv and data/eval/asr_report.md

WER = (substitutions + deletions + insertions) / words in the reference.
CER = the same, counted over characters. Lower is better.
"""
import argparse
import csv
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import asr, config  # noqa: E402

# manifest 2-letter codes -> the names assistant/asr.py expects
LANG_NAME = {"yo": "yoruba", "ha": "hausa", "ig": "igbo", "en": "english", "pcm": "pidgin"}
AUDIO_EXTS = [".wav", ".flac", ".m4a", ".mp3", ".ogg"]
MULTISPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Lowercase, drop punctuation, keep diacritics, collapse spaces.
    Keeping tone/diacritic marks matters for Yoruba and Hausa scoring."""
    text = unicodedata.normalize("NFC", text or "").lower()
    text = re.sub(r"[^\w\s'’-]", " ", text, flags=re.UNICODE)
    return MULTISPACE.sub(" ", text).strip()


def edits(ref, hyp):
    """Levenshtein alignment of two token lists.
    Returns (substitutions, deletions, insertions, reference_length)."""
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j - 1], dp[i - 1][j], dp[i][j - 1])
    i, j, s, d, ins = n, m, 0, 0, 0                    # backtrace to split into S / D / I
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and dp[i][j] == dp[i - 1][j - 1]:
            i, j = i - 1, j - 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            s, i, j = s + 1, i - 1, j - 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            d, i = d + 1, i - 1
        else:
            ins, j = ins + 1, j - 1
    return s, d, ins, n


def rate(ref_tokens, hyp_tokens):
    """Error rate for a pair of token lists, as a fraction (0.0 = perfect)."""
    s, d, ins, n = edits(ref_tokens, hyp_tokens)
    if n == 0:
        return (0.0 if not hyp_tokens else 1.0), (s, d, ins, n)
    return (s + d + ins) / n, (s, d, ins, n)


def resolve_audio(path_str):
    """The manifest may list .flac while the file on disk is .wav (or vice versa).
    Return an existing file with the same stem, or None."""
    p = (ROOT / path_str).resolve()
    if p.exists():
        return p
    for ext in AUDIO_EXTS:
        alt = p.with_suffix(ext)
        if alt.exists():
            return alt
    return None


def load_manifest(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pct(x):
    return f"{100 * x:.1f}%"


def write_report(rows, report_path):
    """Aggregate per language and write the markdown report."""
    langs = {}
    for r in rows:
        g = langs.setdefault(r["language"], {"ref_w": 0, "err_w": 0, "ref_c": 0, "err_c": 0,
                                             "n": 0, "scored": 0, "t": []})
        g["n"] += 1
        if r["status"] != "ok":
            continue
        g["scored"] += 1
        g["ref_w"] += r["_ref_w"]
        g["err_w"] += r["_err_w"]
        g["ref_c"] += r["_ref_c"]
        g["err_c"] += r["_err_c"]
        g["t"].append(r["_secs"])

    def agg_rate(err, ref):
        return pct(err / ref) if ref else "n/a"

    tot_rw = sum(g["ref_w"] for g in langs.values())
    tot_ew = sum(g["err_w"] for g in langs.values())
    tot_rc = sum(g["ref_c"] for g in langs.values())
    tot_ec = sum(g["err_c"] for g in langs.values())
    scored = sum(g["scored"] for g in langs.values())
    total = sum(g["n"] for g in langs.values())

    lines = ["# ASR evaluation report (speech-to-text)", "",
             f"Run: {datetime.now():%Y-%m-%d %H:%M}   Clips: {scored} of {total} scored",
             f"Endpoint: {config.NATLAS_BASE_URL or 'not set'}", "",
             f"**Overall WER: {agg_rate(tot_ew, tot_rw)}   Overall CER: {agg_rate(tot_ec, tot_rc)}**",
             "(Lower is better. WER/CER are pooled over all words/characters, so longer "
             "clips count for more.)", "",
             "| Language | Clips scored | WER | CER | Avg time |", "|---|---|---|---|---|"]
    for name, g in sorted(langs.items()):
        avg_t = f"{sum(g['t']) / len(g['t']):.1f} s" if g["t"] else "n/a"
        lines.append(f"| {name} | {g['scored']}/{g['n']} | {agg_rate(g['err_w'], g['ref_w'])} "
                     f"| {agg_rate(g['err_c'], g['ref_c'])} | {avg_t} |")

    lines += ["", "## Per-clip results", "",
              "| Clip | Lang | WER | CER | Reference | Heard |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == "ok":
            lines.append(f"| {r['clip']} | {r['language']} | {pct(r['wer'])} | {pct(r['cer'])} "
                         f"| {r['reference']} | {r['hypothesis']} |")
        else:
            lines.append(f"| {r['clip']} | {r['language']} | — | — | {r['reference']} "
                         f"| _{r['status']}_ |")

    lines += ["", "## How to read this", "",
              "WER counts whole-word mistakes; CER counts character mistakes and so is kinder to "
              "near-misses on spelling and tone marks. Both are normalised (lowercased, punctuation "
              "removed, diacritics kept) before scoring. The test set is small and the clips are short, "
              "so a single wrong word moves the rate a lot — read these as a directional signal, not a "
              "final grade, and expand data/test_sets/manifest.csv with longer, noisier clips to tighten "
              "the estimate."]
    report_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=str(ROOT / "data" / "test_sets" / "manifest.csv"))
    ap.add_argument("--language", help="score only this language code (yo, ha, ig, en)")
    args = ap.parse_args()

    if not config.NATLAS_BASE_URL:
        print("ASR endpoint not configured. Set NATLAS_BASE_URL in .env and start the tunnel, "
              "then rerun.", file=sys.stderr)
        sys.exit(1)

    out = ROOT / "data" / "eval"
    out.mkdir(parents=True, exist_ok=True)
    results_csv = out / "asr_results.csv"
    report_md = out / "asr_report.md"

    manifest = load_manifest(args.manifest)
    rows = []
    for m in manifest:
        code = m["language"].strip().lower()
        if args.language and code != args.language:
            continue
        lang = LANG_NAME.get(code, code)
        ref = m["reference_text"]
        clip = Path(m["audio_path"]).name
        row = {"clip": clip, "language": code, "reference": ref, "hypothesis": "",
               "wer": 0.0, "cer": 0.0, "seconds": "", "status": "ok",
               "audio_condition": m.get("audio_condition", ""), "speaker_id": m.get("speaker_id", "")}

        audio = resolve_audio(m["audio_path"])
        if audio is None:
            row["status"] = "audio file not found"
        elif lang not in asr.ASR_MODELS:
            row["status"] = f"no ASR model for '{code}'"
        else:
            try:
                t = time.perf_counter()
                hyp = asr.transcribe(audio.read_bytes(), lang, audio.name)
                secs = time.perf_counter() - t
                ref_w, hyp_w = normalize(ref).split(), normalize(hyp).split()
                ref_c, hyp_c = list(normalize(ref)), list(normalize(hyp))
                wer, (sw, dw, iw, nw) = rate(ref_w, hyp_w)
                cer, (_, _, _, nc) = rate(ref_c, hyp_c)
                row.update(hypothesis=hyp, wer=wer, cer=cer, seconds=f"{secs:.1f}")
                row["_ref_w"], row["_err_w"] = nw, sw + dw + iw
                row["_ref_c"], row["_err_c"] = nc, round(cer * nc)
                row["_secs"] = secs
            except asr.AsrUnavailable as exc:
                row["status"] = f"error: {exc}"

        rows.append(row)
        tag = (f"WER {pct(row['wer'])}  CER {pct(row['cer'])}" if row["status"] == "ok"
               else row["status"])
        print(f"{row['clip']:<16} {code:<4} {tag}", flush=True)

    fields = ["clip", "language", "reference", "hypothesis", "wer", "cer",
              "seconds", "status", "audio_condition", "speaker_id"]
    with open(results_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    write_report(rows, report_md)
    print(f"\nReport: {report_md}\nResults: {results_csv}")


if __name__ == "__main__":
    main()
