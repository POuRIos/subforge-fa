#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-Drop Workpack Builder for SubForge FA.
Ingests Master EN (.srt/.vtt/.ass) + optional EN-SDH, AR, FR reference tracks,
performs spam/SDH surgical classification (including multiline acoustic brackets) with
audit logging, cleans EN OCR glitches, runs FFT speech-activity calibration on AR/FR
tracks with a Trust Gate & 4-quarter cut detector, recovers foreign/hardsub dialogues,
seeds bible_seed.json, and emits <=60-cue micro-chunks with 5-cue context windows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from .srt_utils import (
        Cue,
        apply_transform,
        calibrate_timeline,
        clean_english_ocr,
        is_uploader_spam,
        ms_to_srt,
        parse_subtitle_detailed,
        strip_subtitle_tags,
    )
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from srt_utils import (
        Cue,
        apply_transform,
        calibrate_timeline,
        clean_english_ocr,
        is_uploader_spam,
        ms_to_srt,
        parse_subtitle_detailed,
        strip_subtitle_tags,
    )


# ---------------------------------------------------------------------------
# Surgical SDH, Song & Foreign Placeholder Classifier
# ---------------------------------------------------------------------------

_FOREIGN_TAG_RE = re.compile(
    r"[\(\[]\s*(?:SPEAKING|IN|TALKING IN|SHOUTING IN|WHISPERING IN|READING IN|CHANTING IN)\s+"
    r"(?:MANDARIN|CHINESE|CANTONESE|SIOUX|NATIVE|SPANISH|RUSSIAN|FRENCH|ARABIC|GERMAN|JAPANESE|"
    r"KOREAN|ITALIAN|YIDDISH|HEBREW|LATIN|FOREIGN(?:\s+LANGUAGE|\s+TONGUE)?)\b[^)\]]*[\)\]]|"
    r"[\(\[]\s*(?:MANDARIN|FOREIGN\s+LANGUAGE|NON-ENGLISH)\s*[\)\]]",
    re.IGNORECASE,
)

_SINGING_TAG_RE = re.compile(
    r"[\(\[]\s*(?:SINGING|SINGS|SONG|MUSIC|HUMMING|CROONING|RAPPING|VOCALIZING)[^)\]]*[\)\]]",
    re.IGNORECASE,
)

_ACOUSTIC_ONLY_RE = re.compile(r"^\s*(?:-\s*)?(?:[\(\[][^)\]]+[\)\]]\s*)+$", re.DOTALL)
_MULTILINE_SDH_BRACKET_RE = re.compile(r"\[[A-Za-z0-9\s,'\-./:;!?\n]+\]|\([A-Za-z0-9\s,'\-./:;!?\n]+\)", re.DOTALL)
_SDH_CAPS_SPEAKER_RE = re.compile(
    r"^((?:-\s*)?)(?:\[[A-Z][A-Z0-9\s\.\-']{1,24}\]|[A-Z][A-Z0-9\.\-']{1,18}(?:\s+[A-Z0-9\.\-']{1,12})?):\s+"
)


