#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Real-Time Per-Chunk Validator & Workpack Resume Dashboard (<50ms) for SubForge FA.
Validates a single translated micro-chunk immediately after translation against
its source chunk JSON and bible.json to catch hallucinations, glossary drift,
dropped entities, speaker prefixes, or bracket notes BEFORE moving to the next chunk.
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

if __package__:
    from .srt_utils import _HA_ZWNJ_RE, _MI_ATTACHED_RE, _MI_SPACE_RE, strip_subtitle_tags
    from .verify_subtitles import (
        detect_latin_leaks,
        fa_has_number,
        is_speaker_prefix,
        strip_diacritics,
    )
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from srt_utils import _HA_ZWNJ_RE, _MI_ATTACHED_RE, _MI_SPACE_RE, strip_subtitle_tags
    from verify_subtitles import (
        detect_latin_leaks,
        fa_has_number,
        is_speaker_prefix,
        strip_diacritics,
    )


def _resolve_chunk_name(chunk_ref: str) -> str:
    p = Path(chunk_ref)
    if p.name.startswith("chunk_") and p.name.endswith(".json"):
        return p.name
    if chunk_ref.isdigit():
        return f"chunk_{int(chunk_ref):02d}.json"
    return chunk_ref if chunk_ref.endswith(".json") else f"{chunk_ref}.json"


