---
name: subforge-virast
description: >-
  Subtitle-only Persian (Farsi) localization and 14-gate QA skill (SubForge FA — Virast).
  No FFmpeg, no Whisper, and no video file required.
  Requires only numpy, scipy, and charset-normalizer.
  Enforces: (0) pre-translation plot & character research, (1) workpack preparation with FFT
  AR/FR calibration, trust gate, 4-quarter cut check, foreign hardsub recovery, SDH filtering
  with song preservation, and locked bible.json glossary, (2) <=60-cue chunk translation in
  spoken Persian with real-time <50ms validate-chunk checks, (3) 1-to-1 assembly with Virastar
  ZWNJ, line balancing, and Clean UTF-8 without BOM + BiDi RTL, (4) 14-gate QA + Pass 2 polish,
  and (5) single-file output (<Original_EN>.fa.srt).
---

# SubForge FA — Virast (`subforge-virast`)

The **subtitle-only editing edition**—built for workflows that work from `.srt`, `.vtt`, or `.ass` files without video/audio probing (`FFmpeg` and `Whisper` are **not** needed).

- `scripts/prepare_workpack.py` — Multi-format ingest, encoding detection, SDH/song classification, OCR cleanup, FFT AR/FR calibration with trust gate & 4-quarter cut check, foreign hardsub recovery, `bible_seed.json`, and `<=60`-cue chunks.
- `scripts/validate_chunk.py` — `<50ms` per-chunk validator & `--status` progress view.
- `scripts/build_subtitle.py` — 1-to-1 assembler with Virastar orthography, linguistic line balancer, `{\an8}` overlap handling, optional `--comfort-timing`, and `.srt`/`.vtt`/`.ass` export.
- `scripts/verify_subtitles.py` — **14-Gate QA** + `0–100` score.
- `scripts/repair_subtitle.py` — Standalone cleanup (`repair`).
- `scripts/batch_series.py` — TV Series season orchestrator (`batch`).
- `scripts/virast_cli.py` — Unified CLI (`python scripts/virast_cli.py <command> ...`).

> [!IMPORTANT]
> Read [references/localization-playbook.md](./references/localization-playbook.md) before Phase 2 translation.
> On Windows PowerShell, invoke Python as `python` (not `python3`). Keep temporary workpacks outside the movie folder.
> *(Need acoustic sync against a `.mkv`/`.mp4` video file or MKV stream extraction? Use **Parde**.)*

---

## Core Rules
1. **Natural Spoken Persian:** Match character voices and genre; never insert `[...]` or `(...)` translator notes.
2. **No Self-Censorship:** Keep slang and profanity faithful to English; never inherit Arabic track censorship.
3. **No Speaker Prefixes:** Never prepend `نام:` / `نقش:`. Place two speakers on separate lines with `- `.
4. **Arabic & French Cross-Checks:** Use calibrated AR for singular/plural/gender and calibrated FR/AR gaps for foreign hardsubs.
5. **SDH Noise vs. Songs & Tags:** Strip `[SIGHS]`/`[GUNSHOT]`, translate `♪` songs, keep `<i>` and `{\an8}`.
6. **1-to-1 Parity & Single Output File:** Translate every cue 1-to-1 and write only `<Original_EN_Name>.fa.srt` (UTF-8 without BOM + `\u202B...\u202C`).

---

## Pipeline

Let `$CLI` be `<SKILL_DIR>/scripts/virast_cli.py`.

### Phase 0: Plot & Character Research
Look up the full plot, ending, character relationships, era, and tone before translating cue 1.

### Phase 1: Workpack & Locked `bible.json`
```bash
python "$CLI" prepare --en "<master_en.srt>" --ar "<ar.srt>" --fr "<fr.srt>" --en-sdh "<optional_sdh.srt>" --out "<workpack_dir>" --chunk-size 60
```
Inspect `dropped_audit.json` and `calibration`, then lock `<workpack_dir>/bible.json` from `bible_seed.json` using [references/bible-template.json](./references/bible-template.json).

### Phase 2: Chunk Translation (≤60 Cues) + Validation
Translate `chunks/chunk_XX.json` into `translations/chunk_XX.json` (`{"1": "..."}`), then validate right away:
```bash
python "$CLI" validate-chunk --workpack "<workpack_dir>" --chunk 1
python "$CLI" status --workpack "<workpack_dir>"
```

### Phase 3: Build & 14-Gate QA
```bash
python "$CLI" build --workpack "<workpack_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
python "$CLI" verify "<target_dir>/<Original_EN_Name>.fa.srt" --workpack "<workpack_dir>" --report "<workpack_dir>/qa_review.md"
```

### Phase 4: Pass 2 Polish & Single-File Delivery
Fix all hard errors and polish warnings from `qa_review.md`, re-build and re-verify until Score ≥ 95/100, and verify only `<Original_EN_Name>.fa.srt` is in the movie folder.

---

## Additional Commands
- **Repair existing subtitle:** `python "$CLI" repair --in "<messy.fa.srt>" --out "<clean.fa.srt>" --fps-from 25 --fps-to 23.976 --comfort-timing`
- **TV season batch:** `python "$CLI" batch prepare --dir "<season_dir>" --out "<season_wp>"`
