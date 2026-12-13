# Architecture & Data Flow

SubForge FA uses a **Single Source of Truth** layout: the CLI package (`subforge_fa`) points directly to `skills/persian-subtitle-translator/scripts/`, so AI agent skill users and CLI users run the exact same hardened code with zero duplication.

## Module Responsibilities

| Module | Role |
| :--- | :--- |
| `srt_utils.py` | Encoding auto-detection, SRT/VTT/ASS parsing, spam & OCR cleanup, FFT calibrator, 4-quarter cut detector, Virastar Persian normalizer, linguistic line balancer, BiDi wrapper, SRT/VTT/ASS writers. |
| `sync_audio.py` | `ffprobe` inspection, `ffmpeg` embedded track extraction, Zero-ML VAD bandpass FFT sync, and 5-point Whisper probe + binary-search cut localization. |
| `prepare_workpack.py` | Surgical SDH/song classifier, Trust-Gated AR/FR alignment, gap-based foreign hardsub recovery, `bible_seed.json` extraction, and `<=60`-cue micro-chunk generation. |
| `validate_chunk.py` | `<50ms` per-chunk real-time validation & workpack progress dashboard. |
| `build_subtitle.py` | Strict ID-joined 1-to-1 assembly, completeness lock, dual-layer `{\an8}` overlap awareness, optional `--comfort-timing`, Clean UTF-8 (no BOM) export. |
| `verify_subtitles.py` | 14-Gate Studio QA + Composite 0–100 Score + `qa_review.md` & JSON report. |
| `repair_subtitle.py` | Standalone Subtitle Doctor for fixing existing Persian subtitles. |
| `batch_series.py` | `SxxExx` TV season orchestrator with shared `series_bible_seed.json`. |
| `subforge_cli.py` | Unified `subforge <command>` CLI dispatcher. |
