#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Studio QA Gate v3.5 (14-Gate Verification + Composite 0-100 Studio Score) for SubForge FA.
Separates HARD ERRORS (blocking delivery) from WARNINGS (Pass 2 polish queue):
  1.  UTF-8 without BOM & zero mid-file control garbage
  2.  SRT structural integrity, monotonic timestamps, dual-layer-aware overlap check, balanced <i>
  3.  100% BiDi RTL embedding (\u202B...\u202C)
  4.  Smart speaker-name prefix ban (zero false positives on Persian discourse colons)
  5.  Pure Persian alphabet (zero Arabic ي / ك / ى)
  6.  1-to-1 completeness & millisecond start-time parity (filters spam/SDH in standalone EN)
  7.  Anti-hallucination sliding-window drift detector (DRIFT_CLUSTER, ENTITY_DROP, DASH, Q, NUM, LEN)
  8.  Glossary & affix-aware forbidden-variant lock (with bible.json)
  9.  Readability & cinematographic layout (<=2 lines, <=45 chars/line, <=24 CPS, no merged 2-speaker)
 10.  Translator note ban ([...] / (...) glosses)
 11.  Italics (<i>) & Song (♪) preservation
 12.  Persian Virastar orthography, ZWNJ & dynamic accidental duplicate-word linter
 13.  Register & Latin-leak consistency audit
 14.  Timing comfort (flash cues <450ms, stuck cues >10s, long unsubbed scene gaps)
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
    from .prepare_workpack import classify_and_clean_en_cue
    from .srt_utils import (
        _HA_ZWNJ_RE,
        _MI_ATTACHED_RE,
        _MI_SPACE_RE,
        is_uploader_spam,
        parse_subtitle_detailed,
        srt_to_ms,
        strip_subtitle_tags,
    )
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from prepare_workpack import classify_and_clean_en_cue
    from srt_utils import (
        _HA_ZWNJ_RE,
        _MI_ATTACHED_RE,
        _MI_SPACE_RE,
        is_uploader_spam,
        parse_subtitle_detailed,
        srt_to_ms,
        strip_subtitle_tags,
    )


# ---------------------------------------------------------------------------
# Gate 4 helper: Smart Speaker Prefix Detector
# ---------------------------------------------------------------------------

_ROLE_PREFIXES = (
    r"مرد|زن|پسر|دختر|پلیس|افسر|سرباز|دکتر|پزشک|گارسون|کلانتر|قاضی|"
    r"راننده|مجری|گوینده|راوی|نگهبان|کارآگاه|رئیس|مادر|پدر|مادربزرگ|پدربزرگ|"
    r"همه|جمعیت|ناشناس|مجهول|صدا|گوینده‌ی رادیو|خبرنگار|منشی|مهمان|میهمان"
)
_ROLE_PREFIX_RE = re.compile(rf"^(?:{_ROLE_PREFIXES})(?:\s+[\d۰-۹]+|\s+اول|\s+دوم|\s+جوان|\s+پیر)?$")
_ALLCAPS_LATIN_RE = re.compile(r"^[A-Z][A-Z0-9\s\.\-']{1,18}$")

_DISCOURSE_COLON_WHITELIST_RE = re.compile(
    r"^(?:"
    r"قضیه\s+اینه|داستان\s+اینه|مشکل\s+اینه|نکته\s+اینه|جواب\s+اینه|حرف\s+من\s+اینه|"
    r"حقیقت\s+اینه|واقعیت\s+اینه|موضوع(?:\s+امروز)?|اولاً|دوماً|سوماً|مثلاً|یعنی|"
    r"خلاصه|نتیجه|تذکر|توجه|هشدار|قانون|شماره|ساعت|فصل|بخش|مرحله|"
    r".*\b(?:گفتم|گفت|گفتی|می‌گم|می‌گه|می‌گن|نوشته|پرسید|اینه|اینجوریه|ببین|نگاه\s+کن|نگا\s+کن|گوش\s+کن|تنم|تنمه|یادم|یادمه|شنیدم|خوندم|داره|می‌شد|شد|می‌خوند)"
    r")$"
)


def is_speaker_prefix(
    clean_line: str,
    character_names: set[str] | None = None,
) -> tuple[bool, str]:
    ln = clean_line.strip()
    if ln.startswith("-"):
        ln = ln[1:].strip()
    m = re.match(r"^([^:\n]{1,26}):\s+\S+", ln)
    if not m:
        return False, ""

    prefix = m.group(1).strip()
    if re.match(r"^\d{1,2}$", prefix) or prefix.lower() in ("http", "https", "ftp"):
        return False, ""

    if character_names and prefix in character_names:
        return True, prefix
    if _ROLE_PREFIX_RE.match(prefix):
        return True, prefix
    if _ALLCAPS_LATIN_RE.match(prefix):
        return True, prefix

    if _DISCOURSE_COLON_WHITELIST_RE.match(prefix):
        return False, ""

    words = prefix.split()
    if 1 <= len(words) <= 2 and len(prefix) <= 20 and re.match(r"^[\w\u0600-\u06FF\u200c\s]+$", prefix):
        return True, prefix
    return False, ""


