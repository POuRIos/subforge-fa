#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared core library for SubForge FA (Persian Subtitle Localization & Sync Engine).
Handles encoding auto-detection, SRT/VTT/ASS parsing (including combined ASS
override tags), spam & OCR cleanup, FFT speech-activity timeline calibration with
4-quarter cut-drift detection, Virastar-grade Persian orthography normalization,
linguistic line balancing, player-safe BiDi/tag formatting, and SRT/VTT/ASS export.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    from charset_normalizer import from_bytes as cn_from_bytes
except Exception:
    cn_from_bytes = None

try:
    import chardet
except Exception:
    chardet = None


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Cue:
    id: int
    start_ms: int
    end_ms: int
    text: str
    pos_tag: str = ""
    italic: bool = False
    source: str = "en"
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> int:
        return max(0, self.end_ms - self.start_ms)

    @property
    def duration_s(self) -> float:
        return self.duration_ms / 1000.0

    @property
    def mid_ms(self) -> float:
        return (self.start_ms + self.end_ms) / 2.0

    @property
    def time_str(self) -> str:
        return f"{ms_to_srt(self.start_ms)} --> {ms_to_srt(self.end_ms)}"


# ---------------------------------------------------------------------------
# Timestamp & text helpers
# ---------------------------------------------------------------------------

def ms_to_srt(ms: int) -> str:
    ms = max(0, int(round(ms)))
    hours = ms // 3_600_000
    rem = ms % 3_600_000
    minutes = rem // 60_000
    rem %= 60_000
    seconds = rem // 1000
    millis = rem % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def ms_to_vtt(ms: int) -> str:
    return ms_to_srt(ms).replace(",", ".")


def ms_to_ass(ms: int) -> str:
    ms = max(0, int(round(ms)))
    hours = ms // 3_600_000
    rem = ms % 3_600_000
    minutes = rem // 60_000
    rem %= 60_000
    seconds = rem // 1000
    centis = (rem % 1000) // 10
    return f"{hours:d}:{minutes:02d}:{seconds:02d}.{centis:02d}"


_SRT_TS_RE = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})$")
_VTT_SHORT_TS_RE = re.compile(r"^(\d{2}):(\d{2})\.(\d{1,3})$")
_ASS_TS_RE = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2})\.(\d{1,2})$")


def srt_to_ms(ts: str) -> int | None:
    ts = ts.strip()
    m = _SRT_TS_RE.match(ts)
    if not m:
        return None
    hh, mm, ss, mmm_raw = m.groups()
    h, mi, s = int(hh), int(mm), int(ss)
    if mi >= 60 or s >= 60:
        return None
    ms = int(mmm_raw.ljust(3, "0")[:3])
    return ((h * 3600) + (mi * 60) + s) * 1000 + ms


def vtt_to_ms(ts: str) -> int | None:
    ts = ts.strip()
    m_full = _SRT_TS_RE.match(ts)
    if m_full:
        return srt_to_ms(ts)
    m_short = _VTT_SHORT_TS_RE.match(ts)
    if not m_short:
        return None
    mm, ss, mmm_raw = m_short.groups()
    mi, s = int(mm), int(ss)
    if mi >= 60 or s >= 60:
        return None
    ms = int(mmm_raw.ljust(3, "0")[:3])
    return (mi * 60 + s) * 1000 + ms


def ass_to_ms(ts: str) -> int | None:
    ts = ts.strip()
    m = _ASS_TS_RE.match(ts)
    if not m:
        return None
    hh, mm, ss, cc_raw = m.groups()
    h, mi, s = int(hh), int(mm), int(ss)
    if mi >= 60 or s >= 60:
        return None
    cc = int(cc_raw.ljust(2, "0")[:2])
    return ((h * 3600) + (mi * 60) + s) * 1000 + cc * 10


def strip_subtitle_tags(text: str) -> str:
    text = re.sub(r"\{\\[^}]+\}", "", text)
    text = re.sub(r"</?(?:i|b|u|font|c|v)[^>]*>", "", text, flags=re.IGNORECASE)
    text = text.replace("\u202B", "").replace("\u202C", "")
    text = text.replace("\u202A", "").replace("\u202D", "").replace("\u202E", "")
    text = text.replace("\u200E", "").replace("\u200F", "")
    return text


# ---------------------------------------------------------------------------
# Encoding auto-detection
# ---------------------------------------------------------------------------

def read_text_auto(path: Path) -> tuple[str, str]:
    """Decode subtitle bytes cleanly, handling UTF-8, UTF-16, cp1256 (Arabic), cp1252."""
    raw = Path(path).read_bytes()
    detected_enc = "utf-8"

    if raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig", errors="replace")
        detected_enc = "utf-8-sig"
    elif raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        text = raw.decode("utf-16", errors="replace")
        detected_enc = "utf-16"
    else:
        try:
            text = raw.decode("utf-8", errors="strict")
            detected_enc = "utf-8"
        except UnicodeDecodeError:
            text = None
            if cn_from_bytes is not None:
                best = cn_from_bytes(raw).best()
                if best is not None:
                    text = str(best)
                    detected_enc = best.encoding
            if text is None and chardet is not None:
                res = chardet.detect(raw)
                enc = res.get("encoding")
                if enc and (res.get("confidence") or 0) >= 0.65:
                    try:
                        text = raw.decode(enc)
                        detected_enc = enc
                    except Exception:
                        text = None
            if text is None:
                for cand in ("cp1256", "cp1252", "latin-1"):
                    try:
                        text = raw.decode(cand)
                        detected_enc = cand
                        break
                    except UnicodeDecodeError:
                        continue
            if text is None:
                text = raw.decode("utf-8", errors="replace")
                detected_enc = "utf-8-replace"

    text = text.replace("\ufeff", "").replace("\x00", "")
    return text, detected_enc


