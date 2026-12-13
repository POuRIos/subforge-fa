# SubForge FA — Edition 2: Studio (`subforge-fa-studio`)

[🇮🇷 **نسخه فارسی (Persian Guide)**](README.fa.md) | [⬅️ **Back to Main Comparison**](../../README.md)

**Studio** is the **Subtitle-Only Studio Engine** — the sweet spot for **80% of translators and AI agent workflows**. It delivers the complete 14-Gate Studio QA, Virastar Persian typography, FFT AR/FR calibration, foreign hardsub recovery, `bible.json` glossary locking, Subtitle Doctor (`repair`), and TV Series Season mode (`batch`) — **with ZERO FFmpeg or Whisper installation required**.

---

## Why Choose Studio?
- You already have subtitle files (`.srt`, `.vtt`, or `.ass`) and do **not** need audio/video acoustic probing.
- You want **10/10 studio quality** (`DRIFT_CLUSTER` anti-hallucination detection, `<=60`-cue micro-chunks, `<50ms` `validate-chunk`, linguistic line balancing, `.srt`/`.vtt`/`.ass` export, TV seasons) without heavy ML or multimedia dependencies.

## Lightweight Requirements
```bash
pip install -r requirements.txt
# Only: numpy, scipy, charset-normalizer
```
*(No FFmpeg, no FFprobe, no PyTorch, no Whisper!)*

---

## CLI Quickstart (`studio_cli.py`)
```bash
# 1. Prepare zero-drop workpack + FFT AR/FR calibration + <=60-cue micro-chunks
python scripts/studio_cli.py prepare --en "movie.en.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# 2. Validate every chunk in <50ms right after translating it
python scripts/studio_cli.py validate-chunk --workpack "workpack" --chunk 1
python scripts/studio_cli.py status --workpack "workpack"

# 3. Build 1-to-1 Clean UTF-8 (no BOM) output & run 14-Gate QA
python scripts/studio_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/studio_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"

# 4. Standalone Subtitle Doctor & TV Series Season Mode
python scripts/studio_cli.py repair --in "messy.fa.srt" --out "clean.fa.srt" --fps-from 25 --fps-to 23.976
python scripts/studio_cli.py batch prepare --dir "./Season01" --out "./season1_wp"
```

Need a zero-dependency stdlib-only setup? See **[Edition 1: Classic](../classic/README.md)**.
Need acoustic sync against an `.mkv`/`.mp4` video file? Check out **[Edition 3: Cinema](../cinema/README.md)**.
