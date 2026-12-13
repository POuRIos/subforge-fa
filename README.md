<p align="center">
  <img src="assets/hero-banner.png" alt="SubForge FA — Persian subtitle translation, acoustic audio sync, and Virastar verification" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/POuRIos/subforge-fa/releases"><img src="https://img.shields.io/github/v/release/POuRIos/subforge-fa?color=d4a359" alt="Release" /></a>
  <a href="https://github.com/POuRIos/subforge-fa/actions"><img src="https://img.shields.io/github/actions/workflow/status/POuRIos/subforge-fa/ci.yml?branch=main" alt="CI" /></a>
  <a href="https://pourios.github.io/subforge-fa/"><img src="https://img.shields.io/badge/playground-live-52b788" alt="Live Playground" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8d8579" alt="MIT License" /></a>
  <br />
  <a href="README.md">English</a> • <a href="README.fa.md">فارسی</a> • <a href="https://pourios.github.io/subforge-fa/">Interactive Playground</a> • <a href="https://github.com/POuRIos/subforge-fa/discussions">Discussions</a>
</p>

**SubForge FA** is a Persian (Farsi) subtitle localization pipeline and AI agent skill (for Claude Code, Cursor, and Antigravity). It separates deterministic timing, audio sync, and Persian orthography from creative translation so dialogue stays locked to the film and reads naturally.

Most AI subtitle runs fail for predictable reasons: models merge or drop cues mid-film, shift timestamps, leave `Speaker:` prefixes on every line, strip song lyrics, confuse singular/plural imperatives, or write Arabic `ي`/`ك` with broken RTL punctuation. SubForge FA hands all mechanical checks to Python scripts and leaves only the translation itself to the model.

---

## Editions

Three self-contained editions built from the same core, named after what each one does:

| Capability | [Sade](editions/sade/README.md) (*ساده*) | [Virast](editions/virast/README.md) (*ویراست*) | [Parde](editions/parde/README.md) (*پرده*) |
| :--- | :---: | :---: | :---: |
| **Workflow** | Already-synced `.srt` files | Subtitle-only editing & QA | Full video + audio + subtitles |
| **Python packages** | **None** (stdlib only) | `numpy`, `scipy`, `charset-normalizer` | `numpy`, `scipy`, `charset-normalizer` (+ optional `openai-whisper`) |
| **FFmpeg required?** | No | No | Yes |
| **`cp1256` / UTF-8 (no BOM) & BiDi RTL** | Yes | Yes | Yes |
| **Arabic grammar & French `{\an8}` hardsubs** | Yes | Yes (+ FFT calibration & trust gate) | Yes (+ FFT calibration & trust gate) |
| **Locked `bible.json` & `<=60`-cue chunks** | — | Yes | Yes |
| **Virastar ZWNJ, line wrap, `.vtt`/`.ass` export** | — | Yes | Yes |
| **14-gate QA (`DRIFT_CLUSTER` + 0–100 score)** | 6-gate check | Full 14 gates | Full 14 gates |
| **Standalone `repair` & TV season `batch`** | — | Yes | Yes |
| **Acoustic video sync (`vad` / `whisper`) & MKV extract** | — | — | Yes |
| **Release archive (`v1.0.0`)** | `SubForge-FA-v1.0.0-Sade.zip` | `SubForge-FA-v1.0.0-Virast.zip` | `SubForge-FA-v1.0.0-Parde.zip` |

- Pick **[Sade](editions/sade/README.md)** if your `.srt` tracks are already synced and you want zero third-party installs.
- Pick **[Virast](editions/virast/README.md)** if you work from subtitle files and want full 14-gate QA, Virastar ZWNJ, FFT cross-track sync, and TV season batching without FFmpeg.
- Pick **[Parde](editions/parde/README.md)** if you have `.mkv`/`.mp4` video files and want acoustic VAD/Whisper sync, cut-jump localization, and MKV track extraction.

---

## Walkthrough

<p align="center">
  <img src="assets/demo.gif" alt="SubForge FA 6-phase workflow" width="88%" />
</p>

---

## Measured Benchmark (Sintel CC-BY 3.0)

Evaluated live with `subforge verify` on our reproducible [Sintel benchmark](showcase/README.md): an unassisted LLM output scores **1.0 / 100** (7 hard errors, 3 warnings), while SubForge FA scores **100.0 / 100** (0 errors).

<p align="center">
  <img src="assets/before-after.png" alt="Sintel benchmark comparison" width="96%" />
</p>

---

## Installation

**Windows PowerShell** (installs `Virast` into Antigravity by default; pass `-Edition sade|virast|parde`):
```powershell
irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.sh | bash
```

**Agent Skills CLI (`skills.sh` — Claude Code / Cursor / Antigravity):**
```bash
npx skills add POuRIos/subforge-fa
```

**Python CLI (`subforge`):**
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## Architecture

```mermaid
flowchart LR
    V["Video (.mkv/.mp4) + EN/AR/FR Subs"] --> P0["Phase 0: sync_audio.py<br/>(VAD / Whisper + MKV Inspect)"]
    P0 --> P1["Phase 1: prepare_workpack.py<br/>(FFT AR/FR Sync + SDH + Hardsub)"]
    P1 --> B["Locked bible.json"]
    P1 --> P2["Phase 2: <=60-Cue Chunks<br/>+ validate_chunk.py"]
    B --> P2
    P2 --> P3["Phase 3: build_subtitle.py<br/>(1:1 Lock + Virastar + BiDi)"]
    P3 --> P4["Phase 4: verify_subtitles.py<br/>(14-Gate QA + 0-100 Score)"]
    P4 -->|Score < 95 or Hard Errors| P2
    P4 -->|PASS| OUT["Single Output:<br/><Original_EN>.fa.srt / .vtt / .ass"]
```

## Documentation
- **Editions:** [Sade](editions/sade/README.md) • [Virast](editions/virast/README.md) • [Parde](editions/parde/README.md)
- **Specs:** [Architecture](docs/architecture.md) • [14-Gate QA](docs/qa-gates.md) • [CLI Reference](docs/cli-reference.md) ([فارسی](docs/cli-reference.fa.md))
- **Localization Craft:** [Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [Changelog](CHANGELOG.md) • [Contributing](CONTRIBUTING.md) • [Security](SECURITY.md) • [MIT License](LICENSE)
