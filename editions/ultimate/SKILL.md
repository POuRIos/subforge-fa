---
name: persian-subtitle-ultimate
description: >-
  Complete cinema studio Persian (Farsi) subtitle localization, dual-engine acoustic video/audio
  synchronization, Virastar typography, and 14-gate QA skill (SubForge FA — Ultimate Edition).
  Includes everything in Standard PLUS FFmpeg/FFprobe MKV embedded subtitle extraction,
  3-second Zero-ML VAD bandpass FFT audio sync, 5-point Whisper word-level acoustic probe,
  and binary-search cut-jump localization (--repair-piecewise) for Theatrical vs. Unrated editions.
---

# SubForge FA — Ultimate Edition (`persian-subtitle-ultimate`)

This is the **Full Cinema Studio Engine** combining everything in Standard with **Dual-Engine Acoustic Video/Audio Synchronization** (`sync_audio.py`) so subtitles are acoustically locked to the exact video file before translation even begins.

- `scripts/sync_audio.py` — MKV/MP4 stream inspector (`inspect`), embedded subtitle extractor (`extract-sub`), Zero-ML FFmpeg bandpass VAD sync (`--mode vad`), and 5-point Whisper word-level probe + binary-search cut locator (`--mode whisper --repair-piecewise`).
- `scripts/prepare_workpack.py` — Multi-format ingest, FFT AR/FR calibration + Trust Gate + 4-quarter cut check, foreign hardsub recovery, `bible_seed.json`, and `<=60`-cue micro-chunks.
- `scripts/validate_chunk.py` — Real-time `<50ms` per-chunk validator & `--status` dashboard.
- `scripts/build_subtitle.py` — 1-to-1 builder with Virastar orthography, linguistic line balancer, dual-layer `{\an8}` handling, `--comfort-timing`, and `.srt`/`.vtt`/`.ass` export.
- `scripts/verify_subtitles.py` — **14-Gate Studio QA** + Composite `0–100` Studio Score.
- `scripts/repair_subtitle.py` & `scripts/batch_series.py` — Subtitle Doctor & TV Series Season orchestrator.
- `scripts/subforge_cli.py` — Unified CLI (`python scripts/subforge_cli.py <command> ...` or `subforge <command> ...`).

> [!IMPORTANT]
> Read [references/localization-playbook.md](./references/localization-playbook.md) before Phase 2 translation.
> On Windows PowerShell, invoke Python as `python` (not `python3`). Requires `ffmpeg` & `ffprobe` on `PATH` for video/audio sync (`openai-whisper` optional for word-level probing).

---

## The 6-Phase Ultimate Studio Pipeline

Let `$CLI` be `<SKILL_DIR>/scripts/subforge_cli.py`.

### Phase 0: Plot Research & Acoustic Video Sync Lock
1. Search IMDb/Wikipedia/web for full plot, ending/twists, character kinship, era/slang, and tone.
2. Inspect embedded streams inside `.mkv`/`.mp4` (often already perfectly synced):
   ```bash
   python "$CLI" inspect "<movie.mkv>"
   python "$CLI" extract-sub --video "<movie.mkv>" --sub-index 0 --out "<workpack_dir>/extracted_en.srt"
   ```
3. Verify acoustic sync against spoken audio (`--mode auto` uses Whisper if installed, else Zero-ML `vad`):
   ```bash
   python "$CLI" sync --video "<movie.mkv>" --srt "<master_en.srt>" --mode auto --apply --out "<workpack_dir>/master_en.synced.srt" --report "<workpack_dir>/sync_report.json"
   ```
   If `status` is `PIECEWISE_CUT_JUMP` (e.g., Theatrical vs Unrated cut difference), run `--mode whisper --repair-piecewise --apply` to localize the cut point via binary search.

### Phase 1: Workpack Generation & Locked `bible.json`
```bash
python "$CLI" prepare --en "<workpack_dir>/master_en.synced.srt" --ar "<ar.srt>" --fr "<fr.srt>" --out "<workpack_dir>" --chunk-size 60
```
Lock `<workpack_dir>/bible.json` from `bible_seed.json` using [references/bible-template.json](./references/bible-template.json).

### Phase 2: Micro-Chunk Translation (≤60 Cues) + Real-Time Validation
Translate `chunks/chunk_XX.json` → `translations/chunk_XX.json`, validating immediately after EVERY chunk:
```bash
python "$CLI" validate-chunk --workpack "<workpack_dir>" --chunk 1
python "$CLI" status --workpack "<workpack_dir>"
```

### Phase 3–5: Build, 14-Gate QA, Pass 2 Polish & Single-File Delivery
```bash
python "$CLI" build --workpack "<workpack_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
python "$CLI" verify "<target_dir>/<Original_EN_Name>.fa.srt" --workpack "<workpack_dir>" --report "<workpack_dir>/qa_review.md"
```
Fix 100% of HARD ERRORS, polish warnings in Pass 2 until Studio Score ≥ 95/100, and deliver strictly ONE file `<Original_EN_Name>.fa.srt`.
