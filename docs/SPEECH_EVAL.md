# Speech evaluation — ASR (WER / CER) and TTS (MOS)

This document explains how we measure the quality of the two speech features:

- **ASR** (speech-to-text / "listening") — scored with **Word Error Rate (WER)** and
  **Character Error Rate (CER)**.
- **TTS** (text-to-speech / "speaking") — scored with **Mean Opinion Score (MOS)**.

Both the ASR and TTS models run on the remote GPU service, so the endpoint must be live
(`NATLAS_BASE_URL` / `TTS_BASE_URL` set in `.env`, Lightning tunnel running) before you can run these.

---

## 1. ASR — Word Error Rate and Character Error Rate

### What they mean

Both numbers compare what the model **heard** against the known-correct transcript. **Lower is better;
0% is perfect.**

- **WER** counts mistakes at the **word** level:
  `WER = (substituted + deleted + inserted words) ÷ words in the reference`.
  A WER of 25% means roughly one word in four was wrong.
- **CER** counts the same kinds of mistake at the **character** level. It is gentler on near-misses —
  a single wrong tone mark on an otherwise-correct Yorùbá word barely moves the CER but would count as a
  whole wrong word in WER. For Nigerian languages with heavy diacritics, CER is often the fairer number.

Before scoring, both the reference and the transcript are **normalised** — lowercased, punctuation
removed, spacing collapsed, but **diacritics and tone marks kept** (they carry meaning in Yorùbá and
Hausa). This keeps the score about real errors, not capitalisation or a trailing full stop.

### Where the test data lives

`data/test_sets/manifest.csv` lists each audio clip, its correct transcript, its language, and the
recording condition (clean / noisy). Audio files sit under `data/test_sets/<language>/`.

### How to run it

```
python scripts/evaluate_asr.py                 # score every clip in the manifest
python scripts/evaluate_asr.py --language ha   # one language only
```

Outputs:
- `data/eval/asr_results.csv` — one row per clip (reference, what was heard, WER, CER, time).
- `data/eval/asr_report.md` — per-language summary table plus the per-clip detail.

### Results

> **Status: pending a live run.** The scores below are filled in by running the command above while the
> ASR endpoint is reachable. The format is:

| Language | Clips scored | WER | CER | Avg time |
|---|---|---|---|---|
| Hausa | _tbd_ | _tbd_ | _tbd_ | _tbd_ |
| Yorùbá | _tbd_ | _tbd_ | _tbd_ | _tbd_ |
| Igbo | _tbd_ | _tbd_ | _tbd_ | _tbd_ |

**Caveat:** the current test set is small and the clips are short, so a single wrong word swings the
rate a lot. Treat the numbers as a directional signal and grow `manifest.csv` with longer and noisier
clips (and more speakers) to tighten the estimate.

---

## 2. TTS — Mean Opinion Score

### What it means

MOS is the **average score real listeners give the synthetic voice** on a 1-to-5 scale. **Higher is
better.** It is the standard measure of how natural text-to-speech sounds, and it is **subjective by
design** — there is no honest way to compute it without people, so we run a small **listening test**.

| Score | Meaning |
|---|---|
| 5 | Excellent — completely natural |
| 4 | Good — natural, minor issues |
| 3 | Fair — understandable but clearly synthetic |
| 2 | Poor — hard to follow |
| 1 | Bad — unintelligible |

We collect two scores per clip: **naturalness** (how human it sounds) and **intelligibility** (how
clearly you can understand it). MOS is the average of the naturalness scores.

### How to run it

**Step 1 — generate the samples.** Reads the fixed sentence set (`data/eval/tts_sentences.csv`), has the
TTS endpoint speak each line, and writes a blank ratings sheet:

```
python scripts/generate_tts_samples.py
```

This produces audio in `data/eval/tts_samples/` and a sheet at `data/eval/mos_ratings_template.csv`.
(Igbo is skipped automatically — there is no reliable Igbo TTS model.)

**Step 2 — collect ratings.** Give each listener a copy of the template. They listen to each clip, write
their `rater_id`, and score `naturalness_1to5` and `intelligibility_1to5`. For a credible result use
**five or more listeners**, the same playback device/volume for everyone, and don't tell them which
language model produced which clip.

**Step 3 — combine and score.** Paste every listener's filled rows into a single
`data/eval/mos_ratings.csv` (same columns as the template), then:

```
python scripts/score_mos.py
```

This writes `data/eval/mos_report.md` with the MOS per language, a 95% confidence interval (wider = fewer
ratings = less certain), and the intelligibility average.

### Results

> **Status: pending a listening test.** Run the three steps above to fill this in. The format is:

| Language | MOS (naturalness) | 95% CI | Intelligibility | Ratings |
|---|---|---|---|---|
| English | _tbd_ | _tbd_ | _tbd_ | _tbd_ |
| Hausa | _tbd_ | _tbd_ | _tbd_ | _tbd_ |
| Yorùbá | _tbd_ | _tbd_ | _tbd_ | _tbd_ |

**Caveat:** MOS depends on who rated and how many, so a small panel is only indicative, and scores from
different sentence sets or listener groups are not directly comparable.

---

## 3. Honest summary for the presentation

- **ASR is measured objectively** (WER/CER) against reference transcripts — the number is reproducible by
  anyone who runs the script against the same clips.
- **TTS is measured by human judgement** (MOS) because naturalness has no objective formula — this is the
  accepted industry method, not a shortcut.
- Both depend on the remote GPU endpoint being live, and both rest on **small test sets** we built
  ourselves, so they are a snapshot, not a guarantee. The scripts make it easy to re-run as the test sets
  grow.
