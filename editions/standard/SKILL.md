---
name: persian-subtitle-standard
description: >-
  Mid-tier studio Persian (Farsi) subtitle localization & 14-gate QA skill (SubForge FA — Standard Edition).
  Subtitle-only engine (NO FFmpeg, NO Whisper, NO video file required).
  Requires only lightweight Python libs (numpy, scipy, charset-normalizer).
  Enforces: (0) pre-translation plot & character research, (1) zero-drop workpack preparation
  with FFT AR/FR calibration, Trust Gate & 4-quarter cut check, foreign hardsub recovery,
  surgical SDH filtering with song preservation, and locked bible.json glossary/pronoun matrix,
  (2) <=60-cue micro-chunk transcreation in colloquial spoken Persian with zero self-censorship,
  zero speaker prefixes, and real-time <50ms validate-chunk checks, (3) deterministic 1-to-1
  assembly with Virastar typography, linguistic line balancing, and Clean UTF-8 without BOM + BiDi RTL,
  (4) 14-gate Studio QA + Pass 2 Polish, and (5) strict single-file output (<Original_EN>.fa.srt).
---

# SubForge FA — Standard Edition (`persian-subtitle-standard`)

This is the **Subtitle-Only Studio Engine** — ideal when you have subtitle files (`.srt`, `.vtt`, `.ass`) without needing video/audio acoustic probing (`FFmpeg` / `Whisper` are **not** required).

- `scripts/prepare_workpack.py` — Multi-format ingest, encoding auto-detect, surgical SDH/song classifier, OCR cleanup, FFT AR/FR calibration with Trust Gate & 4-quarter cut check, foreign hardsub recovery, `bible_seed.json` extractor, and `<=60`-cue micro-chunker.
- `scripts/validate_chunk.py` — Real-time `<50ms` per-chunk validator & `--status` dashboard.
- `scripts/build_subtitle.py` — 1-to-1 assembler with Virastar orthography, Persian linguistic line balancer, dual-layer `{\an8}` overlap handling, optional `--comfort-timing`, and `.srt`/`.vtt`/`.ass` export.
- `scripts/verify_subtitles.py` — **14-Gate Studio QA** + Composite `0–100` Studio Score.
- `scripts/repair_subtitle.py` — Standalone Subtitle Doctor (`repair`).
- `scripts/batch_series.py` — TV Series Season orchestrator (`batch`).
- `scripts/standard_cli.py` — Unified CLI (`python scripts/standard_cli.py <command> ...`).

> [!IMPORTANT]
> Read [references/localization-playbook.md](./references/localization-playbook.md) before Phase 2 translation.
> On Windows PowerShell, invoke Python as `python` (not `python3`). Keep temporary workpacks outside the movie folder.
> *(Need acoustic sync against a `.mkv`/`.mp4` video file or MKV embedded stream extraction? Use **Edition 3: Ultimate**.)*

---

## Core Non-Negotiable Invariants
1. **Colloquial Spoken Persian & Zero Translationese:** Authentic spoken Persian matching character voices; never insert `[...]` or `(...)` translator notes.
2. **Zero Self-Censorship:** Keep profanity, slang, and explicit humor faithful to English; never inherit Arabic track censorship.
3. **Zero Speaker Name Prefixes:** Never prepend `نام:` / `نقش:`. Place two speakers on separate lines with `- `.
4. **Arabic & French Cross-Auditing:** Use calibrated AR for singular/plural/gender and calibrated FR/AR gaps for foreign hardsubs.
5. **SDH Noise vs. Songs & Tags:** Strip `[SIGHS]`/`[GUNSHOT]`, translate `♪` songs, preserve `<i>` and `{\an8}`.
6. **Zero Dropped Cues & Strict Single-File Output:** Translate every cue 1-to-1 and emit strictly ONE file `<Original_EN_Name>.fa.srt` (Clean UTF-8 without BOM + `\u202B...\u202C`).

---

## The 5-Phase Subtitle-Only Studio Pipeline

Let `$CLI` be `<SKILL_DIR>/scripts/standard_cli.py`.

### Phase 0: Pre-Translation Narrative & Character Research
Search IMDb/Wikipedia/web for the full plot, ending/twists, character relationships, era/slang, and tone before translating cue 1.

### Phase 1: Workpack Generation & Locked `bible.json`
```bash
python "$CLI" prepare --en "<master_en.srt>" --ar "<ar.srt>" --fr "<fr.srt>" --en-sdh "<optional_sdh.srt>" --out "<workpack_dir>" --chunk-size 60
```
Inspect `dropped_audit.json` and `calibration`, then lock `<workpack_dir>/bible.json` from `bible_seed.json` using [references/bible-template.json](./references/bible-template.json).

### Phase 2: Micro-Chunk Translation (≤60 Cues) + Real-Time Validation
Translate `chunks/chunk_XX.json` into `translations/chunk_XX.json` (`{"1": "..."}`), then immediately validate every chunk:
```bash
python "$CLI" validate-chunk --workpack "<workpack_dir>" --chunk 1
python "$CLI" status --workpack "<workpack_dir>"
```

### Phase 3: Deterministic Build & 14-Gate Studio QA
```bash
python "$CLI" build --workpack "<workpack_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
python "$CLI" verify "<target_dir>/<Original_EN_Name>.fa.srt" --workpack "<workpack_dir>" --report "<workpack_dir>/qa_review.md"
```

### Phase 4: Mandatory Pass 2 Polish & Single-File Delivery
Fix 100% of HARD ERRORS and polish warnings from `qa_review.md`, re-build and re-verify until Studio Score ≥ 95/100, and verify only `<Original_EN_Name>.fa.srt` is in the movie folder.

---

## Bonus Tools
- **Subtitle Doctor:** `python "$CLI" repair --in "<messy.fa.srt>" --out "<clean.fa.srt>" --fps-from 25 --fps-to 23.976 --comfort-timing`
- **TV Series Season:** `python "$CLI" batch prepare --dir "<season_dir>" --out "<season_wp>"`
