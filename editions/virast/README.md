# SubForge FA — Virast (`subforge-virast`)

[فارسی](README.fa.md) | [Back to Overview](../../README.md)

**Virast** (*ویراست* — "edited edition / clean proof") is the subtitle-only engine of **SubForge FA**. It gives you the full 14-gate QA check, Virastar Persian orthography, FFT AR/FR calibration, foreign hardsub recovery, `bible.json` glossary locking, `repair`, and TV season `batch` mode—with **no FFmpeg and no Whisper**.

## When to Use Virast
- You work from subtitle files (`.srt`, `.vtt`, or `.ass`) and do not need acoustic video probing.
- You want anti-hallucination checks (`DRIFT_CLUSTER`), `<=60`-cue micro-chunks, `<50ms` `validate-chunk`, linguistic line balancing, `.srt`/`.vtt`/`.ass` export, and multi-episode consistency without installing multimedia or ML toolchains.

## Requirements
```bash
pip install -r requirements.txt
# Only: numpy, scipy, charset-normalizer
```

## Quickstart (`virast_cli.py`)
```bash
# 1. Prepare workpack + FFT AR/FR calibration + <=60-cue chunks
python scripts/virast_cli.py prepare --en "movie.en.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# 2. Validate every chunk right after translating
python scripts/virast_cli.py validate-chunk --workpack "workpack" --chunk 1
python scripts/virast_cli.py status --workpack "workpack"

# 3. Build Clean UTF-8 (no BOM) output & run 14-gate QA
python scripts/virast_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/virast_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"

# 4. Standalone repair & TV season batch
python scripts/virast_cli.py repair --in "messy.fa.srt" --out "clean.fa.srt" --fps-from 25 --fps-to 23.976
python scripts/virast_cli.py batch prepare --dir "./Season01" --out "./season1_wp"
```

Need zero external packages? See **[Sade](../sade/README.md)**.
Need acoustic sync against an `.mkv`/`.mp4` video file? Use **[Parde](../parde/README.md)**.
