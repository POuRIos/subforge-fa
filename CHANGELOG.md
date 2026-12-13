# Changelog

All notable changes to **SubForge FA** are documented in this file.

## [1.0.0] - 2026-12-13

### Added
- **Dual-Engine Acoustic Sync (`sync_audio.py`):**
  - Zero-ML `vad` mode using FFmpeg 300–3400 Hz speech-bandpass RMS + FFT cross-correlation (~3s, language-agnostic).
  - 5-point `whisper` mode with `--lang` support and `--repair-piecewise` binary-search cut localization.
  - MKV/MP4 stream inspection (`inspect`) and direct embedded subtitle extraction (`extract-sub`).
- **Zero-Drop Workpack Engine (`prepare_workpack.py`):**
  - Multi-format parser (`.srt`, `.vtt`, `.ass`/`.ssa`) with combined ASS override tag support and `UTF-8`/`UTF-16`/`cp1256`/`cp1252` auto-detection.
  - Surgical multiline SDH classifier preserving songs (`♪`), italics (`<i>`), and top-screen captions (`{\an8}`).
  - FFT speech-activity calibration for Arabic/French tracks with Trust Gate & 4-quarter cut-drift detector.
  - Automatic gap-based foreign hardsub recovery and `<=60`-cue micro-chunking with 5-cue read-only context windows.
- **Real-Time Per-Chunk Validator & Status Dashboard (`validate_chunk.py`):** `<50ms` chunk audit and workpack resume tracking.
- **Virastar Persian Typography & Deterministic Builder (`srt_utils.py`, `build_subtitle.py`):**
  - Full `می‌`/`نمی‌`, `ها`/`های`, `تر`/`ترین`, silent-`ه` copula/Ezafe ZWNJ normalization, Persian linguistic line balancer, dual-layer `{\an8}` overlap handling, optional `--comfort-timing`, and `.srt`/`.vtt`/`.ass` export.
- **14-Gate Studio QA & Composite Score (`verify_subtitles.py`):**
  - Sliding-window `DRIFT_CLUSTER` anti-hallucination detector, `ENTITY_DROP`, affix-aware `bible.json` forbidden-variant lock, register & Latin-leak audit (Gate 13), timing comfort audit (Gate 14), and 0–100 Studio Score.
- **Standalone Subtitle Doctor (`repair_subtitle.py`)**, **TV Series Season Orchestrator (`batch_series.py`)**, and **Unified `subforge` CLI (`subforge_cli.py`)**.
- **Bilingual Documentation (`README.md`, `README.fa.md`, `docs/`)**, **CI Workflow**, and **Self-Contained Test Suite (`tests/test_subforge.py`)**.
