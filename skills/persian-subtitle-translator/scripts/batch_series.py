#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TV Series Season Orchestrator (batch_series.py) for SubForge FA.
Auto-detects SxxExx episode pairs across a season directory, prepares per-episode
workpacks sharing a unified Series Bible, tracks season-wide translation progress,
and runs 14-Gate QA across every episode.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from .prepare_workpack import build_workpack
    from .validate_chunk import workpack_status
    from .verify_subtitles import audit_subtitle
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from prepare_workpack import build_workpack
    from validate_chunk import workpack_status
    from verify_subtitles import audit_subtitle


_EP_RE = re.compile(r"(S\d{1,2}E\d{1,2})", re.IGNORECASE)
_SUB_EXTS = {".srt", ".vtt", ".ass", ".ssa"}


def _classify_lang(path: Path) -> str:
    low = path.name.lower()
    if low.endswith(".fa.srt") or ".fa." in low or "persian" in low or "farsi" in low:
        return "fa"
    if re.search(r"(?:^|[._\-\s])(ar|ara|arabic)(?:[._\-\s]|$)", low):
        return "ar"
    if re.search(r"(?:^|[._\-\s])(fr|fre|fra|french)(?:[._\-\s]|$)", low):
        return "fr"
    if "sdh" in low:
        return "en_sdh"
    return "en"


def discover_episodes(season_dir: Path) -> dict[str, dict[str, Path]]:
    episodes: dict[str, dict[str, Path]] = {}
    for p in sorted(season_dir.iterdir()):
        if not p.is_file() or p.suffix.lower() not in _SUB_EXTS:
            continue
        m = _EP_RE.search(p.name)
        if not m:
            continue
        ep_code = m.group(1).upper()
        lang = _classify_lang(p)
        episodes.setdefault(ep_code, {})
        # Keep first match unless EN is currently missing
        if lang not in episodes[ep_code]:
            episodes[ep_code][lang] = p
    # If an episode only has en_sdh and no plain en, promote en_sdh -> en
    for ep, tracks in episodes.items():
        if "en" not in tracks and "en_sdh" in tracks:
            tracks["en"] = tracks.pop("en_sdh")
    return dict(sorted(episodes.items()))