def validate_chunk(
    workpack_dir: Path,
    chunk_ref: str,
    bible_path: Path | None = None,
) -> dict[str, Any]:
    cname = _resolve_chunk_name(chunk_ref)
    src_path = workpack_dir / "chunks" / cname
    tr_path = workpack_dir / "translations" / cname
    if not src_path.exists():
        raise FileNotFoundError(f"Source chunk not found: {src_path}")
    if not tr_path.exists():
        raise FileNotFoundError(f"Translation chunk not found: {tr_path}")

    src_doc = json.loads(src_path.read_text(encoding="utf-8"))
    tr_raw = json.loads(tr_path.read_text(encoding="utf-8"))
    if isinstance(tr_raw, dict) and "cues" in tr_raw and isinstance(tr_raw["cues"], list):
        tr_map = {int(c["id"]): str(c.get("fa") or "") for c in tr_raw["cues"]}
    else:
        tr_map = {int(k): str(v or "") for k, v in tr_raw.items()}

    b_path = bible_path or (workpack_dir / "bible.json")
    bible = json.loads(b_path.read_text(encoding="utf-8")) if b_path.exists() else {}
    glossary = bible.get("glossary", {})

    char_names: set[str] = set()
    allowed_latin: set[str] = set()
    for ch in bible.get("characters", []):
        if ch.get("name_fa"):
            char_names.add(ch["name_fa"].strip())
    for term_en, entry in glossary.items():
        for w in re.findall(r"[A-Za-z]{3,}", term_en):
            allowed_latin.add(w)
        if isinstance(entry, dict) and entry.get("fa"):
            char_names.add(entry["fa"].strip())
            for al in entry.get("aliases", []):
                char_names.add(al.strip())

    src_cues = src_doc.get("cues", [])
    expected_ids = {int(c["id"]) for c in src_cues}
    missing_ids = sorted(cid for cid in expected_ids if cid not in tr_map or not tr_map[cid].strip())
    extra_ids = sorted(set(tr_map.keys()) - expected_ids)

    hard_errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if missing_ids:
        hard_errors.append({"gate": "MISSING_CUES", "ids": missing_ids})
    if extra_ids:
        hard_errors.append({"gate": "EXTRA_CUES", "ids": extra_ids})

    arabic_re = re.compile(r"[\u064A\u0643\u0649]")
    drift_flagged_ids: list[int] = []

    for c in src_cues:
        cid = int(c["id"])
        fa_raw = tr_map.get(cid, "").strip()
        if not fa_raw:
            continue

        fa_plain = strip_subtitle_tags(fa_raw).strip()
        en_plain = strip_subtitle_tags(c["en"]).strip()
        lines = [ln.strip() for ln in fa_plain.splitlines() if ln.strip()]

        if len(lines) > 2:
            hard_errors.append({"gate": "OVER_2_LINES", "cue": cid, "lines": len(lines)})

        for ln in lines:
            is_spk, spk = is_speaker_prefix(ln, character_names=char_names)
            if is_spk:
                hard_errors.append({"gate": "SPEAKER_PREFIX", "cue": cid, "prefix": spk, "line": ln})
            if arabic_re.search(ln):
                hard_errors.append({"gate": "ARABIC_CHAR", "cue": cid, "line": ln})
            if re.match(r"^-\s+.+\s+-\s+.+$", ln):
                hard_errors.append({"gate": "MERGED_TWO_SPEAKERS", "cue": cid, "line": ln})
            if len(ln) > 45:
                warnings.append({"gate": "LONG_LINE", "cue": cid, "len": len(ln), "line": ln})
            for m_br in re.finditer(r"(\[[^\]]+\]|\([^)]+\))", ln):
                if re.search(r"[\u0600-\u06FF]", m_br.group(1)):
                    hard_errors.append({"gate": "TRANSLATOR_NOTE", "cue": cid, "note": m_br.group(1)})
            if _MI_SPACE_RE.search(ln) or _MI_ATTACHED_RE.search(ln) or _HA_ZWNJ_RE.search(ln):
                warnings.append({"gate": "ORTHO_ZWNJ", "cue": cid, "line": ln})

        lat = detect_latin_leaks(fa_plain.replace("\n", " "), extra_allowed=allowed_latin)
        if lat:
            warnings.append({"gate": "LATIN_LEAK", "cue": cid, "tokens": lat})

        dur_s = max(0.1, float(c.get("duration_s", 2.0)))
        cps = len(fa_plain.replace("\n", " ")) / dur_s
        if cps > 24.0 and len(fa_plain) >= 15:
            warnings.append({"gate": "HIGH_CPS", "cue": cid, "cps": round(cps, 1), "budget": c.get("char_budget")})

        # Glossary forbidden + entity retention
        fa_flat = fa_plain.replace("\n", " ")
        fa_nodiac = strip_diacritics(fa_flat)
        cue_drift = False
        for term_en, entry in glossary.items():
            if not isinstance(entry, dict):
                continue
            for bad_var in entry.get("forbidden", []):
                if bad_var and re.search(rf"(?<![\w\u0600-\u06FF\u200c]){re.escape(bad_var)}(?:[\u0650\u064E\u064F]|(?=\s|$|[،.؟!؛:»]))", fa_flat):
                    hard_errors.append({"gate": "GLOSSARY_FORBIDDEN", "cue": cid, "found": bad_var, "expected": entry.get("fa", "")})
            if entry.get("fa") and not en_plain.startswith("[FOREIGN") and re.search(rf"\b{re.escape(term_en)}\b", en_plain):
                allowed = [entry["fa"]] + list(entry.get("aliases", []))
                if not any(strip_diacritics(cand) in fa_nodiac for cand in allowed if cand):
                    warnings.append({"gate": "ENTITY_DROP", "cue": cid, "term_en": term_en, "expected": entry["fa"]})
                    cue_drift = True

        if not en_plain.startswith("[FOREIGN"):
            en_dashes = sum(1 for l in en_plain.splitlines() if l.strip().startswith("-"))
            fa_dashes = sum(1 for l in lines if l.startswith("-"))
            if (en_dashes >= 2 and fa_dashes < 2) or (en_dashes == 0 and fa_dashes >= 2):
                warnings.append({"gate": "DASH_MISMATCH", "cue": cid, "en": en_plain, "fa": fa_plain})
                cue_drift = True
            if len(en_plain) > 12 and (("?" in en_plain) != ("؟" in fa_plain or "?" in fa_plain)):
                cue_drift = True
            for num_tok in re.findall(r"\b(\d{2,})\b", en_plain):
                if int(num_tok) >= 11 and not fa_has_number(fa_plain, num_tok):
                    cue_drift = True
                    break
        if cue_drift:
            drift_flagged_ids.append(cid)

    # Mini sliding-window drift detector inside the chunk (6 cues with >=3 flags)
    flagged_set = set(drift_flagged_ids)
    all_cids = [int(c["id"]) for c in src_cues]
    for i in range(max(0, len(all_cids) - 5)):
        win = all_cids[i : i + 6]
        hits = [x for x in win if x in flagged_set]
        if len(hits) >= 3:
            hard_errors.append({"gate": "MINI_DRIFT_CLUSTER", "cues": hits})
            break

    return {
        "chunk": cname,
        "cues_expected": len(expected_ids),
        "cues_translated": len(expected_ids) - len(missing_ids),
        "passed": len(hard_errors) == 0,
        "hard_error_count": len(hard_errors),
        "warning_count": len(warnings),
        "hard_errors": hard_errors,
        "warnings": warnings,
    }


