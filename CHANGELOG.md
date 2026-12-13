# Changelog

All notable changes to **SubForge FA** are documented in this file.

## [1.0.0] - 2026-12-13

### Added
- **3 Tailored Editions:**
  - **Classic (`subforge-fa-classic`):** Pure Python 3.10+ stdlib (zero external dependencies, no FFmpeg, no Whisper) with `classic_align.py`, `classic_build.py`, `classic_verify.py` (6-gate check), and dedicated English/Persian docs.
  - **Studio (`subforge-fa-studio`):** Subtitle-only Studio Engine (`numpy`, `scipy`, `charset-normalizer` only — no FFmpeg/Whisper) via `studio_cli.py` with FFT AR/FR calibration, Trust Gate, 14-Gate QA, Virastar orthography, Subtitle Doctor, and TV Series batch mode.
  - **Cinema (`subforge-fa-cinema`):** Complete Cinema Studio Engine adding Dual-Engine Acoustic Sync (`vad` Zero-ML 3s FFmpeg bandpass FFT + 5-point `whisper` + `--repair-piecewise` cut locator + MKV `inspect`/`extract-sub`).
- **Dual-Engine Acoustic Sync (`sync_audio.py`), Zero-Drop Workpack Engine (`prepare_workpack.py`), Real-Time Chunk Validator (`validate_chunk.py`), Virastar Builder (`build_subtitle.py`), 14-Gate Studio QA (`verify_subtitles.py`), Subtitle Doctor (`repair_subtitle.py`), TV Series Orchestrator (`batch_series.py`), Unified `subforge` CLI, and 3-Edition Packager (`package_release.py`).**
- **Bilingual Documentation (`README.md`, `README.fa.md`, `editions/*/README*.md`, `docs/`)**, **Node 24 CI Workflow (`actions/checkout@v7`, `actions/setup-python@v7`)**, and **30 Self-Contained Unit/Integration/Packaging Tests (`tests/test_subforge.py`)**.