# ---------------------------------------------------------------------------
# Numeric, Diacritic, Register & Latin Helpers
# ---------------------------------------------------------------------------

_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
_SPELLED_NUMS = {
    "20": ["بیست"],
    "30": ["سی"],
    "40": ["چهل"],
    "50": ["پنجاه"],
    "100": ["صد", "یکصد"],
    "200": ["دویست"],
    "300": ["سیصد"],
    "500": ["پونصد", "پانصد"],
    "1000": ["هزار"],
    "911": ["اورژانس", "۹۱۱", "911"],
}


def strip_diacritics(s: str) -> str:
    return re.sub(r"[\u064B-\u065F\u0670]", "", s)


def fa_has_number(fa_plain: str, num_str: str) -> bool:
    norm = fa_plain.translate(_FA_DIGITS)
    if re.search(rf"(?<!\d){re.escape(num_str)}(?!\d)", norm):
        return True
    for word in _SPELLED_NUMS.get(num_str, []):
        if word in fa_plain:
            return True
    return False


VALID_REPEATS_BASE = {
    "نه", "آره", "بیا", "بدو", "صبر", "باشه", "خیلی", "هی", "وای", "ها", "آخ", "اوه",
    "خب", "چرا", "چی", "تک", "کم", "برید", "بکش", "بزن", "تند", "زود", "یه", "بله",
    "تو", "به", "هم", "رو", "با", "از", "من", "ما", "دیگه", "حالا", "زیر", "مرسی",
    "سلام", "جان", "آروم", "تورو", "راست", "خوب", "ببین", "صدا", "آفرین", "هیس",
    "چپ", "دونه", "تیکه", "گمشو", "ساکت", "بگو",
}

FORMAL_LEAK_RE = re.compile(
    r"\b(?:می‌باشد|می‌باشند|می‌توانید|نمی‌توانم|می‌خواهم|می‌دانم|بگویید|بروید|بیایید|هستید|دارید)\b"
)

LATIN_ALLOWLIST = {
    "CIA", "FBI", "NSA", "DEA", "ATF", "SWAT", "SOS", "VIP", "GPS", "DNA", "ATM", "USB",
    "TV", "DVD", "HD", "BMW", "OK", "DJ", "USA", "NYC", "LA", "UK", "UN", "EU", "ID",
    "COVID", "SMS", "PDF", "MP3", "MP4", "HTTP", "HTTPS", "WWW",
}


def detect_latin_leaks(plain_text: str, extra_allowed: set[str] | None = None) -> list[str]:
    allowed = LATIN_ALLOWLIST | (extra_allowed or set())
    leaks = []
    for tok in re.findall(r"\b[A-Za-z]{3,}\b", plain_text):
        if tok.upper() not in allowed and tok not in allowed:
            leaks.append(tok)
    return leaks


# ---------------------------------------------------------------------------
# Core 14-Gate Auditor + Composite Studio Score
# ---------------------------------------------------------------------------

