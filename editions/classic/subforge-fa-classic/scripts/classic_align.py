#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SubForge FA (Classic Edition) — Pure-Stdlib EN/AR/FR Subtitle Aligner & Chunker.
Zero external dependencies (Python 3.10+ standard library only).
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


_SRT_TS_RE = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})$")
_SPAM_RE = re.compile(
    r"(?:opensubtitles|subscene|addic7ed|podnapisi|yify|yts\.|hd-bb\.org|"
    r"subtitles?\s+by|synced?\s+(?:and\s+)?corrected\s+by|visit\s+us\s+at|https?://|www\.)",
    re.IGNORECASE,
)
_ACOUSTIC_ONLY_RE = re.compile(r"^\s*(?:-\s*)?(?:[\(\[][^)\]]+[\)\]]\s*)+$", re.DOTALL)
_FOREIGN_TAG_RE = re.compile(
    r"[\(\[]\s*(?:SPEAKING|IN|TALKING IN)\s+(?:MANDARIN|CHINESE|CANTONESE|SPANISH|RUSSIAN|FRENCH|ARABIC|GERMAN|JAPANESE|FOREIGN)[^)\]]*[\)\]]",
    re.IGNORECASE,
)


def read_text_stdlib(path: Path) -> tuple[str, str]:
    raw = Path(path).read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace").replace("\ufeff", ""), "utf-8-sig"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace").replace("\ufeff", ""), "utf-16"
    try:
        return raw.decode("utf-8", errors="strict").replace("\ufeff", ""), "utf-8"
    except UnicodeDecodeError:
        for enc in ("cp1256", "cp1252", "latin-1"):
            try:
                return raw.decode(enc).replace("\ufeff", ""), enc
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace").replace("\ufeff", ""), "utf-8-replace"


def srt_to_ms(ts: str) -> int | None:
    m = _SRT_TS_RE.match(ts.strip())
    if not m:
        return None
    hh, mm, ss, mmm = m.groups()
    h, mi, s = int(hh), int(mm), int(ss)
    if mi >= 60 or s >= 60:
        return None
    return ((h * 3600) + (mi * 60) + s) * 1000 + int(mmm.ljust(3, "0")[:3])


