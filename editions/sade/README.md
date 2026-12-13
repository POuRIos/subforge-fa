# SubForge FA — Sade (`subforge-sade`)

[فارسی](README.fa.md) | [Back to Overview](../../README.md)

**Sade** (*ساده* — "plain / minimal") is the zero-dependency edition of **SubForge FA**. It runs on Python 3.10+ standard library alone—no `pip install`, no FFmpeg, no Whisper.

## When to Use Sade
- Your English (`.srt`) and Arabic (`.srt`) files are already synced to the video.
- You want a quick drop-in skill on a locked-down or offline machine with zero third-party packages.
- You still want clean UTF-8 (no BOM), BiDi RTL wrapping, no speaker prefixes, and Arabic singular/plural disambiguation.

## What Sade Includes vs. What Requires Virast / Parde
| Capability | Sade | Otherwise |
| :--- | :---: | :--- |
| Zero external Python packages (stdlib only) | Yes | — |
| `UTF-8` / `UTF-16` / `cp1256` / `cp1252` decoding | Yes | — |
| Uploader spam & invalid timestamp (`01:60:00`) filtering | Yes | — |
| Arabic & French alignment + `{\an8}` hardsub notes | Yes | — |
| 1-to-1 completeness lock, BiDi RTL, UTF-8 without BOM | Yes | — |
| 6-gate structural check | Yes | — |
| FFT AR/FR calibration, `bible.json`, 14-gate QA, Virastar ZWNJ, `.vtt`/`.ass`, series batch | — | Use **[Virast](../virast/README.md)** |
| Audio/video sync (`vad` / `whisper`), cut-jump search, MKV extraction | — | Use **[Parde](../parde/README.md)** |

## Usage
```bash
# 1. Align EN + AR (+ optional FR) into 80-cue chunks
python scripts/sade_align.py --en "movie.en.srt" --ar "movie.ar.srt" --out "work"

# 2. Translate chunks/chunk_*.json -> translations/chunk_*.json

# 3. Build single Clean UTF-8 (no BOM) .fa.srt & verify
python scripts/sade_build.py --work "work" --out "movie.en.fa.srt"
python scripts/sade_verify.py "movie.en.fa.srt" --en "movie.en.srt"
```
