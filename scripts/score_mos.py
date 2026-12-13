"""Compute Mean Opinion Score (MOS) for the TTS voices from listener ratings.

Reads the filled ratings in data/eval/mos_ratings.csv (combine every listener's
sheet into this one file first), then averages the 1-5 scores per language.
Run from the project root:

    python scripts/score_mos.py

MOS is the mean of the naturalness scores. We also report intelligibility, the
spread (standard deviation), the number of ratings, and a 95% confidence interval
so you can see how solid each average is. Report: data/eval/mos_report.md

Scale (ITU-T P.800): 5 Excellent, 4 Good, 3 Fair, 2 Poor, 1 Bad.
"""
import csv
import math
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RATINGS = ROOT / "data" / "eval" / "mos_ratings.csv"
REPORT = ROOT / "data" / "eval" / "mos_report.md"


def stats(values):
    """Return (mean, std, n, 95% half-width) for a list of numbers."""
    n = len(values)
    if n == 0:
        return 0.0, 0.0, 0, 0.0
    mean = sum(values) / n
    if n == 1:
        return mean, 0.0, 1, 0.0
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    std = math.sqrt(var)
    half = 1.96 * std / math.sqrt(n)            # normal approximation
    return mean, std, n, half


def fnum(x):
    return f"{x:.2f}"


def main():
    if not RATINGS.exists():
        print(f"No ratings file at {RATINGS}.\nGenerate samples with "
              "scripts/generate_tts_samples.py, collect the filled sheets, and combine them into "
              "data/eval/mos_ratings.csv (same columns as the template).", file=sys.stderr)
        sys.exit(1)

    with open(RATINGS, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("naturalness_1to5") or "").strip()]
    if not rows:
        print("Ratings file has no filled-in scores yet.", file=sys.stderr)
        sys.exit(1)

    by_lang = {}
    raters, samples = set(), set()
    for r in rows:
        lang = r["language"].strip().lower()
        g = by_lang.setdefault(lang, {"nat": [], "intel": []})
        try:
            g["nat"].append(float(r["naturalness_1to5"]))
            if (r.get("intelligibility_1to5") or "").strip():
                g["intel"].append(float(r["intelligibility_1to5"]))
        except ValueError:
            continue
        raters.add((r.get("rater_id") or "").strip())
        samples.add(r.get("sample_id", ""))

    all_nat = [v for g in by_lang.values() for v in g["nat"]]
    o_mean, o_std, o_n, o_half = stats(all_nat)

    lines = ["# TTS evaluation report (Mean Opinion Score)", "",
             f"Run: {datetime.now():%Y-%m-%d %H:%M}   "
             f"Listeners: {len([r for r in raters if r])}   "
             f"Samples: {len(samples)}   Ratings: {len(rows)}", "",
             f"**Overall MOS (naturalness): {fnum(o_mean)} ± {fnum(o_half)} out of 5**",
             "(Higher is better. ± is the 95% confidence interval — a wider band means fewer "
             "ratings and a less certain average.)", "",
             "| Language | MOS (naturalness) | 95% CI | Intelligibility | Ratings |",
             "|---|---|---|---|---|"]
    for lang in sorted(by_lang):
        g = by_lang[lang]
        mean, std, n, half = stats(g["nat"])
        imean, _, inn, _ = stats(g["intel"])
        intel = f"{fnum(imean)}" if inn else "n/a"
        lines.append(f"| {lang} | {fnum(mean)} | ±{fnum(half)} | {intel} | {n} |")

    lines += ["", "## Scale", "",
              "| Score | Meaning |", "|---|---|",
              "| 5 | Excellent — completely natural |", "| 4 | Good — natural, minor issues |",
              "| 3 | Fair — understandable but clearly synthetic |",
              "| 2 | Poor — hard to follow |", "| 1 | Bad — unintelligible |", "",
              "## How to read this", "",
              "MOS is subjective by design: it is the average of what real listeners thought, so it "
              "depends on who rated and how many. Treat a small panel as indicative. For a stronger "
              "result, use more listeners (five or more), more sentences per language, and keep the "
              "same playback conditions for everyone. Scores are not comparable across different "
              "sentence sets or listener groups."]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Overall MOS: {fnum(o_mean)} ± {fnum(o_half)}  (n={o_n})")
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