# ---------------------------------------------------------------------------
# Multi-format parser (SRT, VTT, ASS/SSA)
# ---------------------------------------------------------------------------

_POS_TOKEN_RE = re.compile(r"\\(an[1-9]|a[1-9]|pos\([^)]+\))", re.IGNORECASE)


def _convert_ass_override_block(m: re.Match[str], pos_collector: list[str]) -> str:
    """Inspect a {...} ASS override block, extracting position & italic transitions."""
    inner = m.group(1)
    m_pos = _POS_TOKEN_RE.search(inner)
    if m_pos and not pos_collector:
        tok = m_pos.group(1).lower()
        if tok in ("an7", "an8", "an9", "a6"):
            pos_collector.append("{\\an8}")
        else:
            pos_collector.append("{\\" + m_pos.group(1) + "}")

    out_tags = ""
    if re.search(r"\\i1\b", inner):
        out_tags += "<i>"
    if re.search(r"\\i0\b", inner):
        out_tags += "</i>"
    return out_tags


def _extract_tags(raw_text: str) -> tuple[str, str, bool]:
    """Extract top position tag & dominant italic flag while preserving balanced inline <i>."""
    pos_collector: list[str] = []
    processed = re.sub(r"\{(\\[^}]+)\}", lambda m: _convert_ass_override_block(m, pos_collector), raw_text)
    pos_tag = pos_collector[0] if pos_collector else ""

    # Close dangling <i> if opened without closing in ASS/SRT
    if len(re.findall(r"<i>", processed, re.I)) > len(re.findall(r"</i>", processed, re.I)):
        processed += "</i>"

    no_space = processed.strip()
    has_i_open = bool(re.search(r"<i>", processed, re.IGNORECASE))
    italic = False
    if has_i_open:
        stripped_non_i = re.sub(r"<i>.*?</i>", "", no_space, flags=re.IGNORECASE | re.DOTALL)
        stripped_non_i = re.sub(r"[\s\-♪♫.,!?؟]+", "", stripped_non_i)
        if not stripped_non_i:
            italic = True

    cleaned_lines = [ln.strip() for ln in processed.splitlines() if ln.strip()]
    return "\n".join(cleaned_lines), pos_tag, italic


def parse_subtitle_detailed(path: Path, source: str = "en") -> dict[str, Any]:
    path = Path(path)
    text, enc = read_text_auto(path)
    ext = path.suffix.lower()

    if ext == ".vtt":
        return _parse_vtt(text, enc, source)
    if ext in (".ass", ".ssa"):
        return _parse_ass(text, enc, source)
    return _parse_srt(text, enc, source)


def parse_subtitle_file(path: Path, source: str = "en") -> list[Cue]:
    return parse_subtitle_detailed(path, source=source)["cues"]


