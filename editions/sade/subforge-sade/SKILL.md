---
name: subforge-sade
description: >-
  Zero-dependency Persian (Farsi) subtitle translator skill (SubForge FA — Sade).
  Uses Python 3.10+ standard library only (no pip packages, no FFmpeg, no Whisper).
  Translates English + Arabic (+ optional French) SRT subtitles with plot research first,
  spoken Persian, Arabic singular/plural/gender disambiguation, no speaker prefixes,
  SDH noise removal with song retention, 1-to-1 timeline assembly, clean UTF-8 without BOM + BiDi RTL,
  and single-file output (<Original_EN>.fa.srt).
---

# SubForge FA — Sade (`subforge-sade`)

A lightweight 4-step workflow for translating already-synced English + Arabic (+ optional French) `.srt` subtitles into natural Persian using **only Python 3.10+ standard library**.

> **Zero third-party packages, no FFmpeg, no Whisper required.**
> Need FFT cross-track calibration, Virastar orthography, `bible.json` glossary locking, or 14-gate verification? Use **Virast** or **Parde**.

---

## Rules

1. **Plot Research First:** Look up the film/episode plot, ending, character relationships, and tone before translating cue 1.
2. **Spoken Persian Without Self-Censorship:** Match the tone of the dialogue naturally; translate slang and profanity faithfully instead of copying Arabic track censorship.
3. **No Speaker Prefixes:** Never prepend `نام:` or `نقش:` before dialogue lines. Use `- ` on separate lines when two speakers share a cue.
4. **Arabic Grammar Cross-Check:** Check `ar` for singular vs. plural imperatives (`Stop!` -> `وایسا` vs `وایسین`) and gender.
5. **SDH Noise vs. Songs & Foreign Hardsubs:** Strip pure sound effects (`[SIGHS]`), translate songs (`♪`), keep `<i>` italics, and inspect `fr_hardsubs.json` (`{\an8}` French cues) for omitted foreign dialogue.
6. **1-to-1 Timeline & Single Output File:** Translate every cue ID 1-to-1 and write only `<Original_EN_Name>.fa.srt` in UTF-8 without BOM + `\u202B...\u202C`.

---

## Workflow

### 1. Align & Chunk (`sade_align.py`)
```bash
python "<SKILL_DIR>/scripts/sade_align.py" --en "<master_en.srt>" --ar "<ar.srt>" --fr "<fr.srt>" --out "<work_dir>" --chunk-size 80
```

### 2. Translate Chunks 1-to-1
Read `<work_dir>/chunks/chunk_01.json`, `chunk_02.json`, ... and save translations to `<work_dir>/translations/chunk_XX.json` (`{"1": "...", "2": "..."}`). Keep names consistent and never merge or skip cues.

### 3. Build Output (`sade_build.py`)
```bash
python "<SKILL_DIR>/scripts/sade_build.py" --work "<work_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
```

### 4. Verify 6 Core Checks (`sade_verify.py`)
```bash
python "<SKILL_DIR>/scripts/sade_verify.py" "<target_dir>/<Original_EN_Name>.fa.srt" --en "<master_en.srt>"
```
