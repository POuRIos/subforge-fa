---
name: subforge-parde
description: >-
  Full video, audio, and subtitle localization skill for Persian (SubForge FA — Parde).
  Includes everything in Virast plus FFmpeg/FFprobe MKV embedded subtitle extraction,
  3-second Zero-ML VAD bandpass FFT audio sync, 5-point Whisper word-level acoustic probe,
  and binary-search cut-jump localization (--repair-piecewise) for Theatrical vs. Unrated cuts.
---

# SubForge FA — Parde (`subforge-parde`)

The **complete film & audio edition** (*پرده* — "the cinema screen"). Combines everything in **Virast** with **Dual-Engine Acoustic Video/Audio Sync** (`sync_audio.py`) so subtitle timings are verified against actual spoken audio before translating line 1.

- `scripts/sync_audio.py` — MKV/MP4 stream inspector (`inspect`), embedded subtitle extractor (`extract-sub`), Zero-ML FFmpeg bandpass VAD sync (`--mode vad`), and 5-point Whisper probe + binary-search cut locator (`--mode whisper --repair-piecewise`).
- `scripts/prepare_workpack.py` — Multi-format ingest, FFT AR/FR calibration + trust gate + 4-quarter cut check, foreign hardsub recovery, `bible_seed.json`, and `<=60`-cue chunks.
- `scripts/validate_chunk.py` — `<50ms` per-chunk validator & `--status` dashboard.
- `scripts/build_subtitle.py` — 1-to-1 builder with Virastar orthography, linguistic line balancer, `{\an8}` handling, `--comfort-timing`, and `.srt`/`.vtt`/`.ass` export.
- `scripts/verify_subtitles.py` — **14-Gate QA** + `0–100` score.
- `scripts/repair_subtitle.py` & `scripts/batch_series.py` — Standalone cleanup & TV season orchestrator.
- `scripts/subforge_cli.py` — Unified CLI (`python scripts/subforge_cli.py <command> ...` or `subforge <command> ...`).

> [!IMPORTANT]
> Read [references/localization-playbook.md](./references/localization-playbook.md) before Phase 2 translation.
> On Windows PowerShell, invoke Python as `python` (not `python3`). Requires `ffmpeg` & `ffprobe` on `PATH` for video/audio sync (`openai-whisper` optional for word-level probing).

---

## 6-Phase Pipeline

Let `$CLI` be `<SKILL_DIR>/scripts/subforge_cli.py`.

### Phase 0: Plot Research & Acoustic Video Sync Lock
1. Look up the full plot, ending/twists, character kinship, era/slang, and tone.
2. Inspect embedded streams inside `.mkv`/`.mp4` (often already synced):
   ```bash
   python "$CLI" inspect "<movie.mkv>"
   python "$CLI" extract-sub --video "<movie.mkv>" --sub-index 0 --out "<workpack_dir>/extracted_en.srt"
   ```
3. Verify acoustic sync against spoken audio (`--mode auto` uses Whisper if installed, else Zero-ML `vad`):
   ```bash
   python "$CLI" sync --video "<movie.mkv>" --srt "<master_en.srt>" --mode auto --apply --out "<workpack_dir>/master_en.synced.srt" --report "<workpack_dir>/sync_report.json"
   ```
   If `status` is `PIECEWISE_CUT_JUMP` (e.g., Theatrical vs. Unrated cut difference), run `--mode whisper --repair-piecewise --apply` to locate the cut point via binary search.

### Phase 1: Workpack & Locked `bible.json`
```bash
python "$CLI" prepare --en "<workpack_dir>/master_en.synced.srt" --ar "<ar.srt>" --fr "<fr.srt>" --out "<workpack_dir>" --chunk-size 60
```
Lock `<workpack_dir>/bible.json` from `bible_seed.json` using [references/bible-template.json](./references/bible-template.json).

### Phase 2: Chunk Translation (≤60 Cues) + Validation
Translate `chunks/chunk_XX.json` -> `translations/chunk_XX.json`, validating after every chunk:
```bash
python "$CLI" validate-chunk --workpack "<workpack_dir>" --chunk 1
python "$CLI" status --workpack "<workpack_dir>"
```

### Phase 3–5: Build, 14-Gate QA, Pass 2 Polish & Single-File Delivery
```bash
python "$CLI" build --workpack "<workpack_dir>" --out "<target_dir>/<Original_EN_Name>.fa.srt"
python "$CLI" verify "<target_dir>/<Original_EN_Name>.fa.srt" --workpack "<workpack_dir>" --report "<workpack_dir>/qa_review.md"
```
Fix all hard errors, polish warnings in Pass 2 until Score ≥ 95/100, and deliver only `<Original_EN_Name>.fa.srt`.
