<div align="center">

<img src="assets/hero-banner.png" alt="SubForge FA — Studio Persian Subtitle Localization" width="100%" />

[![Live Playground](https://img.shields.io/badge/Live_Playground-Try_Online-0ea5e9?style=for-the-badge&logo=githubpages&logoColor=white)](https://pourios.github.io/subforge-fa/)
[![Release](https://img.shields.io/github/v/release/POuRIos/subforge-fa?style=for-the-badge&color=0284c7)](https://github.com/POuRIos/subforge-fa/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/POuRIos/subforge-fa/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/POuRIos/subforge-fa/actions)
[![Discussions](https://img.shields.io/github/discussions/POuRIos/subforge-fa?style=for-the-badge&color=f59e0b)](https://github.com/POuRIos/subforge-fa/discussions)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

🇬🇧 **English** | [🇮🇷 **فارسی (Persian README)**](README.fa.md) | [🌐 **Interactive Playground & Quiz**](https://pourios.github.io/subforge-fa/)

</div>

---

## See It in Action

<div align="center">
  <img src="assets/demo.gif" alt="SubForge FA 6-Phase Workflow Demo" width="88%" />
</div>

---

## Real Benchmark: Naive AI Prompt vs. SubForge FA

Verified live with `subforge verify` on our reproducible [Sintel (CC-BY 3.0) Benchmark](showcase/README.md): **Naive AI scores `1.0 / 100` (7 Hard Errors)** while **SubForge FA scores `100.0 / 100` (0 Errors)**.

<div align="center">
  <img src="assets/before-after.png" alt="Naive AI vs SubForge FA Sintel Benchmark" width="96%" />
</div>

---

## 30-Second One-Line Install

**Windows PowerShell (Installs Studio Edition into Antigravity):**
```powershell
irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.sh | bash
```

**Universal Agent Skills CLI (`skills.sh` — Claude Code / Cursor / Antigravity):**
```bash
npx skills add POuRIos/subforge-fa
```

---

## Choose Your Edition (3 Tailored Models)

SubForge FA ships in **3 standalone, purpose-built editions** so you can pick the exact balance of simplicity, studio QA precision, and audio/video synchronization for your setup:

| Feature / Requirement | 🟢 [Edition 1: Classic](editions/classic/README.md) | 🔵 [Edition 2: Studio](editions/studio/README.md) | 🟣 [Edition 3: Cinema](editions/cinema/README.md) |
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
| **Release Archive (`v1.0.0`)** | `SubForge-FA-v1.0.0-Classic.zip` | `SubForge-FA-v1.0.0-Studio.zip` | `SubForge-FA-v1.0.0-Cinema.zip` |

### Which Edition Should I Pick?
- **Pick 🟢 [Classic](editions/classic/README.md)** if your `.srt` files are already synced and you want a **zero-dependency** drop-in skill that runs anywhere in 10 seconds.
- **Pick 🔵 [Studio](editions/studio/README.md)** *(Recommended for 80% of users)* if you want **10/10 studio quality** (14-gate anti-hallucination QA, Virastar typography, FFT AR/FR calibration, TV series batch mode, Subtitle Doctor) **without** installing FFmpeg or Whisper.
- **Pick 🟣 [Cinema](editions/cinema/README.md)** if you work directly with `.mkv`/`.mp4` video files and want **0% sync drift** (3-second Zero-ML VAD sync, 5-point Whisper word verification, Theatrical/Unrated cut-jump localization, and MKV stream extraction).

---

## Architecture Overview (Full Cinema Pipeline)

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
Download the archive for **Classic**, **Studio**, or **Cinema** from [GitHub Releases](https://github.com/POuRIos/subforge-fa/releases) (`.zip` or `.skill`), and extract it into your agent's skills directory:
- **Antigravity:** `~/.gemini/config/skills/<edition-folder>`
- **Claude Code:** `~/.claude/skills/<edition-folder>`
- **Cursor / Project-local:** `.cursor/skills/<edition-folder>` or `.agents/skills/<edition-folder>`

Then install only the dependencies for your chosen edition:
- **Classic:** *(Nothing to install!)*
- **Studio:** `pip install -r requirements.txt`
- **Cinema:** `pip install -r requirements.txt` (+ optional `pip install -r requirements-whisper.txt`) + FFmpeg on `PATH`

### Option 2: Install Full CLI Package (`subforge`)
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## Documentation
- **Edition Guides:** [🟢 Classic Guide](editions/classic/README.md) • [🔵 Studio Guide](editions/studio/README.md) • [🟣 Cinema Guide](editions/cinema/README.md)
- **Architecture & QA:** [Architecture](docs/architecture.md) • [14-Gate QA Specification](docs/qa-gates.md)
- **CLI Reference:** [English](docs/cli-reference.md) | [فارسی](docs/cli-reference.fa.md)
- **Craft Playbook:** [Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [Changelog](CHANGELOG.md) • [Contributing](CONTRIBUTING.md) • [Security Policy](SECURITY.md)

## License
Distributed under the [MIT License](LICENSE). Copyright © 2026 POuRIos.