def _parse_srt(text: str, enc: str, source: str) -> dict[str, Any]:
    norm = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    raw_blocks = re.split(r"\n[ \t]*\n+", norm) if norm else []

    cues: list[Cue] = []
    invalid_blocks: list[dict[str, Any]] = []
    ts_line_re = re.compile(r"^([^\s]+)\s*-->\s*([^\s]+)(?:\s+.*)?$")

    for blk_no, block in enumerate(raw_blocks, 1):
        lines = [ln.rstrip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue

        idx_line_pos = 0
        raw_idx: int | None = None
        if re.match(r"^\d+$", lines[0].strip()):
            raw_idx = int(lines[0].strip())
            idx_line_pos = 1

        if idx_line_pos >= len(lines):
            invalid_blocks.append({"block_no": blk_no, "reason": "missing_timestamp", "raw": block})
            continue

        m_ts = ts_line_re.match(lines[idx_line_pos].strip())
        if not m_ts:
            invalid_blocks.append({"block_no": blk_no, "reason": "malformed_timestamp", "raw": block})
            continue

        s_ms = srt_to_ms(m_ts.group(1))
        e_ms = srt_to_ms(m_ts.group(2))
        if s_ms is None or e_ms is None:
            invalid_blocks.append({
                "block_no": blk_no,
                "orig_id": raw_idx,
                "reason": "invalid_timestamp_range",
                "raw": block,
            })
            continue

        body_lines = lines[idx_line_pos + 1 :]
        if not body_lines:
            invalid_blocks.append({
                "block_no": blk_no,
                "orig_id": raw_idx,
                "reason": "empty_text",
                "raw": block,
            })
            continue

        body_raw = "\n".join(body_lines)
        cleaned_body, pos_tag, italic = _extract_tags(body_raw)
        cue_id = raw_idx if raw_idx is not None else len(cues) + 1
        cues.append(
            Cue(
                id=cue_id,
                start_ms=s_ms,
                end_ms=e_ms,
                text=cleaned_body,
                pos_tag=pos_tag,
                italic=italic,
                source=source,
                meta={"orig_id": raw_idx, "raw_ts": lines[idx_line_pos].strip()},
            )
        )

    return {"cues": cues, "invalid_blocks": invalid_blocks, "encoding": enc, "format": "srt"}


def _parse_vtt(text: str, enc: str, source: str) -> dict[str, Any]:
    norm = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    raw_blocks = re.split(r"\n[ \t]*\n+", norm) if norm else []
    cues: list[Cue] = []
    invalid_blocks: list[dict[str, Any]] = []
    ts_line_re = re.compile(r"^([^\s]+)\s*-->\s*([^\s]+)(?:\s+(.*))?$")

    for blk_no, block in enumerate(raw_blocks, 1):
        lines = [ln.rstrip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        head = lines[0].strip()
        if head.startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue

        ts_idx = 0
        if "-->" not in lines[0] and len(lines) > 1 and "-->" in lines[1]:
            ts_idx = 1

        m_ts = ts_line_re.match(lines[ts_idx].strip())
        if not m_ts:
            invalid_blocks.append({"block_no": blk_no, "reason": "malformed_vtt_ts", "raw": block})
            continue

        s_ms = vtt_to_ms(m_ts.group(1))
        e_ms = vtt_to_ms(m_ts.group(2))
        if s_ms is None or e_ms is None:
            invalid_blocks.append({"block_no": blk_no, "reason": "invalid_vtt_ts", "raw": block})
            continue

        settings = m_ts.group(3) or ""
        pos_tag = "{\\an8}" if re.search(r"line:\s*(?:0|1?\d)%", settings) else ""
        body_raw = "\n".join(lines[ts_idx + 1 :])
        body_raw = re.sub(r"</?(?:c|v|lang)[^>]*>", "", body_raw)
        if not body_raw.strip():
            continue
        cleaned_body, inner_pos, italic = _extract_tags(body_raw)
        cues.append(
            Cue(
                id=len(cues) + 1,
                start_ms=s_ms,
                end_ms=e_ms,
                text=cleaned_body,
                pos_tag=pos_tag or inner_pos,
                italic=italic,
                source=source,
            )
        )

    return {"cues": cues, "invalid_blocks": invalid_blocks, "encoding": enc, "format": "vtt"}


def _parse_ass(text: str, enc: str, source: str) -> dict[str, Any]:
    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    in_events = False
    format_cols: list[str] = []
    cues: list[Cue] = []
    invalid_blocks: list[dict[str, Any]] = []

    for line_no, raw_ln in enumerate(norm.split("\n"), 1):
        ln = raw_ln.strip()
        if not ln or ln.startswith(";"):
            continue
        if ln.startswith("["):
            in_events = ln.lower() == "[events]"
            continue
        if not in_events:
            continue

        if ln.lower().startswith("format:"):
            format_cols = [c.strip().lower() for c in ln.split(":", 1)[1].split(",")]
            continue
        if ln.lower().startswith("dialogue:"):
            payload = ln.split(":", 1)[1].lstrip()
            if not format_cols:
                format_cols = ["layer", "start", "end", "style", "name", "marginl", "marginr", "marginv", "effect", "text"]
            parts = payload.split(",", len(format_cols) - 1)
            if len(parts) < len(format_cols):
                invalid_blocks.append({"block_no": line_no, "reason": "malformed_ass_dialogue", "raw": ln})
                continue
            row = dict(zip(format_cols, parts))
            s_ms = ass_to_ms(row.get("start", ""))
            e_ms = ass_to_ms(row.get("end", ""))
            if s_ms is None or e_ms is None:
                invalid_blocks.append({"block_no": line_no, "reason": "invalid_ass_ts", "raw": ln})
                continue

            raw_txt = row.get("text", "").replace("\\N", "\n").replace("\\n", "\n").replace("\\h", " ")
            cleaned_body, pos_tag, italic = _extract_tags(raw_txt)
            if not cleaned_body.strip():
                continue
            cues.append(
                Cue(
                    id=len(cues) + 1,
                    start_ms=s_ms,
                    end_ms=e_ms,
                    text=cleaned_body,
                    pos_tag=pos_tag,
                    italic=italic,
                    source=source,
                )
            )

    return {"cues": cues, "invalid_blocks": invalid_blocks, "encoding": enc, "format": "ass"}


# ---------------------------------------------------------------------------
# Uploader spam & English OCR cleanup
# ---------------------------------------------------------------------------

_SPAM_PATTERNS = re.compile(
    r"(?:"
    r"opensubtitles|subscene|addic7ed|podnapisi|yify|yts\.|hd-bb\.org|"
    r"subtitles?\s+by|synced?\s+(?:and\s+)?corrected\s+by|ripped\s+by|encoded\s+by|"
    r"visit\s+us\s+at|download\s+from|support\s+us\s+and\s+become\s+vip|"
    r"advertise\s+your\s+product|https?://|www\.|t\.me/"
    r")",
    re.IGNORECASE,
)


def is_uploader_spam(cue: Cue, total_cues: int, index_in_list: int) -> bool:
    plain = strip_subtitle_tags(cue.text).strip()
    if not plain:
        return True
    near_edge = (index_in_list < 6) or (index_in_list >= max(0, total_cues - 6))
    if near_edge and _SPAM_PATTERNS.search(plain):
        return True
    if _SPAM_PATTERNS.search(plain) and any(
        tok in plain.lower() for tok in ("opensubtitles", "subscene", "hd-bb", "addic7ed", "yify")
    ):
        return True
    return False


_OCR_EXACT_REPLACEMENTS: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"\bltem\b"), "Item", "ltem->Item"),
    (re.compile(r"\blf\b"), "If", "lf->If"),
    (re.compile(r"\bl'm\b"), "I'm", "l'm->I'm"),
    (re.compile(r"\bl'll\b"), "I'll", "l'll->I'll"),
    (re.compile(r"\bl've\b"), "I've", "l've->I've"),
    (re.compile(r"\bl'd\b"), "I'd", "l'd->I'd"),
    (re.compile(r"\bln\b"), "In", "ln->In"),
    (re.compile(r"\bls\b"), "Is", "ls->Is"),
    (re.compile(r"\blt\b"), "It", "lt->It"),
    (re.compile(r"\blt's\b"), "It's", "lt's->It's"),
    (re.compile(r"\bleff\b"), "left", "leff->left"),
    (re.compile(r"\bstuft\b"), "stuff", "stuft->stuff"),
    (re.compile(r"\boft the\b"), "off the", "oft->off"),
    (re.compile(r"\bgotu\b"), "got?", "gotu->got?"),
    (re.compile(r"\bYo\?'ve\b"), "You've", "Yo?'ve->You've"),
    (re.compile(r"\bYo\?'re\b"), "You're", "Yo?'re->You're"),
    (re.compile(r"\bYo\?'ll\b"), "You'll", "Yo?'ll->You'll"),
]

