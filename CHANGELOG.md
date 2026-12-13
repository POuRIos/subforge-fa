# Changelog

All notable changes to **SubForge FA** are documented in this file.

## [1.0.0] - 2026-12-13

### Added
- **Three Editions (`Sade`, `Virast`, `Parde`):**
  - **Sade (`subforge-sade`):** Pure Python 3.10+ stdlib (zero external packages, no FFmpeg, no Whisper) with `sade_align.py`, `sade_build.py`, `sade_verify.py` (6-gate check), and bilingual docs.
  - **Virast (`subforge-virast`):** Subtitle-only edition (`numpy`, `scipy`, `charset-normalizer` only — no FFmpeg/Whisper) via `virast_cli.py` with FFT AR/FR calibration, trust gate, 14-gate QA, Virastar ZWNJ orthography, standalone `repair`, and TV season `batch` mode.
  - **Parde (`subforge-parde`):** Full video and audio edition adding dual-engine acoustic sync (`vad` ~3s FFmpeg bandpass FFT + 5-point `whisper` + `--repair-piecewise` cut locator + MKV `inspect`/`extract-sub`).
- **Core Pipeline:** `sync_audio.py`, `prepare_workpack.py`, `validate_chunk.py`, `build_subtitle.py`, `verify_subtitles.py`, `repair_subtitle.py`, `batch_series.py`, unified `subforge` CLI, and `package_release.py`.
- **Benchmark, Interactive Playground & Installers:** Reproducible *Sintel* (CC-BY 3.0) benchmark (`showcase/`), GitHub Pages interactive Virastar playground (`site/index.html`), 1-line installers (`scripts/install.ps1`, `scripts/install.sh`), Node 24 CI & Pages workflows, and 32 unit/integration/packaging tests (`tests/test_subforge.py`).