def classify_and_clean_en_cue(cue: Cue) -> dict[str, Any]:
    """
    Classify cue into dialogue / song / foreign_placeholder / pure_sdh_noise / mixed_sdh.
    Strips multiline acoustic brackets across the full cue before line-splitting.
    """
    raw = cue.text
    plain = strip_subtitle_tags(raw).strip()

    has_music_note = ("♪" in raw) or ("♫" in raw)
    has_foreign_tag = bool(_FOREIGN_TAG_RE.search(plain))
    has_singing_tag = bool(_SINGING_TAG_RE.search(plain))

    if has_foreign_tag and _ACOUSTIC_ONLY_RE.match(plain):
        return {
            "sdh_only": False,
            "song": False,
            "foreign_placeholder": True,
            "cleaned_text": raw,
            "stripped_sdh": [],
            "stripped_speaker": False,
        }

    if _ACOUSTIC_ONLY_RE.match(plain) and not has_music_note:
        return {
            "sdh_only": True,
            "song": False,
            "foreign_placeholder": False,
            "cleaned_text": "",
            "stripped_sdh": [plain.replace("\n", " ")],
            "stripped_speaker": False,
        }

    # Multiline acoustic bracket stripping BEFORE line splitting
    stripped_sdh: list[str] = []

    def _strip_br(m: re.Match[str]) -> str:
        tok = m.group(0)
        if _FOREIGN_TAG_RE.match(tok):
            return tok
        stripped_sdh.append(tok.replace("\n", " "))
        return ""

    work_full = _MULTILINE_SDH_BRACKET_RE.sub(_strip_br, raw)

    out_lines: list[str] = []
    stripped_speaker = False
    for ln in work_full.splitlines():
        work = re.sub(r"\s{2,}", " ", ln).strip()
        if work == "-":
            work = ""

        m_spk = _SDH_CAPS_SPEAKER_RE.match(work)
        if m_spk and not work.upper().startswith(("HTTP:", "HTTPS:", "NOTE:", "PS:", "P.S:")):
            work = m_spk.group(1) + work[m_spk.end() :]
            stripped_speaker = True

        work = work.strip()
        if work and work not in ("<i></i>", "<i> </i>"):
            out_lines.append(work)

    cleaned = "\n".join(out_lines).strip()
    is_song = has_music_note or (has_singing_tag and bool(cleaned))
    if not cleaned:
        return {
            "sdh_only": True,
            "song": False,
            "foreign_placeholder": False,
            "cleaned_text": "",
            "stripped_sdh": stripped_sdh or [plain.replace("\n", " ")],
            "stripped_speaker": stripped_speaker,
        }

    return {
        "sdh_only": False,
        "song": is_song,
        "foreign_placeholder": has_foreign_tag,
        "cleaned_text": cleaned,
        "stripped_sdh": stripped_sdh,
        "stripped_speaker": stripped_speaker,
    }


# ---------------------------------------------------------------------------
# Alignment helpers
# ---------------------------------------------------------------------------

def _overlap_ms(a_s: int, a_e: int, b_s: int, b_e: int) -> int:
    return max(0, min(a_e, b_e) - max(a_s, b_s))


def find_matching_cues(ref_cue: Cue, aux_cues: list[Cue], max_gap_ms: int = 1200) -> list[Cue]:
    matches: list[tuple[int, int, Cue]] = []
    for ac in aux_cues:
        ov = _overlap_ms(ref_cue.start_ms, ref_cue.end_ms, ac.start_ms, ac.end_ms)
        dist = 0 if ov > 0 else min(abs(ac.start_ms - ref_cue.end_ms), abs(ref_cue.start_ms - ac.end_ms))
        if ov > 0 or dist <= max_gap_ms:
            matches.append((ov, -dist, ac))
    if not matches:
        return []
    overlaps = [m[2] for m in matches if m[0] > 0]
    if overlaps:
        overlaps.sort(key=lambda c: c.start_ms)
        return overlaps
    matches.sort(key=lambda x: (-x[0], -x[1]))
    return [matches[0][2]]


def _has_nearby_cue(cue: Cue, timeline: list[Cue], window_ms: int = 1500) -> bool:
    for c in timeline:
        if _overlap_ms(cue.start_ms, cue.end_ms, c.start_ms, c.end_ms) > 0:
            return True
        if abs(c.mid_ms - cue.mid_ms) <= window_ms:
            return True
    return False


# ---------------------------------------------------------------------------
# Proper noun & glossary seed extraction
# ---------------------------------------------------------------------------