_MID_W_RE = re.compile(r"([a-z])W([a-z]|\b)")
_UPPER_TW_RE = re.compile(r"\bTW([a-z]+)\b")
_COMMA_APOS_RE = re.compile(
    r"\b(Oh|Well|Hey|Yeah|Yes|No|All right|Okay|Look|Listen|Now|See|Wait|Sorry|Please|Thanks|Man|Dude|Bro|Buddy|Sir|Ma'am|Come on|God|Jesus|Christ)' ([A-Za-z])"
)
_OCR_SUSPECT_RE = re.compile(r"[A-Za-z]\?[A-Za-z]")


def clean_english_ocr(text: str) -> tuple[str, list[str], bool]:
    """Conservatively fix known OCR artifacts without mangling valid English."""
    fixes: list[str] = []
    out = text
    for pat, repl, label in _OCR_EXACT_REPLACEMENTS:
        new_out, n = pat.subn(repl, out)
        if n:
            fixes.append(label)
            out = new_out

    new_out, n = _MID_W_RE.subn(r"\1w\2", out)
    if n:
        fixes.append("mid-W->w")
        out = new_out

    new_out, n = _UPPER_TW_RE.subn(r"Tw\1", out)
    if n:
        fixes.append("TW->Tw")
        out = new_out

    new_out, n = _COMMA_APOS_RE.subn(r"\1, \2", out)
    if n:
        fixes.append("interj-apos->comma")
        out = new_out

    suspect = bool(_OCR_SUSPECT_RE.search(strip_subtitle_tags(out)))
    return out, fixes, suspect


# ---------------------------------------------------------------------------
# FFT speech-activity timeline calibration + 4-quarter cut detector
# ---------------------------------------------------------------------------

CANDIDATE_FPS_SCALES: list[tuple[str, float]] = [
    ("1:1", 1.0),
    ("25->23.976", 23.976 / 25.0),
    ("23.976->25", 25.0 / 23.976),
    ("25->24", 24.0 / 25.0),
    ("24->25", 25.0 / 24.0),
    ("24->23.976", 23.976 / 24.0),
    ("23.976->24", 24.0 / 23.976),
    ("29.97->25", 25.0 / 29.97),
    ("25->29.97", 29.97 / 25.0),
]


