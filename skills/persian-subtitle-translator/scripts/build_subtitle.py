#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic 1-to-1 Subtitle Assembler for SubForge FA.
Joins workpack/translations/chunk_*.json strictly on immutable cue IDs from
workpack/master_timeline.json, enforces zero-drop completeness, balances Persian
lines linguistically, handles dual-layer {\an8} overlaps cleanly, optionally applies
--comfort-timing, and exports Clean UTF-8 (no BOM) in .srt, .vtt, or .ass format.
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
        balance_persian_lines,
        format_bidi_srt_line,
        ms_to_srt,
        normalize_persian_safe,
        strip_subtitle_tags,
        write_ass_bytes,
        write_srt_bytes,
        write_vtt_bytes,
    )
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from srt_utils import (
        balance_persian_lines,
        format_bidi_srt_line,
        ms_to_srt,
        normalize_persian_safe,
        strip_subtitle_tags,
        write_ass_bytes,
        write_srt_bytes,
        write_vtt_bytes,
    )


def _load_translations(workpack_dir: Path) -> tuple[dict[int, str], list[int], list[str]]:
    translations: dict[int, str] = {}
    duplicates: list[int] = []
    sources_used: list[str] = []

    trans_dir = workpack_dir / "translations"
    trans_files = sorted(trans_dir.glob("chunk_*.json")) if trans_dir.exists() else []

    if trans_files:
        for tf in trans_files:
            sources_used.append(tf.name)
            data = json.loads(tf.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "cues" in data and isinstance(data["cues"], list):
                items = [(int(c["id"]), c.get("fa", "")) for c in data["cues"]]
            elif isinstance(data, dict):
                items = [(int(k), v) for k, v in data.items()]
            else:
                raise ValueError(f"Unsupported translation JSON structure in {tf}")

            for cid, txt in items:
                if cid in translations:
                    duplicates.append(cid)
                translations[cid] = "" if txt is None else str(txt)
    else:
        chunks_dir = workpack_dir / "chunks"
        for cf in sorted(chunks_dir.glob("chunk_*.json")):
            sources_used.append(f"chunks/{cf.name}")
            data = json.loads(cf.read_text(encoding="utf-8"))
            for c in data.get("cues", []):
                cid = int(c["id"])
                txt = (c.get("fa") or "").strip()
                if txt:
                    if cid in translations:
                        duplicates.append(cid)
                    translations[cid] = txt

    return translations, sorted(set(duplicates)), sources_used


def build_srt(
    workpack_dir: Path,
    out_path: Path | None = None,
    wrap_lines: bool = True,
    max_line_len: int = 42,
    comfort_timing: bool = False,
    fmt: str = "srt",
) -> dict[str, Any]:
    master_path = workpack_dir / "master_timeline.json"
    if not master_path.exists():
        raise FileNotFoundError(f"master_timeline.json not found in {workpack_dir}")

    master_doc = json.loads(master_path.read_text(encoding="utf-8"))
    cues: list[dict[str, Any]] = master_doc["cues"]

    if out_path is None:
        master_en = Path(master_doc["master_en_path"])
        ext = f".fa.{fmt}"
        out_path = master_en.parent / f"{master_en.stem}{ext}"

    translations, duplicates, sources_used = _load_translations(workpack_dir)

    if duplicates:
        raise ValueError(f"[FATAL] Duplicate cue IDs across translation files: {duplicates[:20]}")

    expected_ids = {int(c["id"]) for c in cues if not c.get("sdh_only")}
    valid_all_ids = {int(c["id"]) for c in cues}

    extra_ids = sorted(set(translations.keys()) - valid_all_ids)
    missing_ids = sorted(cid for cid in expected_ids if cid not in translations or not translations[cid].strip())

    if extra_ids:
        raise ValueError(f"[FATAL] Unknown cue IDs not present in master_timeline.json: {extra_ids[:20]}")
    if missing_ids:
        raise ValueError(
            f"[FATAL] Missing or empty translations for {len(missing_ids)} required cues! "
            f"First missing IDs: {missing_ids[:25]}"
        )

    assembled: list[dict[str, Any]] = []
    auto_wrapped_count = 0
    for c in cues:
        if c.get("sdh_only"):
            continue
        cid = int(c["id"])
        raw_fa = translations[cid]
        norm_fa = normalize_persian_safe(raw_fa)

        if wrap_lines:
            balanced_fa = balance_persian_lines(norm_fa, max_line_len=max_line_len)
        else:
            balanced_fa = "\n".join(ln.strip() for ln in norm_fa.splitlines() if ln.strip())

        if balanced_fa != norm_fa:
            auto_wrapped_count += 1

        lines = [ln.strip() for ln in balanced_fa.split("\n") if ln.strip()]
        if not lines:
            raise ValueError(f"[FATAL] Cue #{cid} became empty after normalization.")

        pos_tag = c.get("pos_tag") or ""
        italic = bool(c.get("italic"))

        formatted_lines = []
        for l_idx, ln in enumerate(lines):
            line_pos = pos_tag if l_idx == 0 else ""
            formatted_lines.append(format_bidi_srt_line(ln, pos_tag=line_pos, italic=italic))

        assembled.append({
            "master_id": cid,
            "start_ms": int(c["start_ms"]),
            "end_ms": int(c["end_ms"]),
            "pos_tag": pos_tag,
            "plain_len": len(strip_subtitle_tags(" ".join(lines))),
            "text": "\n".join(formatted_lines),
        })

    # Monotonic sort & player-safe timestamp sanitization
    assembled.sort(key=lambda x: (x["start_ms"], x["master_id"]))
    bumped_end_count = 0
    deoverlapped_count = 0
    dual_layer_overlaps = 0
    comfort_extended_count = 0
    remaining_overlaps: list[dict[str, Any]] = []

    for item in assembled:
        if item["end_ms"] <= item["start_ms"]:
            item["end_ms"] = item["start_ms"] + 800
            bumped_end_count += 1

    # Optional --comfort-timing: extend short high-CPS cues into trailing silence (never alter start_ms!)
    if comfort_timing:
        for i in range(len(assembled)):
            cur = assembled[i]
            dur_ms = cur["end_ms"] - cur["start_ms"]
            cps = cur["plain_len"] / max(0.1, dur_ms / 1000.0)
            if cps > 24.0 and dur_ms < 1400:
                needed_ms = int((cur["plain_len"] / 20.0) * 1000)
                max_allowed = cur["start_ms"] + min(3000, max(1400, needed_ms))
                if i + 1 < len(assembled):
                    gap_cap = assembled[i + 1]["start_ms"] - 80
                    new_end = min(max_allowed, gap_cap)
                else:
                    new_end = max_allowed
                if new_end > cur["end_ms"] + 150:
                    cur["end_ms"] = new_end
                    comfort_extended_count += 1

    for i in range(len(assembled) - 1):
        cur = assembled[i]
        nxt = assembled[i + 1]
        if cur["end_ms"] > nxt["start_ms"]:
            # Dual-layer caption ({\an8} top + bottom) is legitimate simultaneous display
            if bool(cur["pos_tag"]) != bool(nxt["pos_tag"]):
                dual_layer_overlaps += 1
                continue
            if nxt["start_ms"] - cur["start_ms"] >= 200:
                cur["end_ms"] = nxt["start_ms"] - 1
                deoverlapped_count += 1
            else:
                remaining_overlaps.append({
                    "seq": i + 1,
                    "master_id": cur["master_id"],
                    "end_ms": cur["end_ms"],
                    "next_start_ms": nxt["start_ms"],
                })

    if fmt == "vtt":
        raw_bytes = write_vtt_bytes(assembled)
    elif fmt == "ass":
        raw_bytes = write_ass_bytes(assembled, title=Path(master_doc["master_en_name"]).stem)
    else:
        blocks = [
            f"{seq}\n{ms_to_srt(item['start_ms'])} --> {ms_to_srt(item['end_ms'])}\n{item['text']}"
            for seq, item in enumerate(assembled, 1)
        ]
        raw_bytes = write_srt_bytes(blocks)
        assert raw_bytes.startswith(b"1\n"), "Output SRT must start cleanly with cue 1"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw_bytes)

    report = {
        "output_path": str(out_path.resolve()),
        "format": fmt,
        "blocks_written": len(assembled),
        "bytes_written": len(raw_bytes),
        "sources_merged": sources_used,
        "auto_wrapped_cues": auto_wrapped_count,
        "bumped_zero_duration": bumped_end_count,
        "comfort_extended_cues": comfort_extended_count,
        "deoverlapped_cues": deoverlapped_count,
        "dual_layer_overlaps": dual_layer_overlaps,
        "remaining_overlaps": remaining_overlaps,
    }
    (workpack_dir / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build 1-to-1 Persian Subtitle from Workpack (SubForge FA)")
    parser.add_argument("--workpack", required=True, type=Path, help="Workpack directory")
    parser.add_argument("--out", type=Path, help="Optional explicit output path (defaults to <Original_EN>.fa.<fmt>)")
    parser.add_argument("--format", choices=("srt", "vtt", "ass"), default="srt", help="Output subtitle format (default: srt)")
    parser.add_argument("--no-wrap", action="store_true", help="Disable automatic Persian line balancing")
    parser.add_argument("--max-line-len", type=int, default=42, help="Target max chars per line before wrapping (default: 42)")
    parser.add_argument("--comfort-timing", action="store_true", help="Gently extend short high-CPS cue end times into trailing silence")
    args = parser.parse_args(argv)

    try:
        build_srt(
            workpack_dir=args.workpack,
            out_path=args.out,
            wrap_lines=not args.no_wrap,
            max_line_len=args.max_line_len,
            comfort_timing=args.comfort_timing,
            fmt=args.format,
        )
        return 0
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
