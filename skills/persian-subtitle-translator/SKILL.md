---
name: persian-subtitle-translator
description: >-
  Studio-grade Persian (Farsi) movie and series subtitle localization, dual-engine
  acoustic synchronization, Virastar typography, and 14-gate QA skill (SubForge FA v1.0.0).
  Use whenever the user asks to translate, localize, sync, audit, or repair subtitles
  (SRT, ASS, VTT) into Persian, or when working with movie/TV season folders containing
  video files or English, Arabic, French, or Persian subtitle tracks.
  Enforces: (0) pre-translation narrative/character research + dual-engine VAD/Whisper
  acoustic sync & MKV embedded stream inspection, (1) zero-drop workpack preparation
  with FFT AR/FR calibration, trust-gated foreign hardsub recovery, surgical SDH
  filtering with song preservation, and locked bible.json glossary/pronoun matrix,
  (2) <=60-cue micro-chunk transcreation in colloquial spoken Persian with zero
  self-censorship, zero speaker prefixes, and real-time <50ms validate-chunk checks,
  (3) deterministic 1-to-1 assembly with Virastar orthography, Persian linguistic line
  balancing, and Clean UTF-8 without BOM + BiDi RTL output, (4) 14-gate Studio QA +
  Pass 2 Sub-Editor Polish, and (5) strict single-file output (<Original_EN>.fa.srt).
---

# SubForge FA — Persian Subtitle Localization & Sync Skill

This skill implements a deterministic **6-Phase Studio Localization Pipeline** powered by portable Python scripts inside `scripts/` (also installable as the `subforge` CLI via `pip install subforge-fa`):

- `scripts/sync_audio.py` — MKV/MP4 stream inspector, embedded subtitle extractor, and Dual-Engine Acoustic Sync (`vad` Zero-ML ~3s bandpass FFT sync + `whisper` 5-point word-level probe + `--repair-piecewise` cut locator).
- `scripts/prepare_workpack.py` — Multi-format ingest (`.srt`/`.vtt`/`.ass`), encoding auto-detector (`UTF-8`/`UTF-16`/`cp1256`/`cp1252`), surgical SDH/song classifier, OCR cleanup, FFT AR/FR calibration with Trust Gate & 4-quarter cut check, foreign hardsub recovery, `bible_seed.json` extractor, and `<=60`-cue micro-chunker.
- `scripts/validate_chunk.py` — Real-time `<50ms` per-chunk validator + workpack resume dashboard (`--status`).
- `scripts/build_subtitle.py` — Strict ID-joined 1-to-1 assembler with completeness lock, Virastar Persian normalizer, linguistic line balancer, dual-layer `{\an8}` overlap awareness, optional `--comfort-timing`, and Clean UTF-8 (no BOM) `.srt`/`.vtt`/`.ass` export.
- `scripts/verify_subtitles.py` — **14-Gate Studio QA Engine** + Composite `0–100` Studio Score + `qa_review.md` / JSON report.
- `scripts/repair_subtitle.py` — Standalone Subtitle Doctor for fixing existing messy Persian subtitles.
- `scripts/batch_series.py` — Multi-episode TV season orchestrator (`SxxExx` auto-discovery + shared Series Bible).
- `scripts/subforge_cli.py` — Unified CLI (`subforge <command> ...`).
- `references/localization-playbook.md` — 10/10 Persian subtitle craft & player compatibility manual.
- `references/bible-template.json` — Canonical schema for `bible.json`.

> [!IMPORTANT]
> Read [references/localization-playbook.md](./references/localization-playbook.md) before Phase 2 translation.
> On Windows PowerShell, invoke Python as `python` (not `python3`). Keep all temporary workpacks in a separate scratch/work directory — **never** leave temp files or duplicate `.fa.srt` copies in the user's movie folder.

---

## Core Non-Negotiable Invariants

1. **Natural Spoken Persian & Zero Translationese (`فارسی محاوره‌ای روان`):**
   Write natural, punchy colloquial Persian matching the film's genre and character voices. Never insert bracketed `[...]` or parenthetical `(...)` translator explanations inside dialogue.
2. **Zero Self-Censorship (`بدون سانسور`):**
   Profanity, street slang, and explicit humor must carry their full dramatic weight in authentic spoken Persian. **Never** inherit censorship from Arabic reference tracks.
3. **Zero Speaker Name Prefixes (`حذف نام گویندگان`):**
   Never prepend character names or roles (`جان:`, `گارسون:`, `John:`). For two speakers in one cue, place each on its own line starting with `- `.
4. **Arabic & French Cross-Auditing (`ابهام‌زدایی و بازیابی هاردساب`):**
   Use the calibrated Arabic track for singular/plural imperatives (`Stop!` = `وایسا` vs `وایسین`), gender, and kinship; use calibrated French (`{\an8}`/`{\a6}`) + Arabic tracks to recover hardsubbed foreign-language dialogue omitted by English softsubs.
5. **SDH Noise Removal vs. Song & Tag Preservation (`پالایش SDH و حفظ ترانه‌ها`):**
   Strip non-dialogue sound effects (`[GUNSHOT]`, `[SIGHS]`), while **always** translating sung lyrics (`♪ ... ♪`) and retaining off-screen/radio/thought italics (`<i>...</i>`) and top-screen captions (`{\an8}`).
6. **Zero Dropped Cues & Strict 1-to-1 Timeline (`عدم لغزش و عدم حذف دیالوگ`):**
   Translate every non-SDH cue 1-to-1 by immutable ID — never merge two cues into one block, and never skip a cue.
