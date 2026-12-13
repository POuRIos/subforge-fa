---
name: subforge-fa-classic
description: >-
  Lightweight, zero-dependency Persian (Farsi) subtitle translator skill (SubForge FA — Classic Edition).
  Uses Python 3.10+ standard library ONLY (no pip installs, no FFmpeg, no Whisper).
  Translates English + Arabic (+ optional French) SRT subtitles with pre-translation plot research,
  natural colloquial Persian, zero self-censorship, Arabic singular/plural/gender disambiguation,
  no speaker prefixes, SDH noise removal with song preservation, 1-to-1 timeline assembly,
  Clean UTF-8 without BOM + BiDi RTL, and single-file output (<Original_EN>.fa.srt).
---

# SubForge FA — Classic Edition (`subforge-fa-classic`)

A fast, zero-dependency 4-step workflow for translating English + Arabic (+ optional French) `.srt` subtitles into natural Persian using **only Python 3.10+ standard library**.

> **No external libraries, no FFmpeg, no Whisper required.**
> Need FFT AR/FR calibration, Virastar typography, `bible.json` glossary locking, and 14-gate anti-hallucination QA? Use **Studio** or **Cinema** edition.

---

## Non-Negotiable Rules

1. **Plot Research First:** Research the movie/episode plot, ending, character relationships, and tone before translating cue 1.
2. **Colloquial Persian & Zero Self-Censorship:** Use natural spoken Persian matching the genre; translate profanity and slang faithfully without softening or inheriting Arabic censorship.
3. **Zero Speaker Prefixes:** Never prepend `نام:` or `نقش:` before dialogue lines. Use `- ` on separate lines for two speakers.
4. **Arabic Grammar Disambiguation:** Cross-check `ar` for singular vs. plural imperatives (`Stop!` → `وایسا` vs `وایسین`) and gender.
5. **SDH Noise vs. Songs & Foreign Hardsubs:** Strip pure sound effects (`[SIGHS]`), translate songs (`♪`), preserve `<i>` italics, and check `fr_hardsubs.json` (`{\an8}` French cues) for omitted foreign dialogue.
6. **Strict 1-to-1 Timeline & Single Output File:** Translate every cue ID 1-to-1 and deliver **only one file** `<Original_EN_Name>.fa.srt` in Clean UTF-8 without BOM + `\u202B...\u202C`.

---

## 4-Step Workflow

### Step 1: Align & Chunk (`classic_align.py`)
```bash
python "<SKILL_DIR>/scripts/classic_align.py" --en "<master_en.srt>" --ar "<ar.srt>" --fr "<fr.srt>" --out "<work_dir>" --chunk-size 80
```

### Step 2: Translate Chunks 1-to-1
Read `<work_dir>/chunks/chunk_01.json`, `chunk_02.json`, ... directly and save translations to `<work_dir>/translations/chunk_XX.json` (`{"1": "...", "2": "..."}`). Keep character names consistent and never merge or skip cues.

### Step 3: Build Single Output (`classic_build.py`)
```bash
python "<SKILL_DIR>/scripts/classic_build.py" --work "<work_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
```

### Step 4: Verify 6 Core Gates (`classic_verify.py`)
```bash
python "<SKILL_DIR>/scripts/classic_verify.py" "<target_dir>/<Original_EN_Name>.fa.srt" --en "<master_en.srt>"
```
