"""Generate spoken samples for the TTS listening test (MOS).

Reads the sentence set in data/eval/tts_sentences.csv, asks the TTS endpoint to
speak each line, saves the audio, and writes an empty ratings sheet for listeners
to fill in. Run from the project root:

    python scripts/generate_tts_samples.py

Needs the TTS endpoint live (TTS_BASE_URL or NATLAS_BASE_URL in .env, and the
Lightning tunnel running serve_all.py). Audio: data/eval/tts_samples/<id>.wav
Ratings sheet to hand to listeners: data/eval/mos_ratings_template.csv

Then: each listener copies the template, fills their scores, and you combine the
filled sheets into data/eval/mos_ratings.csv and run scripts/score_mos.py.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import config, tts  # noqa: E402

SENTENCES = ROOT / "data" / "eval" / "tts_sentences.csv"
SAMPLE_DIR = ROOT / "data" / "eval" / "tts_samples"
TEMPLATE = ROOT / "data" / "eval" / "mos_ratings_template.csv"


def main():
    base = config.TTS_BASE_URL or config.NATLAS_BASE_URL
    if not base:
        print("TTS endpoint not configured. Set TTS_BASE_URL or NATLAS_BASE_URL in .env and "
              "start the tunnel, then rerun.", file=sys.stderr)
        sys.exit(1)

    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    with open(SENTENCES, encoding="utf-8") as f:
        sentences = list(csv.DictReader(f))

    made = []
    for s in sentences:
        sid, lang, text = s["id"], s["language"].strip().lower(), s["text"]
        out = SAMPLE_DIR / f"{sid}.wav"
        try:
            audio = tts.synthesize(text, lang)
            out.write_bytes(audio)
            made.append(s)
            print(f"ok    {sid:<6} {lang:<8} {out.relative_to(ROOT)}", flush=True)
        except tts.TtsUnavailable as exc:
            print(f"skip  {sid:<6} {lang:<8} {exc}", flush=True)   # e.g. igbo not available

    # Empty ratings sheet: one row per sample, blank scores for a listener to fill.
    with open(TEMPLATE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rater_id", "sample_id", "language", "text",
                    "naturalness_1to5", "intelligibility_1to5", "notes"])
        for s in made:
            w.writerow(["", s["id"], s["language"].strip().lower(), s["text"], "", "", ""])

    print(f"\n{len(made)} samples in {SAMPLE_DIR.relative_to(ROOT)}")
    print(f"Ratings sheet: {TEMPLATE.relative_to(ROOT)}")
    print("Give each listener a copy, have them fill rater_id + scores (1-5), then combine the "
          "filled sheets into data/eval/mos_ratings.csv and run scripts/score_mos.py.")


if __name__ == "__main__":
    main()