_STOP_CAPITALS = {
    "I", "I'm", "I've", "I'll", "I'd", "The", "A", "An", "And", "But", "Or", "So", "If", "In", "On",
    "At", "To", "Of", "For", "From", "By", "With", "As", "Is", "It", "It's", "He", "She", "We", "They",
    "You", "Your", "My", "His", "Her", "Our", "Their", "This", "That", "These", "Those", "What", "When",
    "Where", "Why", "Who", "How", "Yes", "No", "Yeah", "Nah", "Hey", "Hi", "Hello", "Okay", "Ok", "Well",
    "Oh", "Ah", "Wait", "Stop", "Look", "Listen", "Come", "Go", "Get", "Let", "Let's", "Don't", "Do",
    "Did", "Does", "Can", "Can't", "Could", "Would", "Should", "Will", "Won't", "Are", "Aren't", "Was",
    "Were", "Have", "Has", "Had", "Here", "There", "Now", "Then", "Just", "Like", "Right", "All", "One",
    "Two", "Three", "God", "Jesus", "Christ", "Man", "Sir", "Ma'am", "Mr", "Mrs", "Ms", "Dr",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December",
    "ITEM", "SPEAKING", "MANDARIN", "ENGLISH",
}


def extract_bible_seed(cues: list[dict[str, Any]], title_hint: str = "") -> dict[str, Any]:
    mid_cap_counts: Counter[str] = Counter()
    all_cap_counts: Counter[str] = Counter()

    for c in cues:
        if c.get("sdh_only"):
            continue
        plain = strip_subtitle_tags(c["en"])
        for sent in re.split(r"(?<=[.!?])\s+|\n+", plain):
            words = re.findall(r"[A-Za-z][A-Za-z'\-]+", sent)
            for idx_w, w in enumerate(words):
                bare = w.strip("'")
                if len(bare) < 2 or bare in _STOP_CAPITALS:
                    continue
                if re.match(r"^[A-Z][a-zA-Z'\-]+$", bare):
                    all_cap_counts[bare] += 1
                    if idx_w > 0:
                        mid_cap_counts[bare] += 1

    candidates = [
        (term, all_cap_counts[term])
        for term, m_cnt in mid_cap_counts.items()
        if m_cnt >= 1 and all_cap_counts[term] >= 2
    ]
    candidates.sort(key=lambda x: (-x[1], x[0]))

    glossary = {}
    for term, freq in candidates[:60]:
        glossary[term] = {
            "fa": "",
            "aliases": [],
            "forbidden": [],
            "frequency_en": freq,
            "notes": "FILL LOCKED PERSIAN SPELLING BEFORE CHUNK 1",
        }

    return {
        "title": title_hint,
        "year": "",
        "edition": "",
        "genre": "",
        "register_profile": "colloquial_natural",
        "profanity_level": "uncensored_authentic",
        "glossary": glossary,
        "characters": [],
        "pronoun_matrix": [],
        "rules_override": [],
    }


# ---------------------------------------------------------------------------
# Workpack builder
# ---------------------------------------------------------------------------