def parse_srt_stdlib(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    text, enc = read_text_stdlib(path)
    norm = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    blocks = re.split(r"\n[ \t]*\n+", norm) if norm else []
    cues: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    ts_re = re.compile(r"^([^\s]+)\s*-->\s*([^\s]+)(?:\s+.*)?$")

    for blk_no, blk in enumerate(blocks, 1):
        lines = [ln.rstrip() for ln in blk.split("\n") if ln.strip()]
        if not lines:
            continue
        pos = 1 if re.match(r"^\d+$", lines[0].strip()) else 0
        if pos >= len(lines):
            invalid.append({"block_no": blk_no, "reason": "missing_timestamp"})
            continue
        m_ts = ts_re.match(lines[pos].strip())
        if not m_ts:
            invalid.append({"block_no": blk_no, "reason": "malformed_timestamp"})
            continue
        s_ms, e_ms = srt_to_ms(m_ts.group(1)), srt_to_ms(m_ts.group(2))
        if s_ms is None or e_ms is None:
            invalid.append({"block_no": blk_no, "reason": "invalid_timestamp_range"})
            continue
        body = "\n".join(lines[pos + 1 :]).strip()
        if not body:
            continue
        pos_tag = "{\\an8}" if re.search(r"\{\\(?:an[789]|a6)\}", body, re.I) else ""
        italic = bool(re.search(r"<i>", body, re.I))
        cues.append({
            "orig_id": int(lines[0].strip()) if pos == 1 else len(cues) + 1,
            "start_ms": s_ms,
            "end_ms": e_ms,
            "time_str": f"{m_ts.group(1).replace('.', ',')} --> {m_ts.group(2).replace('.', ',')}",
            "text": re.sub(r"\{\\[^}]+\}", "", body).strip(),
            "pos_tag": pos_tag,
            "italic": italic,
        })
    return cues, invalid, enc


def _strip_tags(s: str) -> str:
    return re.sub(r"</?i[^>]*>|\{\\[^}]+\}", "", s, flags=re.I).strip()


def _is_spam(cue: dict[str, Any], idx: int, total: int) -> bool:
    plain = _strip_tags(cue["text"])
    near_edge = idx < 6 or idx >= max(0, total - 6)
    return bool(near_edge and _SPAM_RE.search(plain))


def _is_pure_sdh(cue: dict[str, Any]) -> bool:
    plain = _strip_tags(cue["text"])
    if "♪" in plain or "♫" in plain:
        return False
    if _FOREIGN_TAG_RE.search(plain):
        return False
    return bool(_ACOUSTIC_ONLY_RE.match(plain))


def _match_aux(ref: dict[str, Any], aux_cues: list[dict[str, Any]], max_gap_ms: int = 2000) -> str:
    best_dist = max_gap_ms + 1
    matches: list[str] = []
    for ac in aux_cues:
        ov = max(0, min(ref["end_ms"], ac["end_ms"]) - max(ref["start_ms"], ac["start_ms"]))
        if ov > 0:
            matches.append(_strip_tags(ac["text"]).replace("\n", " / "))
    if matches:
        return " | ".join(matches)
    ref_mid = (ref["start_ms"] + ref["end_ms"]) / 2.0
    best_txt = ""
    for ac in aux_cues:
        dist = abs(((ac["start_ms"] + ac["end_ms"]) / 2.0) - ref_mid)
        if dist < best_dist:
            best_dist = dist
            best_txt = _strip_tags(ac["text"]).replace("\n", " / ")
    return best_txt


def align_classic(
    en_path: Path,
    out_dir: Path,
    ar_path: Path | None = None,
    fr_path: Path | None = None,
    chunk_size: int = 80,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    chunks_dir = out_dir / "chunks"
    trans_dir = out_dir / "translations"
    chunks_dir.mkdir(exist_ok=True)
    trans_dir.mkdir(exist_ok=True)

    en_cues, invalid_en, en_enc = parse_srt_stdlib(en_path)
    ar_cues = parse_srt_stdlib(ar_path)[0] if (ar_path and ar_path.exists()) else []
    fr_cues = parse_srt_stdlib(fr_path)[0] if (fr_path and fr_path.exists()) else []

    records: list[dict[str, Any]] = []
    sdh_skipped = 0
    spam_skipped = 0

    for i, c in enumerate(en_cues):
        if _is_spam(c, i, len(en_cues)):
            spam_skipped += 1
            continue
        sdh_only = _is_pure_sdh(c)
        if sdh_only:
            sdh_skipped += 1
        rec_id = len(records) + 1
        records.append({
            "id": rec_id,
            "start_ms": c["start_ms"],
            "end_ms": c["end_ms"],
            "time_str": c["time_str"],
            "en": "" if sdh_only else c["text"],
            "ar": "" if (sdh_only or not ar_cues) else _match_aux(c, ar_cues),
            "fr": "" if (sdh_only or not fr_cues) else _match_aux(c, fr_cues),
            "pos_tag": c["pos_tag"],
            "italic": c["italic"],
            "sdh_only": sdh_only,
        })

    # Extract French {\an8} cues as hardsub helper reference
    fr_hardsubs = [
        {"time_str": fc["time_str"], "start_ms": fc["start_ms"], "end_ms": fc["end_ms"], "fr": fc["text"]}
        for fc in fr_cues
        if fc["pos_tag"] == "{\\an8}"
    ]
    (out_dir / "fr_hardsubs.json").write_text(json.dumps(fr_hardsubs, ensure_ascii=False, indent=2), encoding="utf-8")

    master = {
        "master_en_path": str(en_path.resolve()),
        "recommended_output_name": f"{en_path.stem}.fa.srt",
        "en_encoding": en_enc,
        "stats": {
            "total_records": len(records),
            "translatable_cues": sum(1 for r in records if not r["sdh_only"]),
            "sdh_skipped": sdh_skipped,
            "spam_skipped": spam_skipped,
            "invalid_en_blocks": len(invalid_en),
            "fr_an8_hardsubs": len(fr_hardsubs),
        },
        "cues": records,
    }
    (out_dir / "master.json").write_text(json.dumps(master, ensure_ascii=False, indent=2), encoding="utf-8")

    translatable = [r for r in records if not r["sdh_only"]]
    for old in chunks_dir.glob("chunk_*.json"):
        old.unlink()
    n_chunks = 0
    for c_idx, pos in enumerate(range(0, len(translatable), chunk_size), 1):
        batch = translatable[pos : pos + chunk_size]
        doc = {
            "chunk_id": c_idx,
            "cues": [{"id": r["id"], "time_str": r["time_str"], "en": r["en"], "ar": r["ar"], "fr": r["fr"]} for r in batch],
        }
        (chunks_dir / f"chunk_{c_idx:02d}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        n_chunks += 1

    summary = {"work_dir": str(out_dir.resolve()), "chunks": n_chunks, **master["stats"]}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA Classic — Zero-Dependency EN/AR/FR Aligner")
    parser.add_argument("--en", required=True, type=Path, help="Master English .srt")
    parser.add_argument("--ar", type=Path, help="Optional Arabic reference .srt")
    parser.add_argument("--fr", type=Path, help="Optional French reference .srt")
    parser.add_argument("--out", required=True, type=Path, help="Output work directory")
    parser.add_argument("--chunk-size", type=int, default=80, help="Cues per chunk (default: 80)")
    args = parser.parse_args(argv)
    if not args.en.exists():
        print(f"[FATAL] File not found: {args.en}", file=sys.stderr)
        return 1
    align_classic(args.en, args.out, ar_path=args.ar, fr_path=args.fr, chunk_size=args.chunk_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
