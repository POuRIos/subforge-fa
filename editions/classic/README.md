# SubForge FA — Edition 1: Classic (`subforge-fa-classic`)

[🇮🇷 **نسخه فارسی (Persian Guide)**](README.fa.md) | [⬅️ **Back to Main Comparison**](../../README.md)

**Classic** is the lightweight, zero-dependency subtitle-only edition of **SubForge FA**. It runs on **pure Python 3.10+ standard library** with zero `pip install` steps, no FFmpeg, and no Whisper.

---

## Who Should Choose Classic?
- You already have **already-synced** English (`.srt`) and Arabic (`.srt`) (plus optional French `.srt`) files.
- You want a **10-second drop-in skill** on any machine (CI, restricted environment, quick laptop setup) with **zero third-party packages**.
- You want fast, clean, colloquial Persian subtitles with BiDi RTL, no UTF-8 BOM, no speaker prefixes, and Arabic grammar disambiguation.

## What Classic Includes vs. What It Skips
| Feature | Classic | Upgrade Needed? |
| :--- | :---: | :--- |
| Zero external Python dependencies (Pure Stdlib) | ✅ | — |
| `UTF-8` / `UTF-16` / `cp1256` / `cp1252` auto-decoding | ✅ | — |
| Spam & invalid timestamp (`01:60:00`) filtering | ✅ | — |
| Arabic & French timestamp alignment + `{\an8}` hardsub helper | ✅ | — |
| Strict 1-to-1 completeness lock + BiDi RTL + Clean UTF-8 (no BOM) | ✅ | — |
| 6-Gate fast SRT verifier | ✅ | — |
| **FFT FPS/offset AR/FR calibration, `bible.json`, 14-Gate anti-hallucination QA, Virastar ZWNJ, Line Balancer, `.vtt`/`.ass`, TV Series batch** | ❌ | Choose **[Studio](../studio/README.md)** |
| **Video/Audio acoustic sync (`vad` / `whisper`), cut-jump binary search, MKV subtitle extraction** | ❌ | Choose **[Cinema](../cinema/README.md)** |

---

## 3-Command Workflow
```bash
# 1. Align EN + AR (+ optional FR) and split into 80-cue chunks
python scripts/classic_align.py --en "movie.en.srt" --ar "movie.ar.srt" --out "work"

# 2. (Translate chunks/chunk_*.json -> translations/chunk_*.json)

# 3. Build single Clean UTF-8 (no BOM) .fa.srt & run 6-Gate check
python scripts/classic_build.py --work "work" --out "movie.en.fa.srt"
python scripts/classic_verify.py "movie.en.fa.srt" --en "movie.en.srt"
```