def rasterize_cues(cues: list[Cue], scale: float, bin_ms: int = 100, max_cap_ms: int = 18_000_000) -> np.ndarray:
    """Rasterize cue intervals into 100ms speech-activity bins with outlier timestamp cap."""
    valid_cues = [c for c in cues if 0 <= c.start_ms <= max_cap_ms and c.end_ms <= max_cap_ms + 600_000]
    if not valid_cues:
        return np.zeros(1, dtype=np.float32)
    max_ms = min(max_cap_ms, max(int(round(c.end_ms * scale)) for c in valid_cues)) + bin_ms
    n_bins = max(1, (max_ms // bin_ms) + 2)
    arr = np.zeros(n_bins, dtype=np.float32)
    for c in valid_cues:
        s = max(0, int(round(c.start_ms * scale)) // bin_ms)
        e = max(s + 1, int(round(c.end_ms * scale)) // bin_ms + 1)
        if s < n_bins:
            arr[s : min(n_bins, e)] = 1.0
    return arr


def check_quarter_drift(ref_cues: list[Cue], aligned_cues: list[Cue]) -> dict[str, Any]:
    """
    Split the reference timeline into 4 quarters (Q1-Q4) and measure median residual
    between aligned auxiliary cues and reference cues in each quarter.
    Flags piecewise_cut_suspected=True if quarter residuals diverge by > 1800ms.
    """
    if len(ref_cues) < 16 or len(aligned_cues) < 8:
        return {"quarter_medians_ms": {}, "spread_ms": 0.0, "piecewise_cut_suspected": False}

    min_t = ref_cues[0].start_ms
    max_t = ref_cues[-1].end_ms
    span = max(1, max_t - min_t)
    aln_mids = np.sort(np.array([c.mid_ms for c in aligned_cues], dtype=np.float64))

    q_medians: dict[str, float] = {}
    for qi in range(4):
        q_start = min_t + (span * qi) / 4.0
        q_end = min_t + (span * (qi + 1)) / 4.0
        diffs: list[float] = []
        for rc in ref_cues:
            if q_start <= rc.mid_ms <= q_end:
                pos = int(np.searchsorted(aln_mids, rc.mid_ms))
                cands = []
                if pos > 0:
                    cands.append(aln_mids[pos - 1])
                if pos < len(aln_mids):
                    cands.append(aln_mids[pos])
                if cands:
                    nearest = min(cands, key=lambda x: abs(x - rc.mid_ms))
                    d = float(rc.mid_ms - nearest)
                    if abs(d) <= 8000.0:
                        diffs.append(d)
        if len(diffs) >= 3:
            q_medians[f"Q{qi + 1}"] = round(float(np.median(diffs)), 1)

    if len(q_medians) >= 2:
        vals = list(q_medians.values())
        spread = float(max(vals) - min(vals))
    else:
        spread = 0.0

    return {
        "quarter_medians_ms": q_medians,
        "spread_ms": round(spread, 1),
        "piecewise_cut_suspected": spread > 1800.0,
    }


def calibrate_timeline(ref_cues: list[Cue], target_cues: list[Cue]) -> dict[str, Any]:
    """
    Find optimal (scale, offset_ms) mapping target_cues onto ref_cues using
    FFT speech-activity cross-correlation across standard cinema FPS ratios,
    followed by median residual refinement and 4-quarter cut-drift inspection.
    """
    if not ref_cues or not target_cues:
        return {
            "scale": 1.0,
            "scale_label": "1:1",
            "offset_ms": 0,
            "confidence": 0.0,
            "matched_ratio": 0.0,
            "quarter_drift": {"quarter_medians_ms": {}, "spread_ms": 0.0, "piecewise_cut_suspected": False},
        }

    bin_ms = 100
    ref_max = max(c.end_ms for c in ref_cues)
    max_cap_ms = max(18_000_000, ref_max + 1_800_000)

    ref_arr = rasterize_cues(ref_cues, 1.0, bin_ms=bin_ms, max_cap_ms=max_cap_ms)
    ref_energy = float(np.sum(ref_arr * ref_arr))
    if ref_energy <= 0:
        return {
            "scale": 1.0,
            "scale_label": "1:1",
            "offset_ms": 0,
            "confidence": 0.0,
            "matched_ratio": 0.0,
            "quarter_drift": {"quarter_medians_ms": {}, "spread_ms": 0.0, "piecewise_cut_suspected": False},
        }

    best_score = -1.0
    best_scale = 1.0
    best_label = "1:1"
    best_offset_ms = 0
    best_raw_corr = 0.0

    for label, scale in CANDIDATE_FPS_SCALES:
        tgt_arr = rasterize_cues(target_cues, scale, bin_ms=bin_ms, max_cap_ms=max_cap_ms)
        tgt_energy = float(np.sum(tgt_arr * tgt_arr))
        if tgt_energy <= 0:
            continue

        corr = signal.correlate(ref_arr, tgt_arr, mode="full", method="fft")
        denom = float(np.sqrt(ref_energy * tgt_energy)) + 1e-9
        norm_corr = corr / denom

        peak_idx = int(np.argmax(norm_corr))
        raw_corr = float(norm_corr[peak_idx])
        lag_bins = peak_idx - (len(tgt_arr) - 1)
        offset_ms = lag_bins * bin_ms

        adj_score = raw_corr + (0.015 if label == "1:1" else 0.0)
        if adj_score > best_score:
            best_score = adj_score
            best_raw_corr = raw_corr
            best_scale = scale
            best_label = label
            best_offset_ms = offset_ms

    # Sub-bin median refinement on matched midpoints
    ref_mids = np.array([c.mid_ms for c in ref_cues], dtype=np.float64)
    residuals: list[float] = []
    for c in target_cues:
        if c.end_ms > max_cap_ms:
            continue
        est_mid = best_scale * c.mid_ms + best_offset_ms
        pos = int(np.searchsorted(ref_mids, est_mid))
        cands = []
        if pos > 0:
            cands.append(ref_mids[pos - 1])
        if pos < len(ref_mids):
            cands.append(ref_mids[pos])
        if cands:
            nearest = min(cands, key=lambda r: abs(r - est_mid))
            diff = nearest - est_mid
            if abs(diff) <= 1500.0:
                residuals.append(diff)

    refined_offset = int(round(best_offset_ms + float(np.median(residuals)))) if len(residuals) >= 5 else int(round(best_offset_ms))

    aligned_preview = apply_transform(
        [c for c in target_cues if c.end_ms <= max_cap_ms], best_scale, refined_offset
    )
    tgt_mids = np.sort(np.array([c.mid_ms for c in aligned_preview], dtype=np.float64))
    matched_refs = 0
    if len(tgt_mids) > 0:
        for r_mid in ref_mids:
            pos = int(np.searchsorted(tgt_mids, r_mid))
            cands = []
            if pos > 0:
                cands.append(tgt_mids[pos - 1])
            if pos < len(tgt_mids):
                cands.append(tgt_mids[pos])
            if cands and min(abs(x - r_mid) for x in cands) <= 1200.0:
                matched_refs += 1

    matched_ratio = matched_refs / max(1, len(ref_cues))
    q_drift = check_quarter_drift(ref_cues, aligned_preview)

    return {
        "scale": best_scale,
        "scale_label": best_label,
        "offset_ms": refined_offset,
        "confidence": round(best_raw_corr, 4),
        "matched_ratio": round(matched_ratio, 4),
        "quarter_drift": q_drift,
    }


def apply_transform(cues: list[Cue], scale: float, offset_ms: int) -> list[Cue]:
    transformed: list[Cue] = []
    for c in cues:
        s = max(0, int(round(scale * c.start_ms + offset_ms)))
        e = max(s + 200, int(round(scale * c.end_ms + offset_ms)))
        transformed.append(
            Cue(
                id=c.id,
                start_ms=s,
                end_ms=e,
                text=c.text,
                pos_tag=c.pos_tag,
                italic=c.italic,
                source=c.source,
                meta=dict(c.meta),
            )
        )
    return transformed


# ---------------------------------------------------------------------------
# Virastar-Grade Persian Orthography Normalization & Linguistic Line Balancing
# ---------------------------------------------------------------------------

_PERSIAN_VERB_STEMS = (
    r"خوا|تون|دون|کن|شم|شی|شه|شیم|شین|شن|"
    r"رم|ری|ره|ریم|رین|رن|دم|دی|ده|دیم|دین|دن|"
    r"گم|گی|گه|گیم|گین|گن|بین|گیر|زن|یار|خور|بر|ذار|"
    r"فت|اد|ان|ای|ام|شید|دید|کید|رید|ید|ساز|خند|گری|"
    r"ترس|کش|مون|خواب|پاش|پر|دو|رس|گرد|ارز|فهم|شنو|"
    r"خون|نویس|فرست|بخش|شکن|ریز|سوز|باز|پوش|شو|چین|"
    r"بند|پخش|تراش|چسب|خر|فروش|شمار|گذر|لرز|مال|نشین|ورز|پسند|پذیر"
)
_MI_SPACE_RE = re.compile(rf"(?<!\S)(ن?می) (?=(?:{_PERSIAN_VERB_STEMS})[\u0622-\u06CC]*)")

# Colloquial & standard attached می/نمی forms -> add ZWNJ (never touch real nouns like زمین/تمیز/امید/فامیل/میله)
_MI_ATTACHED_RE = re.compile(
    r"(?<!\S)(ن?می)(خوا[مهی]|خوام|خوای|خواد|خوایم|خواین|خوان|"
    r"تون[مهی]|تونم|تونی|تونه|تونیم|تونین|تونن|"
    r"دون[مهی]|دونم|دونی|دونه|دونیم|دونین|دونن|"
    r"کنم|کنی|کنه|کنیم|کنین|کنید|کنن|"
    r"شم|شی|شه|شیم|شین|شید|شن|"
    r"رم|ری|ره|ریم|رین|رید|رن|"
    r"دم|دی|ده|دیم|دین|دید|دن|"
    r"گم|گی|گه|گیم|گین|گید|گن|"
    r"بینم|بینی|بینه|بینیم|بینین|بینن|"
    r"گیرم|گیری|گیره|گیریم|گیرین|گیرن|"
    r"زنم|زنی|زنه|زنیم|زنین|زنن|"
    r"برم|بری|بره|بریم|برین|برن|"
    r"فهمم|فهمی|فهمه|فهمیم|فهمین|فهمن|"
    r"خورم|خوری|خوره|خوریم|خورین|خورن|"
    r"ذارم|ذاری|ذاره|ذاریم|ذارین|ذارن)\b"
)

# Plural ها/های/... after joining letters or silent ه -> insert ZWNJ
_JOINING_END = r"بپتثجچحخسشصضطظعغفقکگلمنیه"
_NONJOINING_END = r"ادذرزژو"
_PLURAL_SUFFIX = r"ها(?:ی|یی|یم|یت|یش|ش|م|ت|مون|تون|شون)?"
_HA_ZWNJ_RE = re.compile(rf"([\u0622-\u06CC]+[{_JOINING_END}]) +({_PLURAL_SUFFIX})\b")
_HA_ATTACH_RE = re.compile(rf"([\u0622-\u06CC]{{2,}}[{_NONJOINING_END}]) +({_PLURAL_SUFFIX})\b")

# Comparative/Superlative تر / ترین
_TAR_ZWNJ_RE = re.compile(rf"([\u0622-\u06CC]{{2,}}[{_JOINING_END}]) +(ترین|تر)\b")
_TAR_ATTACH_RE = re.compile(rf"([\u0622-\u06CC]{{2,}}[{_NONJOINING_END}]) +(ترین|تر)\b")

# Silent-ه + copula / Ezafe
_HE_COPULA_RE = re.compile(r"([\u0622-\u06CC]{2,}ه) +(ام|ای|ایم|اید|اند)\b")
_HE_EZAFE_RE = re.compile(r"([\u0622-\u06CC]{2,}ه) +ی\b")

_TYPO_MAP: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"([\u0622-\u06CC])ه[\u200c ]گی\b"), r"\1گی"),
    (re.compile(r"\bابلفضل\b"), "ابوالفضل"),
    (re.compile(r"\bتروخدا\b"), "تو رو خدا"),
    (re.compile(r"\bهیچکس\b"), "هیچ‌کس"),
    (re.compile(r"\bهمینجا\b"), "همین‌جا"),
    (re.compile(r"\bاینطوری\b"), "این‌طوری"),
    (re.compile(r"\bاونطوری\b"), "اون‌طوری"),
]


def normalize_persian_safe(text: str) -> str:
    """Virastar-grade safe Persian normalization: alphabet, punctuation, ZWNJ, typos."""
    text = text.replace("\ufeff", "").replace("\x00", "")
    text = re.sub(r"[\u202A-\u202E\u200E\u200F]", "", text)
    text = text.replace("\u064A", "\u06CC").replace("\u0649", "\u06CC").replace("\u0643", "\u06A9")

    if re.search(r"[\u0600-\u06FF]", text):
        text = re.sub(r"(?<=[\u0600-\u06FF\u200c»\)!؟،])\?", "؟", text)
        text = re.sub(r"(?<=[\u0600-\u06FF\u200c»\)]) *,", "،", text)

    lines = []
    for raw_ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        ln = re.sub(r"[ \t]+", " ", raw_ln).strip()
        if not ln:
            continue
        ln = re.sub(r" +([،؟!؛])", r"\1", ln)
        ln = re.sub(r"(?<!\.) +(\.)(?!\.)", r"\1", ln)
        # Safe ZWNJ rules (note non-raw replacement strings for \u200c!)
        ln = _MI_SPACE_RE.sub("\\1\u200c", ln)
        ln = _MI_ATTACHED_RE.sub("\\1\u200c\\2", ln)
        ln = _HA_ZWNJ_RE.sub("\\1\u200c\\2", ln)
        ln = _HA_ATTACH_RE.sub(r"\1\2", ln)
        ln = _TAR_ZWNJ_RE.sub("\\1\u200c\\2", ln)
        ln = _TAR_ATTACH_RE.sub(r"\1\2", ln)
        ln = _HE_COPULA_RE.sub("\\1\u200c\\2", ln)
        ln = _HE_EZAFE_RE.sub("\\1\u200cی", ln)
        for pat, repl in _TYPO_MAP:
            ln = pat.sub(repl, ln)
        lines.append(ln)

    return "\n".join(lines)


_BREAK_AFTER_GOOD = {",", "،", ".", "؟", "!", "؛", ":"}
_CONJUNCTIONS = {"و", "که", "ولی", "اما", "چون", "تا", "یا", "اگه", "اگر", "وقتی", "بعد", "پس", "چراکه", "وگرنه"}
_NO_ORPHAN_LEFT = {
    "در", "به", "از", "با", "برای", "واسه", "توی", "تو", "روی", "رو", "زیر", "مثل",
    "یه", "یک", "این", "اون", "همه", "همه‌ی", "هر", "خیلی", "دیگه", "فقط", "حتی",
    "خود", "خودِ", "آقای", "خانم", "دکتر", "عمو", "خاله", "دایی", "یا", "باید", "نباید",
    "دارم", "داری", "داره", "داریم", "دارین", "دارن", "می‌خوام", "می‌خوای", "می‌خواد",
}


def _split_two_speakers_inline(lines: list[str]) -> list[str]:
    out: list[str] = []
    for ln in lines:
        m = re.match(r"^(-\s+.+?)\s+(-\s+.+)$", ln)
        if m:
            left, right = m.group(1).strip(), m.group(2).strip()
            if len(left) >= 4 and len(right) >= 3:
                out.append(left)
                out.append(right)
                continue
        out.append(ln)
    return out


def _balance_single_line(line: str, max_line_len: int = 42) -> list[str]:
    plain = strip_subtitle_tags(line).strip()
    if len(plain) <= max_line_len:
        return [line]

    was_italic = False
    work = line.strip()
    if re.match(r"^<i>.*</i>$", work, flags=re.IGNORECASE | re.DOTALL) and work.lower().count("<i>") == 1:
        was_italic = True
        work = work[3:-4].strip()

    has_dash = work.startswith("- ")
    prefix = "- " if has_dash else ""
    body = work[2:].strip() if has_dash else work

    words = body.split(" ")
    if len(words) < 2:
        return [line]

    total_len = len(body)
    best_idx = -1
    best_cost = 1e9

    for i in range(1, len(words)):
        left_w = words[:i]
        right_w = words[i:]
        left_s = " ".join(left_w)
        right_s = " ".join(right_w)
        l_len = len(prefix) + len(strip_subtitle_tags(left_s))
        r_len = len(strip_subtitle_tags(right_s))

        # Avoid splitting inside an inline <i>...</i> pair
        if left_s.lower().count("<i>") != left_s.lower().count("</i>"):
            continue

        cost = abs(l_len - r_len) / max(1.0, float(total_len)) * 2.0
        if l_len > 45:
            cost += (l_len - 45) * 0.8 + 4.0
        if r_len > 45:
            cost += (r_len - 45) * 0.8 + 4.0
        if l_len < 6 or r_len < 5:
            cost += 5.0

        last_left = left_w[-1]
        first_right = right_w[0]
        last_left_bare = last_left.rstrip("،.؟!؛:«»")

        if last_left and last_left[-1] in _BREAK_AFTER_GOOD:
            cost -= 3.5
        if first_right in _CONJUNCTIONS:
            cost -= 2.2
        if last_left_bare in _NO_ORPHAN_LEFT:
            cost += 4.5
        if last_left_bare.endswith("\u0650") or last_left_bare.endswith("ه‌ی"):
            cost += 3.5

        if cost < best_cost:
            best_cost = cost
            best_idx = i

    if best_idx <= 0:
        return [line]

    l_out = prefix + " ".join(words[:best_idx])
    r_out = " ".join(words[best_idx:])
    if was_italic:
        l_out = f"<i>{l_out}</i>"
        r_out = f"<i>{r_out}</i>"
    return [l_out, r_out]


def balance_persian_lines(text: str, max_line_len: int = 42) -> str:
    """Ensure <= 2 lines per cue, split merged two-speakers, and wrap long lines cleanly."""
    lines = [ln.strip() for ln in text.replace("\r\n", "\n").split("\n") if ln.strip()]
    if not lines:
        return ""
    lines = _split_two_speakers_inline(lines)

    if len(lines) == 2 and all(len(strip_subtitle_tags(ln)) <= 45 for ln in lines):
        return "\n".join(lines)

    if any(ln.startswith("-") for ln in lines) and len(lines) == 2:
        return "\n".join(lines)

    if len(lines) > 2 or (len(lines) == 2 and any(len(strip_subtitle_tags(ln)) > 45 for ln in lines)):
        if len(lines) >= 2 and lines[0].startswith("-") and lines[1].startswith("-"):
            return "\n".join(lines[:2])
        all_italic = all(re.match(r"^<i>.*</i>$", l, re.I) and l.lower().count("<i>") == 1 for l in lines)
        joined_parts = [re.sub(r"^<i>(.*)</i>$", r"\1", l, flags=re.I) if all_italic else l for l in lines]
        merged = " ".join(joined_parts)
        if all_italic:
            merged = f"<i>{merged}</i>"
        return "\n".join(_balance_single_line(merged, max_line_len=max_line_len))

    if len(lines) == 1:
        return "\n".join(_balance_single_line(lines[0], max_line_len=max_line_len))

    return "\n".join(lines)


def format_bidi_srt_line(line: str, pos_tag: str = "", italic: bool = False) -> str:
    """
    Player-safe BiDi & tag wrapper.
    - Full-line italic: {\an8}<i>\u202B<text>\u202C</i>
    - Balanced inline italic (e.g. 'گفتی <i>برگرد</i>!'): {\an8}\u202Bگفتی <i>برگرد</i>!\u202C
    """
    ln = line.strip()
    if not ln:
        return ""

    m_pos = re.match(r"^(\{\\[^}]+\})(.*)$", ln)
    effective_pos = pos_tag
    if m_pos:
        effective_pos = m_pos.group(1)
        ln = m_pos.group(2).strip()

    effective_italic = italic
    # Whole-line italic?
    if re.match(r"^<i>.*</i>$", ln, flags=re.IGNORECASE | re.DOTALL) and ln.lower().count("<i>") == 1 and ln.lower().count("</i>") == 1:
        effective_italic = True
        ln = ln[3:-4].strip()
    else:
        # Check for balanced inline italics; preserve if balanced, strip if unbalanced
        n_open = len(re.findall(r"<i>", ln, flags=re.IGNORECASE))
        n_close = len(re.findall(r"</i>", ln, flags=re.IGNORECASE))
        if n_open != n_close:
            ln = re.sub(r"</?i>", "", ln, flags=re.IGNORECASE)

    ln = re.sub(r"[\u202A-\u202E\u200E\u200F]", "", ln).strip()
    if not ln:
        return ""

    wrapped = f"\u202B{ln}\u202C"
    if effective_italic:
        wrapped = f"<i>{wrapped}</i>"
    if effective_pos:
        wrapped = f"{effective_pos}{wrapped}"
    return wrapped


# ---------------------------------------------------------------------------
# Multi-format writers (SRT / VTT / ASS)
# ---------------------------------------------------------------------------

def write_srt_bytes(blocks: list[str]) -> bytes:
    raw = ("\n\n".join(blocks) + "\n").encode("utf-8")
    assert not raw.startswith(b"\xef\xbb\xbf"), "Output must not contain UTF-8 BOM"
    return raw


def write_vtt_bytes(assembled: list[dict[str, Any]]) -> bytes:
    out = ["WEBVTT", ""]
    for seq, item in enumerate(assembled, 1):
        ts = f"{ms_to_vtt(item['start_ms'])} --> {ms_to_vtt(item['end_ms'])}"
        # Strip ASS {\an8} for VTT; convert to line:8% cue setting if present
        txt = item["text"]
        settings = ""
        if txt.startswith("{\\an8}"):
            settings = " line:8%"
            txt = txt.replace("{\\an8}", "")
        out.append(f"{seq}\n{ts}{settings}\n{txt}")
    return ("\n\n".join(out) + "\n").encode("utf-8")


def write_ass_bytes(
    assembled: list[dict[str, Any]],
    title: str = "SubForge FA",
    font: str = "Vazirmatn",
    font_size: int = 54,
) -> bytes:
    header = (
        "[Script Info]\n"
        f"Title: {title}\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1920\n"
        "PlayResY: 1080\n"
        "WrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{font},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,"
        "0,0,0,0,100,100,0,0,1,3,1.5,2,60,60,55,178\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events: list[str] = []
    for item in assembled:
        s_ass = ms_to_ass(item["start_ms"])
        e_ass = ms_to_ass(item["end_ms"])
        txt = item["text"].replace("\n", "\\N")
        txt = re.sub(r"<i>", r"{\\i1}", txt, flags=re.IGNORECASE)
        txt = re.sub(r"</i>", r"{\\i0}", txt, flags=re.IGNORECASE)
        events.append(f"Dialogue: 0,{s_ass},{e_ass},Default,,0,0,0,,{txt}")

    return (header + "\n".join(events) + "\n").encode("utf-8")
