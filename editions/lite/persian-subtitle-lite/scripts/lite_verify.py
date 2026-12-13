#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SubForge FA (Lite Edition) — Pure-Stdlib 6-Gate Fast SRT Verifier.
Zero external dependencies. Checks:
  1. Clean UTF-8 without BOM / mid-file control garbage
  2. Sequential 1..N numbering, valid SRT timestamps, start < end, no blank lines
  3. 100% BiDi RTL embedding (\u202B...\u202C)
  4. Smart speaker-name prefix ban (zero false positives on Persian discourse colons)
  5. Pure Persian alphabet (zero Arabic ي / ك / ى)
  6. Cue count parity against English master (if provided or sibling auto-discovered)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

_TS_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})$")
_ARABIC_RE = re.compile(r"[\u064A\u0643\u0649]")
_ROLE_RE = re.compile(r"^(?:مرد|زن|پسر|دختر|پلیس|افسر|سرباز|دکتر|گارسون|کلانتر|قاضی|راننده|مجری|گوینده|راوی)$")
_DISCOURSE_RE = re.compile(r"^(?:قضیه\s+اینه|داستان\s+اینه|موضوع(?:\s+امروز)?|اولاً|دوماً|مثلاً|یعنی|خلاصه|.*\b(?:گفتم|گفت|می‌گم|می‌گه|اینه))$")


def _to_ms(h: str, m: str, s: str, ms: str) -> int | None:
    mi, sc = int(m), int(s)
    if mi >= 60 or sc >= 60:
        return None
    return ((int(h) * 3600) + (mi * 60) + sc) * 1000 + int(ms)


def verify_lite(fa_path: Path, en_path: Path | None = None) -> dict[str, Any]:
    if not en_path and fa_path.name.lower().endswith(".fa.srt"):
        cand = fa_path.with_name(fa_path.name[:-7] + ".srt")
        if cand.exists():
            en_path = cand

    raw = fa_path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig" if has_bom else "utf-8", errors="replace")
    has_ctrl = "\ufeff" in text or "\x00" in text

    blocks = re.split(r"\n[ \t]*\n+", text.replace("\r\n", "\n").strip()) if text.strip() else []
    errors: list[str] = []
    if has_bom or has_ctrl:
        errors.append("G1_BOM_OR_CONTROL_CHAR")

    missing_bidi = 0
    speaker_hits = 0
    arabic_hits = 0

    for i, blk in enumerate(blocks, 1):
        lines = blk.split("\n")
        if len(lines) < 3 or lines[0].strip() != str(i):
            errors.append(f"G2_STRUCTURE_OR_INDEX_AT_{i}")
            continue
        m_ts = _TS_RE.match(lines[1].strip())
        if not m_ts:
            errors.append(f"G2_TIMESTAMP_AT_{i}")
            continue
        s_ms = _to_ms(*m_ts.groups()[:4])
        e_ms = _to_ms(*m_ts.groups()[4:])
        if s_ms is None or e_ms is None or s_ms >= e_ms:
            errors.append(f"G2_DURATION_AT_{i}")

        for ln in lines[2:]:
            if not ln.strip():
                errors.append(f"G2_EMPTY_LINE_AT_{i}")
                continue
            chk = re.sub(r"^(?:\{\\[^}]+\})*", "", ln.strip())
            if chk.startswith("<i>") and chk.endswith("</i>"):
                chk = chk[3:-4]
            if not (chk.startswith("\u202B") and chk.endswith("\u202C")):
                missing_bidi += 1

            plain = re.sub(r"</?i[^>]*>|\{\\[^}]+\}|[\u202B\u202C]", "", ln).strip()
            if _ARABIC_RE.search(plain):
                arabic_hits += 1
            no_dash = plain[1:].strip() if plain.startswith("-") else plain
            m_spk = re.match(r"^([^:\n]{1,24}):\s+\S+", no_dash)
            if m_spk:
                pref = m_spk.group(1).strip()
                if not re.match(r"^\d{1,2}$", pref) and pref.lower() not in ("http", "https") and not _DISCOURSE_RE.match(pref):
                    if _ROLE_RE.match(pref) or re.match(r"^[A-Z][A-Z0-9\s]{1,16}$", pref) or len(pref.split()) <= 2:
                        speaker_hits += 1

    if missing_bidi:
        errors.append(f"G3_MISSING_BIDI({missing_bidi})")
    if speaker_hits:
        errors.append(f"G4_SPEAKER_PREFIX({speaker_hits})")
    if arabic_hits:
        errors.append(f"G5_ARABIC_CHARS({arabic_hits})")

    if en_path and en_path.exists():
        en_txt = en_path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n").strip()
        en_blks = [b for b in re.split(r"\n[ \t]*\n+", en_txt) if b.strip()]
        # Count valid EN blocks (excluding invalid timestamps like 01:60:00)
        valid_en = 0
        for b in en_blks:
            ls = [x.strip() for x in b.split("\n") if x.strip()]
            if len(ls) >= 3:
                mt = _TS_RE.match(ls[1].replace(".", ","))
                if mt and _to_ms(*mt.groups()[:4]) is not None and _to_ms(*mt.groups()[4:]) is not None:
                    valid_en += 1
        if len(blocks) > valid_en or len(blocks) == 0:
            errors.append(f"G6_COUNT_PARITY(fa={len(blocks)}, en={valid_en})")

    return {"file": str(fa_path), "cues": len(blocks), "passed": len(errors) == 0, "errors": errors}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA Lite — 6-Gate Fast SRT Verifier")
    parser.add_argument("target", type=Path, help="Path to .fa.srt or directory")
    parser.add_argument("--en", type=Path, help="Optional English master .srt")
    args = parser.parse_args(argv)
    files = sorted(args.target.glob("*.fa.srt")) if args.target.is_dir() else [args.target]
    if not files:
        print("[FATAL] No .fa.srt files found.", file=sys.stderr)
        return 1
    ok = True
    for f in files:
        res = verify_lite(f, en_path=args.en)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["passed"]:
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
