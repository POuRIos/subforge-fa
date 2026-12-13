# Real Benchmark: Naive AI Prompt vs. SubForge FA (Sintel CC-BY 3.0)

[🇮🇷 **نسخه فارسی (Persian Benchmark)**](README.fa.md) | [⬅️ **Back to Main README**](../README.md)

This folder contains a **100% reproducible, Creative Commons (CC-BY 3.0) benchmark** inspired by Blender Foundation's open movie *Sintel*. Every number below is produced live by `subforge verify` (`verify_subtitles.py`).

## Score Comparison (Verified by `subforge verify`)

| Metric | ❌ Naive AI Prompt (`sintel_naive_ai.fa.srt`) | ✅ SubForge FA (`sintel_subforge.fa.srt`) |
| :--- | :---: | :---: |
| **Composite Studio Score** | **1.0 / 100** (`0.1 / 10`) | **100.0 / 100** (`10.0 / 10`) |
| **Blocking Hard Errors** | **7** (`G1`, `G2`, `G3`, `G4`, `G5`, `G6`, `G7`) | **0** |
| **Polish Warnings** | **3** (`G9`, `G10`, `G11`) | **0** |
| **UTF-8 BOM / Control Bytes** | Failed (`\ufeff` broke Cue #1 index) | Clean UTF-8 (no BOM) |
| **BiDi RTL (`\u202B...\u202C`)** | Missing on 9 / 9 cues | Present on 100% of lines |
| **Arabic `ي`/`ك` & Virastar ZWNJ** | 9 / 9 cues polluted (`ميگردم`, `حركت`) | 100% pure Persian (`می‌گردم`, `حرکت`) |
| **Speaker Prefixes (`نگهبان:`, `مرد:`)** | 3 cues polluted | **0** (two-speaker `- ` lines) |
| **Timeline Sync & `DRIFT_CLUSTER`** | 7 cues drifted (`-3800ms` cascade from unstripped `[SIGHS]` & dropped `♪` song) | **0ms drift** (1:1 ID-locked, song preserved) |
| **Line Readability (`>45` chars)** | 4 long unwrapped lines (up to 76 chars) | 0 warnings (linguistically balanced) |

## Reproduce Locally in 2 Commands
```bash
python -m subforge_fa.subforge_cli verify showcase/sintel_naive_ai.fa.srt --en showcase/sintel_excerpt_en.srt
python -m subforge_fa.subforge_cli verify showcase/sintel_subforge.fa.srt --en showcase/sintel_excerpt_en.srt
```

*Attribution: Excerpt dialogue & scenario adapted for testing from Blender Foundation's open-source film Sintel (CC-BY 3.0).*