def audit_subtitle(
    fa_path: Path,
    en_path: Path | None = None,
    workpack_dir: Path | None = None,
    bible_path: Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    fa_path = Path(fa_path)

    if workpack_dir and not bible_path:
        cand_bible = workpack_dir / "bible.json"
        if cand_bible.exists():
            bible_path = cand_bible
    if not en_path and not workpack_dir and fa_path.name.lower().endswith(".fa.srt"):
        sibling = fa_path.with_name(fa_path.name[:-7] + ".srt")
        if sibling.exists():
            en_path = sibling

    bible: dict[str, Any] = {}
    if bible_path and Path(bible_path).exists():
        bible = json.loads(Path(bible_path).read_text(encoding="utf-8"))

    char_names: set[str] = set()
    allowed_latin_terms: set[str] = set()
    for ch in bible.get("characters", []):
        if ch.get("name_fa"):
            char_names.add(ch["name_fa"].strip())
    for term_en, entry in bible.get("glossary", {}).items():
        for w in re.findall(r"[A-Za-z]{3,}", term_en):
            allowed_latin_terms.add(w)
        if isinstance(entry, dict) and entry.get("fa"):
            char_names.add(entry["fa"].strip())
            for al in entry.get("aliases", []):
                char_names.add(al.strip())

    valid_repeats = VALID_REPEATS_BASE | {strip_diacritics(x) for x in char_names} | char_names
    is_colloquial = bible.get("register_profile", "colloquial_natural") == "colloquial_natural"

    raw_bytes = fa_path.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    text = raw_bytes.decode("utf-8-sig" if has_bom else "utf-8", errors="replace")
    has_mid_bom = "\ufeff" in text or "\x00" in text

    norm_text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    raw_blocks = re.split(r"\n[ \t]*\n+", norm_text) if norm_text else []

    seq_errors: list[dict[str, Any]] = []
    ts_format_errors: list[dict[str, Any]] = []
    duration_errors: list[dict[str, Any]] = []
    monotonic_errors: list[dict[str, Any]] = []
    overlap_errors: list[dict[str, Any]] = []
    unbalanced_italic_errors: list[int] = []
    empty_block_errors: list[int] = []
    missing_bidi_lines: list[dict[str, Any]] = []
    speaker_prefix_hits: list[dict[str, Any]] = []
    arabic_char_hits: list[dict[str, Any]] = []

    multiline_over_2: list[int] = []
    merged_two_speakers: list[int] = []
    long_lines: list[dict[str, Any]] = []
    high_cps: list[dict[str, Any]] = []
    bracket_notes: list[dict[str, Any]] = []
    ortho_warnings: list[dict[str, Any]] = []
    glossary_forbidden_hits: list[dict[str, Any]] = []
    register_leaks: list[dict[str, Any]] = []
    latin_leaks: list[dict[str, Any]] = []
    flash_cues: list[dict[str, Any]] = []
    stuck_cues: list[dict[str, Any]] = []

    parsed_cues: list[dict[str, Any]] = []
    ts_re = re.compile(r"^(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})$")
    arabic_re = re.compile(r"[\u064A\u0643\u0649]")
    tag_front_re = re.compile(r"^(?:\{\\[^}]+\})*")

    prev_start = -1
    prev_end = -1
    prev_has_top_pos = False

    for i, blk in enumerate(raw_blocks, 1):
        lines = blk.split("\n")
        if not lines or not lines[0].strip():
            empty_block_errors.append(i)
            continue

        idx_line = lines[0].strip()
        if idx_line != str(i):
            seq_errors.append({"expected": i, "found": idx_line})

        if len(lines) < 3:
            if len(lines) < 2 or not ts_re.match(lines[1].strip()):
                ts_format_errors.append({"cue": i, "raw": lines[1] if len(lines) > 1 else "MISSING"})
            else:
                empty_block_errors.append(i)
            continue

        m_ts = ts_re.match(lines[1].strip())
        if not m_ts:
            ts_format_errors.append({"cue": i, "raw": lines[1].strip()})
            continue

        s_ms = srt_to_ms(m_ts.group(1))
        e_ms = srt_to_ms(m_ts.group(2))
        if s_ms is None or e_ms is None:
            ts_format_errors.append({"cue": i, "raw": lines[1].strip()})
            continue

        dlg_lines = [ln for ln in lines[2:]]
        has_top_pos = bool(dlg_lines and "{\\an8}" in dlg_lines[0])

        if s_ms >= e_ms:
            duration_errors.append({"cue": i, "ts": lines[1].strip()})
        if prev_start > s_ms:
            monotonic_errors.append({"cue": i, "prev_start": prev_start, "start": s_ms})
        if prev_end > s_ms and (prev_has_top_pos == has_top_pos):
            overlap_errors.append({"cue": i - 1, "next_cue": i, "overlap_ms": prev_end - s_ms})
        prev_start = s_ms
        prev_end = e_ms
        prev_has_top_pos = has_top_pos

        if any(not ln.strip() for ln in dlg_lines):
            empty_block_errors.append(i)
            dlg_lines = [ln for ln in dlg_lines if ln.strip()]

        if len(dlg_lines) > 2:
            multiline_over_2.append(i)

        dur_ms = max(1, e_ms - s_ms)
        dur_s = dur_ms / 1000.0
        plain_joined_parts: list[str] = []

        for ln in dlg_lines:
            if len(re.findall(r"<i>", ln, flags=re.I)) != len(re.findall(r"</i>", ln, flags=re.I)):
                unbalanced_italic_errors.append(i)

            test_ln = tag_front_re.sub("", ln.strip())
            m_it = re.match(r"^<i>(.*)</i>$", test_ln, flags=re.I | re.DOTALL)
            if m_it and m_it.group(1).count("<i>") == 0:
                test_ln = m_it.group(1)
            if not (test_ln.startswith("\u202B") and test_ln.endswith("\u202C")) or test_ln.count("\u202B") != test_ln.count("\u202C"):
                missing_bidi_lines.append({"cue": i, "line": ln})

            clean_ln = strip_subtitle_tags(ln).strip()
            plain_joined_parts.append(clean_ln)

            is_spk, spk_lbl = is_speaker_prefix(clean_ln, character_names=char_names)
            if is_spk:
                speaker_prefix_hits.append({"cue": i, "prefix": spk_lbl, "line": clean_ln})

            if arabic_re.search(clean_ln):
                arabic_char_hits.append({"cue": i, "line": clean_ln})

            if re.match(r"^-\s+.+\s+-\s+.+$", clean_ln):
                merged_two_speakers.append(i)
            if len(clean_ln) > 45:
                long_lines.append({"cue": i, "len": len(clean_ln), "line": clean_ln})

            for m_br in re.finditer(r"(\[[^\]]+\]|\([^)]+\))", clean_ln):
                tok = m_br.group(1)
                if re.search(r"[\u0600-\u06FF]", tok):
                    bracket_notes.append({"cue": i, "note": tok, "line": clean_ln})

            if _MI_SPACE_RE.search(clean_ln):
                ortho_warnings.append({"cue": i, "type": "space_after_mi", "line": clean_ln})
            if _MI_ATTACHED_RE.search(clean_ln):
                ortho_warnings.append({"cue": i, "type": "attached_mi", "line": clean_ln})
            if _HA_ZWNJ_RE.search(clean_ln):
                ortho_warnings.append({"cue": i, "type": "missing_ha_zwnj", "line": clean_ln})
            if re.search(r"[\u0627-\u06CC]ه[\u200c ]گی\b", clean_ln):
                ortho_warnings.append({"cue": i, "type": "he_zwnj_gi", "line": clean_ln})
            if re.search(r"\b(?:ابلفضل|تروخدا|هیچکس|اینطوری|اونطوری)\b", clean_ln):
                ortho_warnings.append({"cue": i, "type": "colloquial_typo", "line": clean_ln})
            m_dup = re.search(r"\b([\u0600-\u06FF\u200c]{2,})\s+\1\b", clean_ln)
            if m_dup and m_dup.group(1) not in valid_repeats:
                ortho_warnings.append({"cue": i, "type": f"dup_word({m_dup.group(1)})", "line": clean_ln})

        plain_full = "\n".join(plain_joined_parts)
        plain_flat = plain_full.replace("\n", " ")
        char_cnt = len(plain_flat)
        cps = char_cnt / dur_s
        if cps > 24.0 and char_cnt >= 15:
            high_cps.append({"cue": i, "cps": round(cps, 1), "dur_s": round(dur_s, 2), "text": plain_full})

        # Gate 14: Flash & stuck cues
        if dur_ms < 450 and char_cnt >= 12:
            flash_cues.append({"cue": i, "dur_ms": dur_ms, "chars": char_cnt, "text": plain_flat})
        if dur_ms > 10_000:
            stuck_cues.append({"cue": i, "dur_s": round(dur_s, 2), "text": plain_flat})

        # Gate 13: Register & Latin leaks
        if is_colloquial and "«" not in plain_flat and FORMAL_LEAK_RE.search(plain_flat):
            register_leaks.append({"cue": i, "line": plain_flat})
        lat = detect_latin_leaks(plain_flat, extra_allowed=allowed_latin_terms)
        if lat:
            latin_leaks.append({"cue": i, "tokens": lat, "line": plain_flat})

        # Gate 8: Affix-aware forbidden variants
        if bible.get("glossary"):
            for term_en, entry in bible["glossary"].items():
                if not isinstance(entry, dict):
                    continue
                for bad_var in entry.get("forbidden", []):
                    if not bad_var:
                        continue
                    pat = rf"(?<![\w\u0600-\u06FF\u200c]){re.escape(bad_var)}(?:[\u0650\u064E\u064F]|(?=\s|$|[،.؟!؛:»]))"
                    if re.search(pat, plain_flat):
                        glossary_forbidden_hits.append({
                            "cue": i,
                            "term_en": term_en,
                            "expected": entry.get("fa", ""),
                            "found_forbidden": bad_var,
                            "line": plain_flat,
                        })

        parsed_cues.append({
            "idx": i,
            "start_ms": s_ms,
            "end_ms": e_ms,
            "ts": lines[1].strip(),
            "raw_body": "\n".join(dlg_lines),
            "plain": plain_full,
        })

    # -----------------------------------------------------------------------
    # Gates 6, 7, 11: Reference EN / Workpack Cross-Audit
    # -----------------------------------------------------------------------
    ref_cues: list[dict[str, Any]] = []
    if workpack_dir and (workpack_dir / "master_timeline.json").exists():
        master = json.loads((workpack_dir / "master_timeline.json").read_text(encoding="utf-8"))
        for r in master["cues"]:
            if not r.get("sdh_only"):
                ref_cues.append({
                    "id": r["id"],
                    "start_ms": r["start_ms"],
                    "end_ms": r["end_ms"],
                    "en": r["en"],
                    "ar": r.get("ar", ""),
                    "italic": bool(r.get("italic")),
                    "song": bool(r.get("song")),
                })
    elif en_path and Path(en_path).exists():
        en_parsed = parse_subtitle_detailed(en_path, source="en")
        raw_en = en_parsed["cues"]
        for idx_e, c in enumerate(raw_en):
            if is_uploader_spam(c, len(raw_en), idx_e):
                continue
            cls = classify_and_clean_en_cue(c)
            if cls["sdh_only"]:
                continue
            ref_cues.append({
                "id": c.id,
                "start_ms": c.start_ms,
                "end_ms": c.end_ms,
                "en": cls["cleaned_text"],
                "ar": "",
                "italic": c.italic,
                "song": cls["song"],
            })

    parity_count_mismatch: dict[str, int] | None = None
    timestamp_drift_hits: list[dict[str, Any]] = []
    per_cue_drift_flags: list[dict[str, Any]] = []
    drift_clusters: list[dict[str, Any]] = []
    dash_mismatch_hits: list[dict[str, Any]] = []
    entity_drop_hits: list[dict[str, Any]] = []
    lost_italics_or_songs: list[dict[str, Any]] = []

    if ref_cues:
        if len(parsed_cues) != len(ref_cues):
            parity_count_mismatch = {"fa_count": len(parsed_cues), "ref_count": len(ref_cues)}

        n_pair = min(len(parsed_cues), len(ref_cues))
        glossary = bible.get("glossary", {})

        for k in range(n_pair):
            fc = parsed_cues[k]
            rc = ref_cues[k]
            if abs(fc["start_ms"] - rc["start_ms"]) > 50:
                timestamp_drift_hits.append({
                    "cue": fc["idx"],
                    "fa_start_ms": fc["start_ms"],
                    "ref_start_ms": rc["start_ms"],
                    "diff_ms": fc["start_ms"] - rc["start_ms"],
                })

            en_raw = rc["en"]
            en_plain = strip_subtitle_tags(en_raw).strip()
            fa_plain = fc["plain"]
            flags: list[str] = []
            is_placeholder = en_plain.startswith("[FOREIGN DIALOGUE")

            if not is_placeholder:
                en_dashes = sum(1 for l in en_plain.splitlines() if l.strip().startswith("-"))
                fa_dashes = sum(1 for l in fa_plain.splitlines() if l.strip().startswith("-"))
                if (en_dashes >= 2 and fa_dashes < 2) or (en_dashes == 0 and fa_dashes >= 2):
                    flags.append(f"DASH({en_dashes}!={fa_dashes})")
                    dash_mismatch_hits.append({"cue": fc["idx"], "en": en_plain, "fa": fa_plain})

                if len(en_plain) > 12:
                    en_q = "?" in en_plain
                    fa_q = ("؟" in fa_plain) or ("?" in fa_plain)
                    if en_q != fa_q:
                        flags.append("Q_MISMATCH")

                for num_tok in re.findall(r"\b(\d{2,})\b", en_plain):
                    if int(num_tok) >= 11 and not fa_has_number(fa_plain, num_tok):
                        flags.append(f"NUM({num_tok})")
                        break

                if len(en_plain) >= 15:
                    ratio = len(fa_plain) / max(1, len(en_plain))
                    if ratio < 0.30 or ratio > 2.80:
                        flags.append(f"LEN({ratio:.2f})")

                fa_nodiac = strip_diacritics(fa_plain)
                for term_en, entry in glossary.items():
                    if not isinstance(entry, dict) or not entry.get("fa"):
                        continue
                    if re.search(rf"\b{re.escape(term_en)}\b", en_plain):
                        allowed = [entry["fa"]] + list(entry.get("aliases", []))
                        if not any(strip_diacritics(cand) in fa_nodiac for cand in allowed if cand):
                            flags.append(f"ENTITY_DROP({term_en})")
                            entity_drop_hits.append({
                                "cue": fc["idx"],
                                "term_en": term_en,
                                "expected": entry["fa"],
                                "en": en_plain,
                                "fa": fa_plain,
                            })

            if flags:
                per_cue_drift_flags.append({
                    "cue": fc["idx"],
                    "flags": flags,
                    "en": en_plain,
                    "ar": rc.get("ar", ""),
                    "fa": fa_plain,
                })

            if rc["italic"] and "<i>" not in fc["raw_body"].lower():
                lost_italics_or_songs.append({"cue": fc["idx"], "missing": "<i>", "en": en_plain, "fa": fa_plain})
            if rc["song"] and ("♪" not in fc["raw_body"] and "♫" not in fc["raw_body"]):
                lost_italics_or_songs.append({"cue": fc["idx"], "missing": "♪", "en": en_plain, "fa": fa_plain})

        flagged_indices = {d["cue"] for d in per_cue_drift_flags}
        raw_windows: list[tuple[int, int]] = []
        for start_c in range(1, max(1, n_pair - 4)):
            hits_in_win = [c for c in range(start_c, min(n_pair + 1, start_c + 6)) if c in flagged_indices]
            if len(hits_in_win) >= 3:
                raw_windows.append((hits_in_win[0], hits_in_win[-1]))

        for ws, we in raw_windows:
            if drift_clusters and ws <= drift_clusters[-1]["end_cue"] + 2:
                drift_clusters[-1]["end_cue"] = max(drift_clusters[-1]["end_cue"], we)
                drift_clusters[-1]["flagged_cues"] = sorted(
                    c for c in flagged_indices if drift_clusters[-1]["start_cue"] <= c <= drift_clusters[-1]["end_cue"]
                )
            else:
                drift_clusters.append({
                    "start_cue": ws,
                    "end_cue": we,
                    "flagged_cues": sorted(c for c in flagged_indices if ws <= c <= we),
                })

    # Unconfigured diacritic inconsistency check across file
    diac_pairs: list[dict[str, Any]] = []
    word_forms: Counter[str] = Counter()
    for fc in parsed_cues:
        for w in re.findall(r"[\u0600-\u06FF\u200c]{2,}", fc["plain"]):
            word_forms[w] += 1
    by_bare: dict[str, dict[str, int]] = {}
    for form, cnt in word_forms.items():
        by_bare.setdefault(strip_diacritics(form), {})[form] = cnt
    for bare, forms_map in by_bare.items():
        if len(forms_map) >= 2 and len([f for f, c in forms_map.items() if c >= 3]) >= 2:
            diac_pairs.append({"base": bare, "variants": forms_map})

    # Large silent gaps (> 180s)
    large_gaps: list[dict[str, Any]] = []
    for i in range(len(parsed_cues) - 1):
        gap_ms = parsed_cues[i + 1]["start_ms"] - parsed_cues[i]["end_ms"]
        if gap_ms > 180_000:
            large_gaps.append({"after_cue": parsed_cues[i]["idx"], "gap_s": round(gap_ms / 1000.0, 1)})

    # -----------------------------------------------------------------------
    # Assemble Hard Errors vs Warnings + Compute Studio Score (0-100)
    # -----------------------------------------------------------------------
    hard_errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if has_bom or has_mid_bom:
        hard_errors.append({"gate": "G1_ENCODING", "detail": f"BOM/control byte detected (start_bom={has_bom}, mid={has_mid_bom})"})
    if seq_errors or ts_format_errors or duration_errors or monotonic_errors or overlap_errors or empty_block_errors or unbalanced_italic_errors:
        hard_errors.append({
            "gate": "G2_SRT_STRUCTURE",
            "detail": {
                "seq_errors": seq_errors[:5],
                "ts_format_errors": ts_format_errors[:5],
                "duration_errors": duration_errors[:5],
                "monotonic_errors": monotonic_errors[:5],
                "overlap_errors": overlap_errors[:5],
                "empty_blocks": empty_block_errors[:5],
                "unbalanced_italics": unbalanced_italic_errors[:5],
            },
        })
    if missing_bidi_lines:
        hard_errors.append({"gate": "G3_BIDI_RTL", "count": len(missing_bidi_lines), "samples": missing_bidi_lines[:5]})
    if speaker_prefix_hits:
        hard_errors.append({"gate": "G4_SPEAKER_PREFIX", "count": len(speaker_prefix_hits), "samples": speaker_prefix_hits[:8]})
    if arabic_char_hits:
        hard_errors.append({"gate": "G5_ARABIC_CHARS", "count": len(arabic_char_hits), "samples": arabic_char_hits[:5]})
    if parity_count_mismatch or timestamp_drift_hits:
        hard_errors.append({
            "gate": "G6_PARITY",
            "count_mismatch": parity_count_mismatch,
            "timestamp_drift_count": len(timestamp_drift_hits),
            "timestamp_drift_samples": timestamp_drift_hits[:5],
        })

    n_total = max(1, len(parsed_cues))
    dash_limit = max(3, int(0.01 * n_total))
    entity_limit = max(5, int(0.02 * n_total))
    if drift_clusters or len(dash_mismatch_hits) > dash_limit or len(entity_drop_hits) > entity_limit:
        hard_errors.append({
            "gate": "G7_ANTI_HALLUCINATION",
            "drift_clusters": drift_clusters,
            "dash_mismatch_count": len(dash_mismatch_hits),
            "entity_drop_count": len(entity_drop_hits),
        })
    elif dash_mismatch_hits or entity_drop_hits:
        warnings.append({
            "gate": "G7_DRIFT_WARNINGS",
            "dash_mismatch_count": len(dash_mismatch_hits),
            "entity_drop_count": len(entity_drop_hits),
        })

    if glossary_forbidden_hits:
        hard_errors.append({"gate": "G8_GLOSSARY_FORBIDDEN", "count": len(glossary_forbidden_hits), "samples": glossary_forbidden_hits[:10]})
    if diac_pairs:
        warnings.append({"gate": "G8_DIACRITIC_INCONSISTENCY", "pairs": diac_pairs})

    if multiline_over_2 or merged_two_speakers:
        hard_errors.append({
            "gate": "G9_LAYOUT_VIOLATION",
            "over_2_lines": multiline_over_2[:10],
            "merged_two_speakers": merged_two_speakers[:10],
        })
    if long_lines or high_cps:
        warnings.append({
            "gate": "G9_READABILITY",
            "lines_over_45_count": len(long_lines),
            "high_cps_over_24_count": len(high_cps),
            "worst_long_lines": sorted(long_lines, key=lambda x: -x["len"])[:10],
            "worst_high_cps": sorted(high_cps, key=lambda x: -x["cps"])[:10],
        })

    if len(bracket_notes) >= 3:
        hard_errors.append({"gate": "G10_TRANSLATOR_NOTES", "count": len(bracket_notes), "samples": bracket_notes[:10]})
    elif bracket_notes:
        warnings.append({"gate": "G10_TRANSLATOR_NOTES", "count": len(bracket_notes), "samples": bracket_notes})

    if lost_italics_or_songs:
        warnings.append({"gate": "G11_ITALICS_SONGS_LOST", "count": len(lost_italics_or_songs), "samples": lost_italics_or_songs[:10]})

    if ortho_warnings:
        warnings.append({"gate": "G12_ORTHOGRAPHY", "count": len(ortho_warnings), "samples": ortho_warnings[:15]})

    if register_leaks or latin_leaks:
        warnings.append({
            "gate": "G13_REGISTER_LATIN",
            "register_leaks_count": len(register_leaks),
            "latin_leaks_count": len(latin_leaks),
            "samples": (register_leaks[:5] + latin_leaks[:5]),
        })

    if flash_cues or stuck_cues or large_gaps:
        warnings.append({
            "gate": "G14_TIMING_COMFORT",
            "flash_cues_count": len(flash_cues),
            "stuck_cues_count": len(stuck_cues),
            "large_gaps": large_gaps[:5],
        })

    if strict and warnings:
        for w in warnings:
            hard_errors.append({"gate": w["gate"] + "_STRICT", **{k: v for k, v in w.items() if k != "gate"}})

    # Composite Studio Score (0-100)
    score = 100.0
    if has_bom or has_mid_bom:
        score -= 15.0
    if seq_errors or ts_format_errors or parity_count_mismatch or timestamp_drift_hits:
        score -= 25.0
    if overlap_errors or duration_errors or monotonic_errors:
        score -= min(15.0, (len(overlap_errors) + len(duration_errors) + len(monotonic_errors)) * 2.0)
    score -= min(15.0, len(missing_bidi_lines) * 1.5)
    score -= min(15.0, len(speaker_prefix_hits) * 3.0)
    score -= min(10.0, len(arabic_char_hits) * 2.0)
    score -= min(30.0, len(drift_clusters) * 15.0)
    score -= min(15.0, len(glossary_forbidden_hits) * 2.0)
    score -= min(10.0, len(bracket_notes) * 1.5)
    score -= min(10.0, (len(long_lines) / n_total) * 40.0)
    score -= min(10.0, (len(high_cps) / n_total) * 60.0)
    score -= min(8.0, len(ortho_warnings) * 0.5)
    score -= min(6.0, (len(register_leaks) + len(latin_leaks)) * 0.8)
    score -= min(6.0, (len(flash_cues) + len(stuck_cues)) * 0.8)
    score = max(0.0, round(score, 1))
    if hard_errors:
        score = min(score, 69.0)

    passed = len(hard_errors) == 0

    return {
        "file": str(fa_path),
        "total_cues": len(parsed_cues),
        "ref_cues": len(ref_cues),
        "passed": passed,
        "studio_score_100": score,
        "studio_score_10": round(score / 10.0, 2),
        "hard_error_count": len(hard_errors),
        "warning_count": len(warnings),
        "hard_errors": hard_errors,
        "warnings": warnings,
        "details": {
            "drift_clusters": drift_clusters,
            "per_cue_drift_flags": per_cue_drift_flags,
            "dash_mismatches": dash_mismatch_hits,
            "entity_drops": entity_drop_hits,
            "glossary_forbidden": glossary_forbidden_hits,
            "bracket_notes": bracket_notes,
            "long_lines": sorted(long_lines, key=lambda x: -x["len"]),
            "high_cps": sorted(high_cps, key=lambda x: -x["cps"]),
            "ortho_warnings": ortho_warnings,
            "lost_italics_or_songs": lost_italics_or_songs,
            "speaker_prefixes": speaker_prefix_hits,
            "diacritic_pairs": diac_pairs,
            "register_leaks": register_leaks,
            "latin_leaks": latin_leaks,
            "flash_cues": flash_cues,
            "stuck_cues": stuck_cues,
            "large_gaps": large_gaps,
        },
        "spot_samples": [
            {
                "cue": parsed_cues[pos]["idx"],
                "ts": parsed_cues[pos]["ts"],
                "en": ref_cues[pos]["en"].replace("\n", " / ") if pos < len(ref_cues) else "",
                "fa": parsed_cues[pos]["plain"].replace("\n", " / "),
            }
            for pos in sorted({min(len(parsed_cues) - 1, int(len(parsed_cues) * frac)) for frac in [0.05, 0.15, 0.25, 0.35, 0.50, 0.65, 0.75, 0.85, 0.95]})
            if parsed_cues
        ],
    }


def write_qa_report(result: dict[str, Any], report_path: Path) -> None:
    lines: list[str] = [
        f"# SubForge FA — 14-Gate Studio QA Review (`{Path(result['file']).name}`)",
        "",
        f"- **Verdict:** {'PASS' if result['passed'] else 'FAIL'}",
        f"- **Studio Quality Score:** **{result['studio_score_10']} / 10** ({result['studio_score_100']} / 100)",
        f"- **Total FA Cues:** {result['total_cues']} (Ref Cues: {result['ref_cues']})",
        f"- **Hard Errors:** {result['hard_error_count']} | **Warnings:** {result['warning_count']}",
        "",
    ]

    if result["hard_errors"]:
        lines.append("## Hard Errors (Blocking Delivery)")
        for err in result["hard_errors"]:
            lines.append(f"- **{err['gate']}**: `{json.dumps(err, ensure_ascii=False)[:600]}`")
        lines.append("")

    if result["warnings"]:
        lines.append("## Warnings (Pass 2 Sub-Editor Polish Queue)")
        for w in result["warnings"]:
            lines.append(f"- **{w['gate']}**: `{json.dumps(w, ensure_ascii=False)[:600]}`")
        lines.append("")

    det = result["details"]
    if det["drift_clusters"]:
        lines.append("## Drift Clusters (Possible Scene Desync / Hallucination)")
        for dc in det["drift_clusters"]:
            lines.append(f"- Cues **#{dc['start_cue']}..#{dc['end_cue']}** (flagged: {dc['flagged_cues']})")
        lines.append("")

    if det["long_lines"]:
        lines.append("## Top Long Lines (>45 chars)")
        for ll in det["long_lines"][:15]:
            lines.append(f"- **#{ll['cue']}** ({ll['len']}ch): {ll['line']}")
        lines.append("")

    if det["high_cps"]:
        lines.append("## Top High-CPS Cues (>24 ch/s)")
        for hc in det["high_cps"][:15]:
            lines.append(f"- **#{hc['cue']}** ({hc['cps']} ch/s, {hc['dur_s']}s): {hc['text'].replace(chr(10), ' / ')}")
        lines.append("")

    if result["spot_samples"]:
        lines.append("## Spot-Check Samples Across Film")
        lines.append("| Cue | Timestamp | EN | FA |")
        lines.append("| :---: | :---: | :--- | :--- |")
        for sp in result["spot_samples"]:
            lines.append(f"| #{sp['cue']} | `{sp['ts']}` | {sp['en']} | {sp['fa']} |")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _print_console_summary(res: dict[str, Any]) -> None:
    print("\n==========================================")
    print(f"SubForge FA 14-Gate QA: {Path(res['file']).name}")
    print("==========================================")
    print(f"Cues: {res['total_cues']} (Ref: {res['ref_cues']}) | Studio Score: {res['studio_score_10']}/10 ({res['studio_score_100']}/100)")
    if res["hard_errors"]:
        for e in res["hard_errors"]:
            print(f"[FAIL] {e['gate']}: {json.dumps(e, ensure_ascii=False)[:240]}")
    else:
        print("[PASS] All blocking Hard Gates passed.")
    if res["warnings"]:
        for w in res["warnings"]:
            print(f"[WARN] {w['gate']}: {json.dumps(w, ensure_ascii=False)[:220]}")
    else:
        print("[PASS] Zero Polish Warnings.")
    verdict = "SUCCESS" if res["passed"] else "FAILED"
    print(f"[{verdict}] hard_errors={res['hard_error_count']}, warnings={res['warning_count']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA 14-Gate Studio QA Verifier")
    parser.add_argument("target", type=Path, help="Path to .fa.srt file or directory containing *.fa.srt")
    parser.add_argument("--workpack", type=Path, help="Workpack directory (loads master_timeline.json & bible.json)")
    parser.add_argument("--en", type=Path, help="Optional Master English SRT for parity & drift audit")
    parser.add_argument("--bible", type=Path, help="Optional bible.json for glossary & entity audit")
    parser.add_argument("--report", type=Path, help="Optional Markdown QA report output path")
    parser.add_argument("--json", dest="json_out", type=Path, help="Optional machine-readable JSON QA output path")
    parser.add_argument("--strict", action="store_true", help="Treat readability/orthography/register warnings as hard errors")
    args = parser.parse_args(argv)

    target: Path = args.target
    if not target.exists():
        print(f"[FATAL] Target not found: {target}", file=sys.stderr)
        return 1

    files = sorted(target.glob("*.fa.srt")) if target.is_dir() else [target]
    if not files:
        print(f"[FATAL] No .fa.srt files found in {target}", file=sys.stderr)
        return 1

    all_passed = True
    all_results: list[dict[str, Any]] = []
    for f in files:
        res = audit_subtitle(
            fa_path=f,
            en_path=args.en,
            workpack_dir=args.workpack,
            bible_path=args.bible,
            strict=args.strict,
        )
        all_results.append(res)
        _print_console_summary(res)
        rep_path = args.report or (args.workpack / "qa_review.md" if args.workpack else None)
        if rep_path:
            write_qa_report(res, rep_path)
            print(f"QA Report written: {rep_path}")
        if not res["passed"]:
            all_passed = False

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = all_results[0] if len(all_results) == 1 else all_results
        args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
