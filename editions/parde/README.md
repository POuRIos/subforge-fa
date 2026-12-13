# SubForge FA — Parde (`subforge-parde`)

[فارسی](README.fa.md) | [Back to Overview](../../README.md)

**Parde** (*پرده* — "the cinema screen") is the complete film-and-audio edition of **SubForge FA**. It includes everything in **Virast** (14-gate QA, Virastar orthography, FFT AR/FR sync, `bible.json`, TV season batch mode, standalone repair) plus **Dual-Engine Acoustic Video/Audio Sync** so your subtitles are verified against actual movie audio before translating a single line.

## When to Use Parde
- You have `.mkv` or `.mp4` video files alongside your subtitles.
- Your subtitles suffer from **25 <-> 23.976 FPS drift**, **intro offsets**, or **Theatrical vs. Unrated cut jumps** mid-film.
- You want to inspect and extract embedded MKV subtitle tracks cleanly with one command.

## Prerequisites
1. **Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   # Optional for Whisper 5-point word-level sync & cut-jump binary search:
   pip install -r requirements-whisper.txt
   ```
2. **FFmpeg & FFprobe (Required for Video/Audio Sync):**
   - **Windows:** `winget install Gyan.FFmpeg`
   - **macOS:** `brew install ffmpeg`
   - **Ubuntu/Debian:** `sudo apt update && sudo apt install -y ffmpeg`

## Acoustic Sync Modes: `vad` vs. `whisper`
| Mode | Mechanism | Speed | Extra Deps | Best For |
| :--- | :--- | :---: | :---: | :--- |
| **`--mode vad`** | FFmpeg 300–3400 Hz speech-bandpass RMS + FFT cross-correlation | **~3s** | None (FFmpeg + SciPy) | Constant offsets & 25<->23.976 FPS drift in any language |
| **`--mode whisper`** | 5-point Whisper transcription + `--repair-piecewise` binary search | ~30–60s | `openai-whisper` | Word-level alignment & Theatrical vs. Unrated cut jumps |
| **`--mode auto`** | Uses `whisper` if installed, else falls back to `vad` | Auto | Auto | Default mode |

## Quickstart
```bash
# Phase 0: Inspect MKV streams & acoustically lock English master SRT
python scripts/subforge_cli.py inspect "movie.mkv"
python scripts/subforge_cli.py sync --video "movie.mkv" --srt "movie.en.srt" --mode auto --apply --out "workpack/en.synced.srt"

# Phase 1: Prepare workpack + FFT AR/FR calibration + hardsub recovery
python scripts/subforge_cli.py prepare --en "workpack/en.synced.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# Phase 2: Translate <=60-cue chunks & validate each chunk in <50ms
python scripts/subforge_cli.py validate-chunk --workpack "workpack" --chunk 1

# Phase 3-5: Build Clean UTF-8 output & run 14-gate QA
python scripts/subforge_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/subforge_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"
```