def workpack_status(workpack_dir: Path) -> dict[str, Any]:
    chunks_dir = workpack_dir / "chunks"
    trans_dir = workpack_dir / "translations"
    master_path = workpack_dir / "master_timeline.json"
    bible_path = workpack_dir / "bible.json"

    chunk_files = sorted(chunks_dir.glob("chunk_*.json")) if chunks_dir.exists() else []
    completed: list[str] = []
    pending: list[str] = []
    total_cues = 0
    translated_cues = 0

    for cf in chunk_files:
        cdoc = json.loads(cf.read_text(encoding="utf-8"))
        cues = cdoc.get("cues", [])
        total_cues += len(cues)
        tf = trans_dir / cf.name
        if tf.exists():
            tr_map = json.loads(tf.read_text(encoding="utf-8"))
            done_in_chunk = sum(1 for c in cues if str(c["id"]) in tr_map and str(tr_map[str(c["id"])]).strip())
            translated_cues += done_in_chunk
            if done_in_chunk == len(cues):
                completed.append(cf.name)
            else:
                pending.append(cf.name)
        else:
            pending.append(cf.name)

    bible_locked = False
    empty_glossary_terms = 0
    if bible_path.exists():
        bdoc = json.loads(bible_path.read_text(encoding="utf-8"))
        glossary = bdoc.get("glossary", {})
        empty_glossary_terms = sum(1 for v in glossary.values() if isinstance(v, dict) and not v.get("fa"))
        bible_locked = empty_glossary_terms == 0

    master_meta = {}
    if master_path.exists():
        mdoc = json.loads(master_path.read_text(encoding="utf-8"))
        master_meta = {
            "recommended_output_name": mdoc.get("recommended_output_name"),
            "stats": mdoc.get("stats"),
        }

    return {
        "workpack_dir": str(workpack_dir.resolve()),
        **master_meta,
        "bible_present": bible_path.exists(),
        "bible_locked": bible_locked,
        "empty_glossary_terms": empty_glossary_terms,
        "total_chunks": len(chunk_files),
        "completed_chunks": len(completed),
        "pending_chunks": pending,
        "next_chunk": pending[0] if pending else None,
        "total_cues": total_cues,
        "translated_cues": translated_cues,
        "progress_pct": round((translated_cues / max(1, total_cues)) * 100.0, 1),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA Real-Time Chunk Validator & Status Dashboard")
    parser.add_argument("--workpack", required=True, type=Path, help="Workpack directory")
    parser.add_argument("--chunk", help="Chunk ID or filename to validate (e.g. 1 or chunk_01.json)")
    parser.add_argument("--bible", type=Path, help="Optional explicit bible.json path")
    parser.add_argument("--status", action="store_true", help="Show workpack translation progress & resume point")
    args = parser.parse_args(argv)

    if args.status or not args.chunk:
        st = workpack_status(args.workpack)
        print(json.dumps(st, ensure_ascii=False, indent=2))
        return 0

    res = validate_chunk(args.workpack, args.chunk, bible_path=args.bible)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
