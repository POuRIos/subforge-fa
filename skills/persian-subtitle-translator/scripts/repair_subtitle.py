#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Standalone Subtitle Doctor (repair_subtitle.py) for SubForge FA.
Repairs any existing messy Persian subtitle (.srt/.vtt/.ass) in one command:
  - Auto-decodes UTF-8/BOM/UTF-16/Windows-1256/Windows-1252
  - Strips spam & invalid timestamps
  - Applies Virastar-grade Persian normalization & Arabic ي/ك cleanup
  - Splits merged two-speaker lines & balances long lines (<=42ch, <=2 lines)
  - Repairs zero-duration cues, same-layer overlaps, optional time shift & FPS conversion
  - Wraps player-safe BiDi RTL + <i> + {\an8} and reports before/after Studio QA Score
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from .srt_utils import (
        apply_transform,
        balance_persian_lines,
        format_bidi_srt_line,
        is_uploader_spam,
        ms_to_srt,
        normalize_persian_safe,
        parse_subtitle_detailed,
        strip_subtitle_tags,
        write_ass_bytes,
        write_srt_bytes,
        write_vtt_bytes,
    )
    from .verify_subtitles import audit_subtitle
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from srt_utils import (
        apply_transform,
        balance_persian_lines,
        format_bidi_srt_line,
        is_uploader_spam,
        ms_to_srt,
        normalize_persian_safe,
        parse_subtitle_detailed,
        strip_subtitle_tags,
        write_ass_bytes,
        write_srt_bytes,
        write_vtt_bytes,
    )
    from verify_subtitles import audit_subtitle


def repair_subtitle_file(
    in_path: Path,
    out_path: Path | None = None,
    shift_ms: int = 0,
    fps_from: float | None = None,
    fps_to: float | None = None,
    wrap_lines: bool = True,
    max_line_len: int = 42,
    comfort_timing: bool = False,
    fmt: str = "srt",
) -> dict[str, Any]:
    in_path = Path(in_path)
    if out_path is None:
        out_path = in_path.with_name(f"{in_path.stem}.repaired.{fmt}")

    before_qa = None
    if in_path.suffix.lower() == ".srt":
        try:
            before_qa = audit_subtitle(in_path)
        except Exception:
            before_qa = None

    parsed = parse_subtitle_detailed(in_path, source="fa")
    raw_cues = parsed["cues"]
    cues = [c for i, c in enumerate(raw_cues) if not is_uploader_spam(c, len(raw_cues), i)]

    scale = 1.0
    if fps_from and fps_to and fps_to > 0:
        scale = float(fps_from) / float(fps_to)
    if abs(scale - 1.0) > 1e-6 or shift_ms != 0:
        cues = apply_transform(cues, scale=scale, offset_ms=shift_ms)

    assembled: list[dict[str, Any]] = []
    for c in cues:
        norm_fa = normalize_persian_safe(c.text)
        if not norm_fa.strip():
            continue
        balanced = balance_persian_lines(norm_fa, max_line_len=max_line_len) if wrap_lines else norm_fa
        lines = [ln.strip() for ln in balanced.split("\n") if ln.strip()]
        if not lines:
            continue
        formatted_lines = [
            format_bidi_srt_line(ln, pos_tag=(c.pos_tag if l_idx == 0 else ""), italic=c.italic)
            for l_idx, ln in enumerate(lines)
        ]
        assembled.append({
            "master_id": c.id,
            "start_ms": c.start_ms,
            "end_ms": c.end_ms,
            "pos_tag": c.pos_tag,
            "plain_len": len(strip_subtitle_tags(" ".join(lines))),
            "text": "\n".join(formatted_lines),
        })

    assembled.sort(key=lambda x: (x["start_ms"], x["master_id"]))
    for item in assembled:
        if item["end_ms"] <= item["start_ms"]:
            item["end_ms"] = item["start_ms"] + 800

    if comfort_timing:
        for i, cur in enumerate(assembled):
            dur_ms = cur["end_ms"] - cur["start_ms"]
            cps = cur["plain_len"] / max(0.1, dur_ms / 1000.0)
            if cps > 24.0 and dur_ms < 1400:
                needed_ms = int((cur["plain_len"] / 20.0) * 1000)
                max_allowed = cur["start_ms"] + min(3000, max(1400, needed_ms))
                new_end = min(max_allowed, assembled[i + 1]["start_ms"] - 80) if i + 1 < len(assembled) else max_allowed
                if new_end > cur["end_ms"] + 150:
                    cur["end_ms"] = new_end

    for i in range(len(assembled) - 1):
        cur, nxt = assembled[i], assembled[i + 1]
        if cur["end_ms"] > nxt["start_ms"] and (bool(cur["pos_tag"]) == bool(nxt["pos_tag"])):
            if nxt["start_ms"] - cur["start_ms"] >= 200:
                cur["end_ms"] = nxt["start_ms"] - 1

    if fmt == "vtt":
        raw_bytes = write_vtt_bytes(assembled)
    elif fmt == "ass":
        raw_bytes = write_ass_bytes(assembled, title=in_path.stem)
    else:
        blocks = [
            f"{seq}\n{ms_to_srt(item['start_ms'])} --> {ms_to_srt(item['end_ms'])}\n{item['text']}"
            for seq, item in enumerate(assembled, 1)
        ]
        raw_bytes = write_srt_bytes(blocks)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw_bytes)

    after_qa = audit_subtitle(out_path) if fmt == "srt" else None
    return {
        "input_path": str(in_path),
        "input_encoding": parsed["encoding"],
        "output_path": str(out_path),
        "format": fmt,
        "cues_in": len(raw_cues),
        "cues_out": len(assembled),
        "invalid_dropped": len(parsed["invalid_blocks"]),
        "scale_applied": round(scale, 6),
        "shift_ms_applied": shift_ms,
        "score_before": before_qa["studio_score_100"] if before_qa else None,
        "score_after": after_qa["studio_score_100"] if after_qa else None,
        "passed_after": after_qa["passed"] if after_qa else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA Standalone Subtitle Doctor")
    parser.add_argument("--in", dest="in_path", required=True, type=Path, help="Input messy subtitle (.srt/.vtt/.ass)")
    parser.add_argument("--out", dest="out_path", type=Path, help="Output repaired subtitle path")
    parser.add_argument("--shift-ms", type=int, default=0, help="Constant time shift in milliseconds (e.g. +1500 or -800)")
    parser.add_argument("--fps-from", type=float, help="Source FPS (e.g. 25)")
    parser.add_argument("--fps-to", type=float, help="Target FPS (e.g. 23.976)")
    parser.add_argument("--max-line-len", type=int, default=42, help="Target max chars per line (default: 42)")
    parser.add_argument("--no-wrap", action="store_true", help="Disable line wrapping")
    parser.add_argument("--comfort-timing", action="store_true", help="Extend short high-CPS cues into trailing silence")
    parser.add_argument("--format", choices=("srt", "vtt", "ass"), default="srt", help="Output format (default: srt)")
    args = parser.parse_args(argv)

    if not args.in_path.exists():
        print(f"[FATAL] Input file not found: {args.in_path}", file=sys.stderr)
        return 1

    rep = repair_subtitle_file(
        in_path=args.in_path,
        out_path=args.out_path,
        shift_ms=args.shift_ms,
        fps_from=args.fps_from,
        fps_to=args.fps_to,
        wrap_lines=not args.no_wrap,
        max_line_len=args.max_line_len,
        comfort_timing=args.comfort_timing,
        fmt=args.format,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
