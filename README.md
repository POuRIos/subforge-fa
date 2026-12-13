<div align="center">

# SubForge FA

**Studio-Grade Persian (Farsi) Subtitle Localization Skill, Dual-Engine Acoustic Sync, Virastar Typography & 14-Gate QA Engine**

[![Release](https://img.shields.io/github/v/release/POuRIos/subforge-fa?style=for-the-badge&color=0ea5e9)](https://github.com/POuRIos/subforge-fa/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/POuRIos/subforge-fa/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/POuRIos/subforge-fa/actions)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

🇬🇧 **English** | [🇮🇷 **فارسی (Persian README)**](README.fa.md)

</div>

---

## Why AI-Translated Subtitles Usually Score 7/10 — and How SubForge FA Engineers 10/10

Standard LLM subtitle translations fail in predictable, measurable ways:

| Common Failure Mode | How SubForge FA Eliminates It |
| :--- | :--- |
| **Silent Sync Drift & Cut Mismatch** | **Dual-Engine Acoustic Sync** (`vad` Zero-ML ~3s FFmpeg bandpass FFT + `whisper` 5-point probe + binary-search cut localization + MKV embedded stream extraction). |
| **Mid-Chunk Hallucinations & Scene Shift** | **≤60-cue micro-chunks** with 5-cue context windows, **<50ms real-time `validate-chunk`**, and a **14-Gate Sliding-Window Drift Detector (`DRIFT_CLUSTER`)**. |
| **Disappearing Dialogues & Broken TV Rendering** | **Strict 1-to-1 ID completeness lock**, surgical SDH filtering (keeps `♪` songs, `<i>` italics, `{\an8}` tags), **Clean UTF-8 without BOM**, `\u202B...\u202C` BiDi RTL, and dual-layer overlap sanitization. |
| **Unreadable 90-Char Lines & High CPS** | **Persian Linguistic Line Balancer** (≤42 chars/line, ≤2 lines, never breaks prepositions/Ezafe) + optional `--comfort-timing`. |
| **Glossary Drift & Translationese** | **Locked `bible.json`** enforcing canonical character spellings, `تو`/`شما` pronoun matrix, Virastar ZWNJ orthography, and banning `[...]`/`(...)` translator notes. |

---

## Architecture Overview

```mermaid
flowchart LR
    V["Video (.mkv/.mp4) + EN/AR/FR Subs"] --> P0["Phase 0: sync_audio.py<br/>(VAD / Whisper + MKV Inspect)"]
    P0 --> P1["Phase 1: prepare_workpack.py<br/>(FFT AR/FR Sync + SDH + Hardsub + bible_seed)"]
    P1 --> B["Locked bible.json"]
    P1 --> P2["Phase 2: <=60-Cue Micro-Chunks<br/>+ Real-Time validate_chunk.py"]
    B --> P2
    P2 --> P3["Phase 3: build_subtitle.py<br/>(1:1 Lock + Virastar + Line Balancer + BiDi)"]
    P3 --> P4["Phase 4: verify_subtitles.py<br/>(14-Gate Studio QA + 0-100 Score)"]
    P4 -->|Score < 95 or Hard Errors| P2
    P4 -->|PASS| OUT["Single Clean Output:<br/><Original_EN>.fa.srt / .vtt / .ass"]
```

---

## Prerequisites

| Requirement | Purpose | Required? |
| :--- | :--- | :--- |
| **Python 3.10+** | Core engine (`numpy`, `scipy`, `charset-normalizer`) | **Required** |
| **FFmpeg & FFprobe** | Video stream inspection, MKV subtitle extraction, Zero-ML `vad` sync | **Recommended** (Required for video sync) |
| **OpenAI Whisper** | Word-level 5-point acoustic probe & cut-jump binary search (`pip install subforge-fa[whisper]`) | Optional |
| **Vazirmatn Font** | Crisp RTL rendering when exporting styled `.ass` subtitles | Optional |

---

## Installation

### Option 1: Install as an AI Agent Skill (Antigravity / Claude Code / Cursor / Codex)
1. Download `persian-subtitle-translator-v1.0.0.skill` or `subforge-fa-v1.0.0-skill.zip` from [GitHub Releases](https://github.com/POuRIos/subforge-fa/releases).
2. Extract `persian-subtitle-translator/` into your agent's skills directory:
   - **Antigravity:** `~/.gemini/config/skills/persian-subtitle-translator`
   - **Claude Code:** `~/.claude/skills/persian-subtitle-translator`
   - **Cursor / Project-local:** `.cursor/skills/persian-subtitle-translator` or `.agents/skills/persian-subtitle-translator`
3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   # Optional for Whisper word-level sync:
   pip install -r requirements-whisper.txt
   ```

### Option 2: Install as `subforge` CLI Package
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## Quickstart & CLI Cookbook

### 1. Inspect Video & Verify Acoustic Sync
```bash
# List embedded subtitle/audio tracks inside MKV/MP4
subforge inspect "movie.mkv"

# Fast Zero-ML VAD sync check (~3s, language-agnostic) or Whisper 5-point probe
subforge sync --video "movie.mkv" --srt "movie.en.srt" --mode auto --apply --out "workpack/en.synced.srt"
```

### 2. Prepare Workpack (FFT AR/FR Calibration + Foreign Hardsub Recovery)
```bash
subforge prepare --en "movie.en.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack" --chunk-size 60
```

### 3. Real-Time Per-Chunk Validation & Progress Dashboard
```bash
subforge validate-chunk --workpack "workpack" --chunk 1
subforge status --workpack "workpack"
```

### 4. Build & Run 14-Gate Studio QA
```bash
subforge build --workpack "workpack" --out "movie.en.fa.srt"
subforge verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"
```

### 5. Standalone Subtitle Doctor (`repair`)
Fix encoding (BOM / `cp1256`), Arabic `ي`/`ك`, Virastar ZWNJ, long lines, overlaps, and FPS drift (`25 -> 23.976`) on any existing Persian subtitle:
```bash
subforge repair --in "messy.fa.srt" --out "clean.fa.srt" --fps-from 25 --fps-to 23.976 --comfort-timing
```

### 6. TV Series Season Batch Mode (`batch`)
```bash
subforge batch prepare --dir "./Season01" --out "./season1_workpack"
subforge batch status --workpack-root "./season1_workpack"
subforge batch verify --dir "./Season01" --workpack-root "./season1_workpack"
```

---

## 14-Gate Studio QA Summary

Every output is scored from **0 to 100** across 14 deterministic gates ([full gate specification](docs/qa-gates.md)):
1. **G1** Clean UTF-8 without BOM & zero mid-file control bytes
2. **G2** SRT structure, monotonic timestamps, dual-layer-aware overlap check, balanced `<i>`
3. **G3** 100% BiDi RTL embedding (`\u202B...\u202C`)
4. **G4** Smart speaker-prefix ban (zero false positives on Persian discourse colons)
5. **G5** Pure Persian alphabet (zero Arabic `ي` / `ك` / `ى`)
6. **G6** 1-to-1 cue completeness & millisecond start-time parity
7. **G7** Anti-hallucination sliding-window drift detector (`DRIFT_CLUSTER`, `ENTITY_DROP`, `DASH`, `Q`, `NUM`, `LEN`)
8. **G8** Locked `bible.json` glossary & affix-aware forbidden-variant check
9. **G9** Readability & layout (`≤2` lines, `≤45` chars/line, `≤24` CPS, no merged two-speaker lines)
10. **G10** Translator note ban (`[...]` / `(...)` glosses)
11. **G11** Italics (`<i>`) & song (`♪`) preservation
12. **G12** Virastar Persian orthography, ZWNJ & dynamic accidental duplicate-word linter
13. **G13** Register & Latin-leak consistency audit
14. **G14** Timing comfort (flash cues `<450ms`, stuck cues `>10s`, long unsubbed gaps)

---

## Documentation
- [Architecture & Data Flow](docs/architecture.md)
- [14-Gate Studio QA Specification](docs/qa-gates.md)
- [CLI Reference (English)](docs/cli-reference.md) | [راهنمای دستورات CLI (فارسی)](docs/cli-reference.fa.md)
- [Persian Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [Changelog](CHANGELOG.md) • [Contributing](CONTRIBUTING.md) • [Security Policy](SECURITY.md)

## License
Distributed under the [MIT License](LICENSE). Copyright © 2026 POuRIos.
