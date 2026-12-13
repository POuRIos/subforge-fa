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

## Choose Your Edition (3 Tailored Models)

SubForge FA ships in **3 standalone, purpose-built editions** so you can pick the exact balance of simplicity, studio QA precision, and audio/video synchronization for your setup:

| Feature / Requirement | 🟢 [Edition 1: Lite](editions/lite/README.md) | 🔵 [Edition 2: Standard](editions/standard/README.md) | 🟣 [Edition 3: Ultimate](editions/ultimate/README.md) |
| :--- | :---: | :---: | :---: |
| **Target Workflow** | Fast EN + AR (+ FR) `.srt` translation | Full Studio Subtitle-Only Engine | Complete Cinema Studio (Video + Audio + Subs) |
| **External Python Packages** | **Zero** (Pure Python 3.10+ stdlib) | Lightweight (`numpy`, `scipy`, `charset-normalizer`) | Lightweight + optional `openai-whisper` |
| **FFmpeg / Video File Needed?** | **No** | **No** | **Yes** (required for video/audio sync) |
| **Encoding (`cp1256` / UTF-8 / BOM-free) & BiDi RTL** | ✅ | ✅ | ✅ |
| **AR Grammar Disambiguation & FR `{\an8}` Hardsubs** | ✅ | ✅ (+ FFT auto-sync & Trust Gate) | ✅ (+ FFT auto-sync & Trust Gate) |
| **Locked `bible.json` & ≤60-Cue Micro-Chunks** | — | ✅ | ✅ |
| **Real-Time `<50ms` `validate-chunk` & `status`** | — | ✅ | ✅ |
| **Virastar ZWNJ, Line Balancer, `.vtt`/`.ass` Export** | — | ✅ | ✅ |
| **14-Gate QA (`DRIFT_CLUSTER` + 0–100 Score)** | 6-Gate Fast Check | ✅ Full 14 Gates | ✅ Full 14 Gates |
| **Subtitle Doctor (`repair`) & TV Series (`batch`)** | — | ✅ | ✅ |
| **Acoustic Video Sync (`vad` / `whisper` + Cut Locator)** | — | — | ✅ |
| **MKV/MP4 Embedded Subtitle Inspect & Extract** | — | — | ✅ |
| **Release Archive (`v1.0.0`)** | `subforge-fa-v1.0.0-lite.zip` | `subforge-fa-v1.0.0-standard.zip` | `subforge-fa-v1.0.0-ultimate.zip` |

### Which Edition Should I Pick?
- **Pick 🟢 [Lite](editions/lite/README.md)** if your `.srt` files are already synced and you want a **zero-dependency** drop-in skill that runs anywhere in 10 seconds.
- **Pick 🔵 [Standard](editions/standard/README.md)** *(Recommended for 80% of users)* if you want **10/10 studio quality** (14-gate anti-hallucination QA, Virastar typography, FFT AR/FR calibration, TV series batch mode, Subtitle Doctor) **without** installing FFmpeg or Whisper.
- **Pick 🟣 [Ultimate](editions/ultimate/README.md)** if you work directly with `.mkv`/`.mp4` video files and want **0% sync drift** (3-second Zero-ML VAD sync, 5-point Whisper word verification, Theatrical/Unrated cut-jump localization, and MKV stream extraction).

---

## Architecture Overview (Full Ultimate Pipeline)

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

## Installation

### Option 1: Install Your Chosen Edition as an AI Agent Skill
Download the archive for **Lite**, **Standard**, or **Ultimate** from [GitHub Releases](https://github.com/POuRIos/subforge-fa/releases) (`.zip` or `.skill`), and extract it into your agent's skills directory:
- **Antigravity:** `~/.gemini/config/skills/<edition-folder>`
- **Claude Code:** `~/.claude/skills/<edition-folder>`
- **Cursor / Project-local:** `.cursor/skills/<edition-folder>` or `.agents/skills/<edition-folder>`

Then install only the dependencies for your chosen edition:
- **Lite:** *(Nothing to install!)*
- **Standard:** `pip install -r requirements.txt`
- **Ultimate:** `pip install -r requirements.txt` (+ optional `pip install -r requirements-whisper.txt`) + FFmpeg on `PATH`

### Option 2: Install Full CLI Package (`subforge`)
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## Documentation
- **Edition Guides:** [🟢 Lite Guide](editions/lite/README.md) • [🔵 Standard Guide](editions/standard/README.md) • [🟣 Ultimate Guide](editions/ultimate/README.md)
- **Architecture & QA:** [Architecture](docs/architecture.md) • [14-Gate QA Specification](docs/qa-gates.md)
- **CLI Reference:** [English](docs/cli-reference.md) | [فارسی](docs/cli-reference.fa.md)
- **Craft Playbook:** [Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [Changelog](CHANGELOG.md) • [Contributing](CONTRIBUTING.md) • [Security Policy](SECURITY.md)

## License
Distributed under the [MIT License](LICENSE). Copyright © 2026 POuRIos.