7. **Strict Single-File Output (`تک‌فایل خروجی نهایی`):**
   Produce **strictly ONE file** in the target movie folder named `<Original_English_Name>.fa.srt` (exact stem of the English master subtitle + `.fa.srt`), encoded in **Clean UTF-8 without BOM** with `\u202B...\u202C` BiDi RTL embedding on every line.

---

## The 6-Phase Studio Pipeline

Let `$SCRIPTS` be `<SKILL_DIR>/scripts` (or use `subforge <command>` directly if installed).

### Phase 0: Pre-Translation Research & Acoustic Sync Lock
1. **Narrative & Character Research (Mandatory):**
   Search IMDb/Wikipedia/web for the full plot, twists/ending, character kinship/hierarchy, era/slang, and tone before translating a single line.
2. **Acoustic Video Sync Check (When Video File Exists):**
   - Inspect MKV/MP4 streams first (an embedded English subtitle inside the container is often already synced):
     ```bash
     python "$SCRIPTS/subforge_cli.py" inspect "<movie.mkv>"
     ```
     Extract an embedded track if needed:
     ```bash
     python "$SCRIPTS/subforge_cli.py" extract-sub --video "<movie.mkv>" --sub-index 0 --out "<workpack_dir>/extracted_en.srt"
     ```
   - Verify acoustic sync against spoken audio (`--mode auto` uses Whisper if installed, or Zero-ML `vad` otherwise):
     ```bash
     python "$SCRIPTS/subforge_cli.py" sync --video "<movie.mkv>" --srt "<master_en.srt>" --mode auto --apply --out "<workpack_dir>/master_en.synced.srt" --report "<workpack_dir>/sync_report.json"
     ```
   - If `status` is `PIECEWISE_CUT_JUMP`, re-run with `--mode whisper --repair-piecewise --apply` to localize the cut point via binary search, or extract the embedded subtitle track.

### Phase 1: Workpack Generation & Locked `bible.json`
1. Generate the zero-drop workpack:
   ```bash
   python "$SCRIPTS/subforge_cli.py" prepare --en "<master_en.srt>" --ar "<ar.srt>" --fr "<fr.srt>" --en-sdh "<optional_sdh.srt>" --out "<workpack_dir>" --chunk-size 60
   ```
   *(For a full TV season directory with `SxxExx` files, run `subforge batch prepare --dir "<season_dir>" --out "<season_workpack_dir>"`.)*
2. Inspect `dropped_audit.json` and calibration `matched_ratio` / `trusted` status.
3. Read `<workpack_dir>/bible_seed.json` and save finalized `<workpack_dir>/bible.json` (matching [references/bible-template.json](./references/bible-template.json)) locking **one Persian spelling**, `aliases`, `forbidden` variants, `characters`, and `pronoun_matrix` (`تو` vs `شما`).

### Phase 2: Micro-Chunk Translation (≤60 Cues) + Real-Time Validation
1. Read `chunks/chunk_01.json`, `chunk_02.json`, ... directly with file reading (never dump Persian/Arabic text to Windows console).
2. Translate every cue 1-to-1 into `<workpack_dir>/translations/chunk_XX.json` (`{"1": "...", "2": "..."}`), obeying `context_before_readonly`, `context_after_readonly`, `char_budget`, `flags`, `bible.json`, and [references/localization-playbook.md](./references/localization-playbook.md).
3. **Validate immediately after EVERY chunk (<50ms):**
   ```bash
   python "$SCRIPTS/subforge_cli.py" validate-chunk --workpack "<workpack_dir>" --chunk 1
   ```
   Fix any reported hard errors immediately before moving to chunk 2. Check progress anytime with:
   ```bash
   python "$SCRIPTS/subforge_cli.py" status --workpack "<workpack_dir>"
   ```

### Phase 3: Deterministic Build & 14-Gate Studio QA
1. Assemble `<Original_EN_Name>.fa.srt` (refuses to build if any cue is missing, empty, or duplicated):
   ```bash
   python "$SCRIPTS/subforge_cli.py" build --workpack "<workpack_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
   ```
2. Run the 14-Gate Studio QA Verifier:
   ```bash
   python "$SCRIPTS/subforge_cli.py" verify "<target_dir>/<Original_EN_Name>.fa.srt" --workpack "<workpack_dir>" --report "<workpack_dir>/qa_review.md"
   ```

### Phase 4: Mandatory Pass 2 — Sub-Editor Polish
1. Read `<workpack_dir>/qa_review.md`.
2. Fix **100% of HARD ERRORS** (`G1`–`G10`, including any `DRIFT_CLUSTER`, `ENTITY_DROP`, `GLOSSARY_FORBIDDEN`, `SPEAKER_PREFIX`, `TRANSLATOR_NOTES`).
3. Polish warnings (`G9` high CPS / long lines, `G12` orthography, `G13` register/Latin leaks, `G14` flash/stuck cues) and review chunk seams.
4. Re-run `build` and `verify` until **0 HARD ERRORS** and Studio Score ≥ **95/100** (or `--strict` passes).

### Phase 5: Single-File Clean Delivery
1. Confirm the target movie directory contains **strictly ONE `.fa.srt` file** named `<Original_English_Name>.fa.srt`.
2. Confirm zero temporary scripts or workpack folders exist inside the movie directory.
3. Deliver a concise summary of the output path, cue count, sync/recovery notes, and 14-Gate Studio Score.

---

## Standalone Subtitle Doctor (`repair`)
To clean, re-time, convert FPS (`25 -> 23.976`), balance lines, fix ZWNJ/Arabic chars, and add player-safe BiDi to an existing broken Persian subtitle:
```bash
python "$SCRIPTS/subforge_cli.py" repair --in "<messy.fa.srt>" --out "<clean.fa.srt>" --fps-from 25 --fps-to 23.976 --comfort-timing
```
