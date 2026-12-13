# SubForge FA — Edition 3: Ultimate (`persian-subtitle-ultimate`)

[🇮🇷 **نسخه فارسی (Persian Guide)**](README.fa.md) | [⬅️ **Back to Main Comparison**](../../README.md)

**Ultimate** is the **Complete Cinema Studio Engine**. It includes every feature of **Standard** (14-Gate QA, Virastar typography, FFT AR/FR sync, `bible.json`, TV Series batch mode, Subtitle Doctor) **PLUS Dual-Engine Acoustic Video/Audio Sync** so your subtitles are verified against the actual movie audio before translating a single line.

---

## Who Should Choose Ultimate?
- Archival perfectionists and power users working directly with `.mkv` / `.mp4` movie files.
- Releases plagued by **25 ↔ 23.976 FPS drift**, **constant intro offsets**, or **Theatrical vs. Unrated cut jumps** in the middle of the film.
- Users who want to **inspect and extract embedded MKV subtitle tracks** cleanly with one command.

## Prerequisites & Installation
1. **Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   # Optional for Whisper 5-point word-level sync & cut-jump binary search:
   pip install -r requirements-whisper.txt
   ```
2. **FFmpeg & FFprobe (Required for Video/Audio Sync):**
   - **Windows:** `winget install Gyan.FFmpeg` (or `choco install ffmpeg`)
   - **macOS:** `brew install ffmpeg`
   - **Ubuntu/Debian:** `sudo apt update && sudo apt install -y ffmpeg`

---

## Dual-Engine Acoustic Sync: `vad` vs. `whisper`

| Engine | How It Works | Speed | Extra Deps | Best For |
| :--- | :--- | :---: | :---: | :--- |
| **`--mode vad`** | FFmpeg 300–3400 Hz speech-bandpass RMS + FFT cross-correlation | **~3 sec** | None (FFmpeg + SciPy) | Constant offsets & 25↔23.976 FPS drift in **any language** |
| **`--mode whisper`** | 5-point Whisper transcription + token matching + `--repair-piecewise` binary search | ~30–60 sec | `openai-whisper` | Word-level ground truth & **Theatrical vs. Unrated cut jumps** |
| **`--mode auto`** | Uses `whisper` if installed, else falls back seamlessly to `vad` | Auto | Auto | Default recommended mode |

---

## Full 6-Phase Quickstart
```bash
# Phase 0: Inspect MKV streams & acoustically verify/repair English master SRT
python scripts/subforge_cli.py inspect "movie.mkv"
python scripts/subforge_cli.py sync --video "movie.mkv" --srt "movie.en.srt" --mode auto --apply --out "workpack/en.synced.srt"

# Phase 1: Prepare zero-drop workpack + FFT AR/FR calibration + hardsub recovery
python scripts/subforge_cli.py prepare --en "workpack/en.synced.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# Phase 2: Translate <=60-cue micro-chunks & validate every chunk in <50ms
python scripts/subforge_cli.py validate-chunk --workpack "workpack" --chunk 1

# Phase 3-5: Build 1-to-1 Clean UTF-8 output & run 14-Gate Studio QA
python scripts/subforge_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/subforge_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"
```