def build_workpack(
    en_path: Path,
    out_dir: Path,
    en_sdh_path: Path | None = None,
    ar_path: Path | None = None,
    fr_path: Path | None = None,
    bible_path: Path | None = None,
    chunk_size: int = 60,
    context_size: int = 5,
    force_gap_recovery: bool = False,
) -> dict[str, Any]:
    if chunk_size > 75:
        print(f"[WARN] chunk_size={chunk_size} exceeds recommended 60 (risk of attention drift).", file=sys.stderr)

    out_dir.mkdir(parents=True, exist_ok=True)
    chunks_dir = out_dir / "chunks"
    trans_dir = out_dir / "translations"
    chunks_dir.mkdir(exist_ok=True)
    trans_dir.mkdir(exist_ok=True)

    en_parsed = parse_subtitle_detailed(en_path, source="en")
    raw_en: list[Cue] = en_parsed["cues"]
    dropped_audit: dict[str, Any] = {
        "invalid_en_blocks": en_parsed["invalid_blocks"],
        "spam_cues": [],
        "pure_sdh_cues": [],
        "inline_sdh_stripped": [],
        "sdh_recovered_cues": [],
        "foreign_recovered_cues": [],
        "untrusted_aux_tracks": [],
    }

    # 1. Filter uploader spam
    clean_en_cues: list[Cue] = []
    for i, c in enumerate(raw_en):
        if is_uploader_spam(c, len(raw_en), i):
            dropped_audit["spam_cues"].append({"orig_id": c.id, "time_str": c.time_str, "text": c.text})
        else:
            clean_en_cues.append(c)

    # 2. Optional EN-SDH hybrid recovery
    if en_sdh_path and en_sdh_path.exists():
        sdh_parsed = parse_subtitle_detailed(en_sdh_path, source="en_sdh")
        sdh_cues = [c for i, c in enumerate(sdh_parsed["cues"]) if not is_uploader_spam(c, len(sdh_parsed["cues"]), i)]
        cal_sdh = calibrate_timeline(clean_en_cues, sdh_cues)
        sdh_aligned = apply_transform(sdh_cues, cal_sdh["scale"], cal_sdh["offset_ms"])
        for sc in sdh_aligned:
            info = classify_and_clean_en_cue(sc)
            if not info["sdh_only"] and not _has_nearby_cue(sc, clean_en_cues, window_ms=1000):
                sc.source = "en_sdh_recovered"
                clean_en_cues.append(sc)
                dropped_audit["sdh_recovered_cues"].append({"time_str": sc.time_str, "text": info["cleaned_text"]})
        clean_en_cues.sort(key=lambda c: c.start_ms)

    # 3. Calibrate AR and FR onto Master EN timeline + Trust Gate
    calibration: dict[str, Any] = {}
    ar_aligned: list[Cue] = []
    ar_trusted = False
    if ar_path and ar_path.exists():
        ar_parsed = parse_subtitle_detailed(ar_path, source="ar")
        ar_raw = [c for i, c in enumerate(ar_parsed["cues"]) if not is_uploader_spam(c, len(ar_parsed["cues"]), i)]
        cal_ar = calibrate_timeline(clean_en_cues, ar_raw)
        ar_trusted = force_gap_recovery or (cal_ar["matched_ratio"] >= 0.35 and cal_ar["confidence"] >= 0.15)
        ar_entry = {**cal_ar, "encoding": ar_parsed["encoding"], "cues": len(ar_raw), "trusted": ar_trusted}
        if not ar_trusted:
            ar_entry["trust_warning"] = "LOW_CONFIDENCE_MISMATCH — skipped auto foreign gap injection"
            dropped_audit["untrusted_aux_tracks"].append({"track": "ar", **ar_entry})
        if cal_ar.get("quarter_drift", {}).get("piecewise_cut_suspected"):
            ar_entry["cut_warning"] = "AR track shows >1.8s drift divergence across movie quarters (possible different cut)."
        calibration["ar"] = ar_entry
        ar_aligned = apply_transform(ar_raw, cal_ar["scale"], cal_ar["offset_ms"])

    fr_aligned: list[Cue] = []
    fr_trusted = False
    if fr_path and fr_path.exists():
        fr_parsed = parse_subtitle_detailed(fr_path, source="fr")
        fr_raw = [c for i, c in enumerate(fr_parsed["cues"]) if not is_uploader_spam(c, len(fr_parsed["cues"]), i)]
        cal_fr = calibrate_timeline(clean_en_cues, fr_raw)
        fr_trusted = force_gap_recovery or (cal_fr["matched_ratio"] >= 0.35 and cal_fr["confidence"] >= 0.15)
        fr_entry = {**cal_fr, "encoding": fr_parsed["encoding"], "cues": len(fr_raw), "trusted": fr_trusted}
        if not fr_trusted:
            fr_entry["trust_warning"] = "LOW_CONFIDENCE_MISMATCH — skipped auto foreign gap injection"
            dropped_audit["untrusted_aux_tracks"].append({"track": "fr", **fr_entry})
        if cal_fr.get("quarter_drift", {}).get("piecewise_cut_suspected"):
            fr_entry["cut_warning"] = "FR track shows >1.8s drift divergence across movie quarters (possible different cut)."
        calibration["fr"] = fr_entry
        fr_aligned = apply_transform(fr_raw, cal_fr["scale"], cal_fr["offset_ms"])

    # 4. Classify EN cues + clean OCR
    timeline_records: list[dict[str, Any]] = []
    for c in clean_en_cues:
        cls = classify_and_clean_en_cue(c)
        if cls["sdh_only"]:
            dropped_audit["pure_sdh_cues"].append({"orig_id": c.meta.get("orig_id", c.id), "time_str": c.time_str, "text": c.text})
            timeline_records.append({
                "orig_id": c.meta.get("orig_id", c.id),
                "start_ms": c.start_ms,
                "end_ms": c.end_ms,
                "time_str": c.time_str,
                "en": "",
                "en_raw": c.text,
                "pos_tag": c.pos_tag,
                "italic": c.italic,
                "sdh_only": True,
                "song": False,
                "foreign_placeholder": False,
                "origin": c.source,
                "ocr_fixes": [],
                "ocr_suspect": False,
            })
            continue

        if cls["stripped_sdh"]:
            dropped_audit["inline_sdh_stripped"].append({
                "orig_id": c.meta.get("orig_id", c.id),
                "stripped": cls["stripped_sdh"],
                "kept": cls["cleaned_text"],
            })

        en_clean, ocr_fixes, ocr_suspect = clean_english_ocr(cls["cleaned_text"])
        timeline_records.append({
            "orig_id": c.meta.get("orig_id", c.id),
            "start_ms": c.start_ms,
            "end_ms": c.end_ms,
            "time_str": c.time_str,
            "en": en_clean,
            "en_raw": c.text,
            "pos_tag": c.pos_tag,
            "italic": c.italic,
            "sdh_only": False,
            "song": cls["song"],
            "foreign_placeholder": cls["foreign_placeholder"],
            "origin": c.source,
            "ocr_fixes": ocr_fixes,
            "ocr_suspect": ocr_suspect,
        })

    # 5. Foreign / hardsub dialogue recovery ONLY from TRUSTED calibrated FR & AR
    non_sdh_en_cues = [
        Cue(id=i, start_ms=r["start_ms"], end_ms=r["end_ms"], text=r["en"])
        for i, r in enumerate(timeline_records)
        if not r["sdh_only"]
    ]
    gap_candidates: list[dict[str, Any]] = []
    if fr_trusted:
        for fc in fr_aligned:
            plain_f = strip_subtitle_tags(fc.text).strip()
            if len(plain_f) < 3 or _FOREIGN_TAG_RE.search(plain_f):
                continue
            if not _has_nearby_cue(fc, non_sdh_en_cues, window_ms=1500):
                gap_candidates.append({
                    "start_ms": fc.start_ms,
                    "end_ms": fc.end_ms,
                    "pos_tag": fc.pos_tag,
                    "italic": fc.italic,
                    "fr": fc.text,
                    "ar": "",
                })

    if ar_trusted:
        for ac in ar_aligned:
            plain_a = strip_subtitle_tags(ac.text).strip()
            if len(plain_a) < 3:
                continue
            if not _has_nearby_cue(ac, non_sdh_en_cues, window_ms=1500):
                merged = False
                for gc in gap_candidates:
                    if _overlap_ms(ac.start_ms, ac.end_ms, gc["start_ms"], gc["end_ms"]) > 0 or abs((ac.start_ms + ac.end_ms) / 2 - (gc["start_ms"] + gc["end_ms"]) / 2) <= 1200:
                        gc["ar"] = (gc["ar"] + " | " + ac.text).strip(" |")
                        merged = True
                        break
                if not merged:
                    gap_candidates.append({
                        "start_ms": ac.start_ms,
                        "end_ms": ac.end_ms,
                        "pos_tag": ac.pos_tag,
                        "italic": ac.italic,
                        "fr": "",
                        "ar": ac.text,
                    })

    for gc in gap_candidates:
        t_str = f"{ms_to_srt(gc['start_ms'])} --> {ms_to_srt(gc['end_ms'])}"
        rec = {
            "orig_id": None,
            "start_ms": gc["start_ms"],
            "end_ms": gc["end_ms"],
            "time_str": t_str,
            "en": "[FOREIGN DIALOGUE - TRANSLATE FROM AR/FR]",
            "en_raw": "",
            "pos_tag": gc["pos_tag"],
            "italic": gc["italic"],
            "sdh_only": False,
            "song": False,
            "foreign_placeholder": True,
            "origin": "foreign_recovered",
            "ocr_fixes": [],
            "ocr_suspect": False,
            "fr_prefill": gc["fr"],
            "ar_prefill": gc["ar"],
        }
        timeline_records.append(rec)
        dropped_audit["foreign_recovered_cues"].append({
            "time_str": t_str,
            "ar": gc["ar"],
            "fr": gc["fr"],
        })

    timeline_records.sort(key=lambda r: (r["start_ms"], r["orig_id"] or 0))
    for seq_id, rec in enumerate(timeline_records, 1):
        rec["id"] = seq_id
        if rec["sdh_only"]:
            rec["ar"] = ""
            rec["fr"] = ""
            continue
        probe_cue = Cue(id=seq_id, start_ms=rec["start_ms"], end_ms=rec["end_ms"], text=rec["en"])
        if rec["origin"] == "foreign_recovered":
            rec["ar"] = rec.pop("ar_prefill", "")
            rec["fr"] = rec.pop("fr_prefill", "")
        else:
            ar_m = find_matching_cues(probe_cue, ar_aligned) if (ar_aligned and ar_trusted) else []
            fr_m = find_matching_cues(probe_cue, fr_aligned) if (fr_aligned and fr_trusted) else []
            rec["ar"] = " | ".join(strip_subtitle_tags(x.text).replace("\n", " / ") for x in ar_m)
            rec["fr"] = " | ".join(strip_subtitle_tags(x.text).replace("\n", " / ") for x in fr_m)

    # 6. Build master_timeline.json
    master_doc = {
        "master_en_path": str(en_path.resolve()),
        "master_en_name": en_path.name,
        "recommended_output_name": f"{en_path.stem}.fa.srt",
        "en_encoding": en_parsed["encoding"],
        "en_format": en_parsed["format"],
        "calibration": calibration,
        "stats": {
            "total_master_records": len(timeline_records),
            "translatable_cues": sum(1 for r in timeline_records if not r["sdh_only"]),
            "pure_sdh_skipped": sum(1 for r in timeline_records if r["sdh_only"]),
            "spam_dropped": len(dropped_audit["spam_cues"]),
            "invalid_en_blocks": len(dropped_audit["invalid_en_blocks"]),
            "foreign_recovered": len(dropped_audit["foreign_recovered_cues"]),
            "sdh_en_recovered": len(dropped_audit["sdh_recovered_cues"]),
        },
        "cues": timeline_records,
    }
    (out_dir / "master_timeline.json").write_text(json.dumps(master_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "dropped_audit.json").write_text(json.dumps(dropped_audit, ensure_ascii=False, indent=2), encoding="utf-8")

    # 7. Seed bible_seed.json (and copy shared bible.json if provided)
    bible_seed = extract_bible_seed(timeline_records, title_hint=en_path.stem)
    (out_dir / "bible_seed.json").write_text(json.dumps(bible_seed, ensure_ascii=False, indent=2), encoding="utf-8")
    if bible_path and Path(bible_path).exists():
        shutil.copyfile(bible_path, out_dir / "bible.json")

    # 8. Partition translatable cues into <=60-cue micro-chunks
    translatable = [r for r in timeline_records if not r["sdh_only"]]
    for old_f in chunks_dir.glob("chunk_*.json"):
        old_f.unlink()

    chunk_files: list[str] = []
    for c_idx, start_pos in enumerate(range(0, len(translatable), chunk_size), 1):
        batch = translatable[start_pos : start_pos + chunk_size]
        ctx_before = [
            {"id": r["id"], "en": r["en"], "ar": r["ar"]}
            for r in translatable[max(0, start_pos - context_size) : start_pos]
        ]
        ctx_after = [
            {"id": r["id"], "en": r["en"], "ar": r["ar"]}
            for r in translatable[start_pos + len(batch) : start_pos + len(batch) + context_size]
        ]

        chunk_cues = []
        for r in batch:
            dur_s = max(0.1, (r["end_ms"] - r["start_ms"]) / 1000.0)
            char_budget = min(84, max(20, int(dur_s * 21)))
            flags: list[str] = []
            en_txt = r["en"]
            if sum(1 for l in en_txt.splitlines() if l.strip().startswith("-")) >= 2:
                flags.append("two_speakers")
            if r["italic"]:
                flags.append("italic")
            if r["pos_tag"]:
                flags.append("top_pos")
            if r["song"]:
                flags.append("song")
            if r["foreign_placeholder"] or r["origin"] == "foreign_recovered":
                flags.append("foreign_recovered")
            if r["ocr_suspect"]:
                flags.append("ocr_suspect")
            plain_en = strip_subtitle_tags(en_txt).strip()
            if plain_en.startswith("..."):
                flags.append("split_cont")
            if plain_en.endswith("..."):
                flags.append("split_start")

            chunk_cues.append({
                "id": r["id"],
                "time_str": r["time_str"],
                "duration_s": round(dur_s, 2),
                "char_budget": char_budget,
                "en": en_txt,
                "en_hash": hashlib.sha1(en_txt.encode("utf-8")).hexdigest()[:8],
                "ar": r["ar"],
                "fr": r["fr"],
                "flags": flags,
                "fa": "",
            })

        chunk_doc = {
            "chunk_id": c_idx,
            "cue_range": [batch[0]["id"], batch[-1]["id"]],
            "instructions": (
                "Translate EVERY cue ID 1-to-1 into natural colloquial Persian matching bible.json. "
                "Write output to workpack/translations/chunk_{:02d}.json as {{'id': 'fa_text'}}."
            ).format(c_idx),
            "context_before_readonly": ctx_before,
            "cues": chunk_cues,
            "context_after_readonly": ctx_after,
        }
        fname = f"chunk_{c_idx:02d}.json"
        (chunks_dir / fname).write_text(json.dumps(chunk_doc, ensure_ascii=False, indent=2), encoding="utf-8")
        chunk_files.append(fname)

    summary = {
        "workpack_dir": str(out_dir.resolve()),
        "recommended_output_path": str(en_path.parent / f"{en_path.stem}.fa.srt"),
        "stats": master_doc["stats"],
        "calibration": calibration,
        "chunks_created": len(chunk_files),
        "chunk_size": chunk_size,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare Zero-Drop Subtitle Workpack (SubForge FA)")
    parser.add_argument("--en", required=True, type=Path, help="Master English subtitle (.srt/.vtt/.ass)")
    parser.add_argument("--en-sdh", type=Path, help="Optional secondary English SDH subtitle for hybrid line recovery")
    parser.add_argument("--ar", type=Path, help="Optional Arabic reference subtitle")
    parser.add_argument("--fr", type=Path, help="Optional French reference subtitle")
    parser.add_argument("--bible", type=Path, help="Optional pre-locked bible.json (e.g., from TV series)")
    parser.add_argument("--out", required=True, type=Path, help="Output workpack directory")
    parser.add_argument("--chunk-size", type=int, default=60, help="Cues per micro-chunk (default: 60)")
    parser.add_argument("--context", type=int, default=5, help="Read-only overlap cues before/after (default: 5)")
    parser.add_argument("--force-gap-recovery", action="store_true", help="Allow foreign gap recovery even if aux match ratio < 0.35")
    args = parser.parse_args(argv)

    if not args.en.exists():
        print(f"[FATAL] Master English subtitle not found: {args.en}", file=sys.stderr)
        return 1

    build_workpack(
        en_path=args.en,
        out_dir=args.out,
        en_sdh_path=args.en_sdh,
        ar_path=args.ar,
        fr_path=args.fr,
        bible_path=args.bible,
        chunk_size=args.chunk_size,
        context_size=args.context,
        force_gap_recovery=args.force_gap_recovery,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