def batch_prepare(
    season_dir: Path,
    workpack_root: Path,
    bible_path: Path | None = None,
    chunk_size: int = 60,
) -> dict[str, Any]:
    workpack_root.mkdir(parents=True, exist_ok=True)
    episodes = discover_episodes(season_dir)
    if not episodes:
        raise FileNotFoundError(f"No SxxExx subtitle files found in {season_dir}")

    merged_glossary: dict[str, dict[str, Any]] = {}
    ep_summaries: list[dict[str, Any]] = []

    for ep_code, tracks in episodes.items():
        if "en" not in tracks:
            continue
        ep_wp = workpack_root / ep_code
        summary = build_workpack(
            en_path=tracks["en"],
            out_dir=ep_wp,
            en_sdh_path=tracks.get("en_sdh"),
            ar_path=tracks.get("ar"),
            fr_path=tracks.get("fr"),
            bible_path=bible_path,
            chunk_size=chunk_size,
        )
        ep_summaries.append({"episode": ep_code, **summary})
        seed_p = ep_wp / "bible_seed.json"
        if seed_p.exists():
            seed = json.loads(seed_p.read_text(encoding="utf-8"))
            for term, entry in seed.get("glossary", {}).items():
                cur = merged_glossary.setdefault(term, {
                    "fa": "",
                    "aliases": [],
                    "forbidden": [],
                    "frequency_en": 0,
                    "notes": "SHARED SERIES GLOSSARY — LOCK BEFORE TRANSLATING",
                })
                cur["frequency_en"] += int(entry.get("frequency_en", 1))

    # Sort merged glossary by season-wide frequency
    sorted_glossary = dict(sorted(merged_glossary.items(), key=lambda kv: (-kv[1]["frequency_en"], kv[0])))
    series_seed = {
        "title": season_dir.name,
        "register_profile": "colloquial_natural",
        "profanity_level": "uncensored_authentic",
        "glossary": sorted_glossary,
        "characters": [],
        "pronoun_matrix": [],
        "rules_override": [],
    }
    seed_out = workpack_root / "series_bible_seed.json"
    seed_out.write_text(json.dumps(series_seed, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "season_dir": str(season_dir),
        "workpack_root": str(workpack_root),
        "episodes_prepared": len(ep_summaries),
        "series_bible_seed": str(seed_out),
        "episodes": [e["episode"] for e in ep_summaries],
    }


def batch_status(workpack_root: Path) -> dict[str, Any]:
    ep_dirs = sorted(p for p in workpack_root.iterdir() if p.is_dir() and _EP_RE.match(p.name))
    results = [ {"episode": d.name, **workpack_status(d)} for d in ep_dirs ]
    total_cues = sum(r["total_cues"] for r in results)
    done_cues = sum(r["translated_cues"] for r in results)
    return {
        "workpack_root": str(workpack_root),
        "episodes": len(results),
        "total_cues": total_cues,
        "translated_cues": done_cues,
        "season_progress_pct": round((done_cues / max(1, total_cues)) * 100.0, 1),
        "details": results,
    }


def batch_verify(season_dir: Path, workpack_root: Path, strict: bool = False) -> dict[str, Any]:
    episodes = discover_episodes(season_dir)
    scorecard: list[dict[str, Any]] = []
    for ep_code, tracks in episodes.items():
        fa_p = tracks.get("fa")
        if not fa_p or not fa_p.exists():
            scorecard.append({"episode": ep_code, "status": "MISSING_FA", "passed": False, "studio_score_100": 0.0})
            continue
        ep_wp = workpack_root / ep_code
        qa = audit_subtitle(
            fa_path=fa_p,
            en_path=tracks.get("en"),
            workpack_dir=ep_wp if ep_wp.exists() else None,
            strict=strict,
        )
        scorecard.append({
            "episode": ep_code,
            "file": fa_p.name,
            "passed": qa["passed"],
            "studio_score_100": qa["studio_score_100"],
            "hard_errors": qa["hard_error_count"],
            "warnings": qa["warning_count"],
        })

    avg_score = round(sum(s["studio_score_100"] for s in scorecard) / max(1, len(scorecard)), 1)
    all_passed = all(s["passed"] for s in scorecard)
    return {
        "season_dir": str(season_dir),
        "episodes_checked": len(scorecard),
        "all_passed": all_passed,
        "average_studio_score_100": avg_score,
        "scorecard": scorecard,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA TV Series Season Orchestrator")
    sub = parser.add_subparsers(dest="action", required=True)

    p_prep = sub.add_parser("prepare", help="Prepare per-episode workpacks & merged series_bible_seed.json")
    p_prep.add_argument("--dir", required=True, type=Path, help="Season directory containing SxxExx subtitle files")
    p_prep.add_argument("--out", required=True, type=Path, help="Output workpack root directory")
    p_prep.add_argument("--bible", type=Path, help="Optional locked series_bible.json to copy into all episodes")
    p_prep.add_argument("--chunk-size", type=int, default=60)

    p_stat = sub.add_parser("status", help="Show season-wide translation progress")
    p_stat.add_argument("--workpack-root", required=True, type=Path)

    p_ver = sub.add_parser("verify", help="Run 14-Gate QA across all episodes in a season")
    p_ver.add_argument("--dir", required=True, type=Path)
    p_ver.add_argument("--workpack-root", required=True, type=Path)
    p_ver.add_argument("--strict", action="store_true")

    args = parser.parse_args(argv)
    if args.action == "prepare":
        res = batch_prepare(args.dir, args.out, bible_path=args.bible, chunk_size=args.chunk_size)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.action == "status":
        res = batch_status(args.workpack_root)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.action == "verify":
        res = batch_verify(args.dir, args.workpack_root, strict=args.strict)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["all_passed"] else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
