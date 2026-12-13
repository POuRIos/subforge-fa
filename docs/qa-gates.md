# 14-Gate Studio QA Specification

Every `.fa.srt` subtitle is evaluated across 14 deterministic gates and assigned a **Studio Score (0–100)**.

## Hard Gates (Blocking Delivery)

| Gate | Name | What It Enforces |
| :--- | :--- | :--- |
| **G1** | Encoding & Control Hygiene | Clean UTF-8 without BOM (`bytes[:3] != b'\xef\xbb\xbf'`), zero `\ufeff` or `\x00`. |
| **G2** | SRT Structure & Player Safety | Sequential `1..N`, valid `HH:MM:SS,mmm`, `start < end`, monotonic starts, zero same-layer overlaps (allows dual-layer `{\an8}`), zero internal blank lines, balanced `<i>...</i>`. |
| **G3** | BiDi RTL Integrity | Every line wrapped in `\u202B...\u202C` after `{\an8}` and outer `<i>`. |
| **G4** | Smart Speaker Prefix Ban | Blocks `Name:` / `ROLE:` prefixes without false-flagging Persian discourse colons (`قضیه اینه:`, `گفتم:`). |
| **G5** | Pure Persian Alphabet | Zero Arabic `ي` (`\u064A`), `ك` (`\u0643`), or `ى` (`\u0649`). |
| **G6** | 1-to-1 Parity | Exact cue count and `start_ms` parity (±50ms) against non-SDH English master. |
| **G7** | Anti-Hallucination Drift | Sliding 6-cue window detects `DRIFT_CLUSTER` (≥3 mismatches across `DASH`, `Q`, `NUM`, `LEN`, `ENTITY_DROP`). |
| **G8** | Glossary Lock | Affix-aware detection of forbidden name/term variants from `bible.json`. |
| **G9** (Layout) | Layout Invariants | Hard fail on >2 lines per cue or merged two-speaker `- ... - ...` on one line. |
| **G10** | Translator Note Ban | Hard fail when `>= 3` bracketed `[...]` or `(...)` Persian glosses appear. |

## Polish Gates (Pass 2 Queue; Blocking under `--strict`)

| Gate | Name | What It Audits |
| :--- | :--- | :--- |
| **G9** (Readability) | Line Length & CPS | Flags lines `> 45` chars and cues with `CPS > 24`. |
| **G11** | Italics & Songs | Flags lost `<i>` or `♪` compared to English master. |
| **G12** | Virastar Orthography | Flags missing ZWNJ (`می‌`, `نمی‌`, `ها`), typos (`ابلفضل`, `تروخدا`), and accidental duplicate words (dynamic character-aware allowlist). |
| **G13** | Register & Latin Leaks | Flags bookish verb leaks in colloquial profiles and stray untranslated Latin words. |
| **G14** | Timing Comfort | Flags flash cues (`<450ms`), stuck cues (`>10s`), and silent gaps `>180s`. |
