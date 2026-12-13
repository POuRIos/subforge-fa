#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SubForge FA (Classic Edition) — Pure-Stdlib 1-to-1 Persian SRT Builder.
Zero external dependencies. Enforces completeness lock, clean UTF-8 without BOM,
Persian ی/ک normalization, and player-safe BiDi RTL formatting.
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


def _clean_persian(text: str) -> str:
    text = text.replace("\ufeff", "").replace("\x00", "")
    text = re.sub(r"[\u202A-\u202E\u200E\u200F]", "", text)
    return text.replace("\u064A", "\u06CC").replace("\u0649", "\u06CC").replace("\u0643", "\u06A9")


def _format_line(line: str, pos_tag: str = "", italic: bool = False) -> str:
    ln = _clean_persian(line).strip()
    m_pos = re.match(r"^(\{\\[^}]+\})(.*)$", ln)
    eff_pos = pos_tag
    if m_pos:
        eff_pos = m_pos.group(1)
        ln = m_pos.group(2).strip()

    eff_it = italic
    if re.match(r"^<i>.*</i>$", ln, re.I | re.S) and ln.lower().count("<i>") == 1:
        eff_it = True
        ln = ln[3:-4].strip()

    wrapped = f"\u202B{ln}\u202C"
    if eff_it:
        wrapped = f"<i>{wrapped}</i>"
    if eff_pos:
        wrapped = f"{eff_pos}{wrapped}"
    return wrapped


def build_classic(work_dir: Path, out_path: Path | None = None) -> dict[str, Any]:
    master = json.loads((work_dir / "master.json").read_text(encoding="utf-8"))
    if out_path is None:
        en_p = Path(master["master_en_path"])
        out_path = en_p.parent / master["recommended_output_name"]

    trans: dict[int, str] = {}
    dups: list[int] = []
    for tf in sorted((work_dir / "translations").glob("chunk_*.json")):
        raw = json.loads(tf.read_text(encoding="utf-8"))
        for k, v in raw.items():
            cid = int(k)
            if cid in trans:
                dups.append(cid)
            trans[cid] = "" if v is None else str(v)

    if dups:
        raise ValueError(f"[FATAL] Duplicate cue IDs: {dups[:20]}")

    cues = master["cues"]
    expected = {int(c["id"]) for c in cues if not c.get("sdh_only")}
    missing = sorted(cid for cid in expected if cid not in trans or not trans[cid].strip())
    if missing:
        raise ValueError(f"[FATAL] Missing translations for {len(missing)} cues: {missing[:20]}")

    blocks: list[str] = []
    seq = 1
    for c in cues:
        if c.get("sdh_only"):
            continue
        cid = int(c["id"])
        lines = [ln.strip() for ln in trans[cid].replace("\r\n", "\n").splitlines() if ln.strip()]
        if not lines:
            raise ValueError(f"[FATAL] Cue #{cid} is empty.")
        fmt_lines = [_format_line(ln, pos_tag=(c.get("pos_tag", "") if idx == 0 else ""), italic=bool(c.get("italic"))) for idx, ln in enumerate(lines)]
        blocks.append(f"{seq}\n{c['time_str']}\n" + "\n".join(fmt_lines))
        seq += 1

    raw_bytes = ("\n\n".join(blocks) + "\n").encode("utf-8")
    assert not raw_bytes.startswith(b"\xef\xbb\xbf")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw_bytes)
    rep = {"output_path": str(out_path.resolve()), "blocks_written": len(blocks), "bytes": len(raw_bytes)}
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return rep


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA Classic — Zero-Dependency 1-to-1 SRT Builder")
    parser.add_argument("--work", required=True, type=Path, help="Work directory from classic_align.py")
    parser.add_argument("--out", type=Path, help="Optional explicit output .fa.srt path")
    args = parser.parse_args(argv)
    try:
        build_classic(args.work, out_path=args.out)
        return 0
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
