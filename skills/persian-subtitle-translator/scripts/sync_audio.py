#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dual-Engine Acoustic Subtitle Sync Verifier & Auto-Calibrator (SubForge FA)
Supports:
  - --inspect-video: Inspect MKV/MP4 video, audio & embedded subtitle streams
  - --extract-sub <idx>: Extract an embedded subtitle stream directly via FFmpeg
  - --mode vad: Zero-ML FFmpeg bandpass RMS + FFT speech-activity cross-correlation
    (~3s, language-agnostic, requires only ffmpeg + numpy + scipy)
  - --mode whisper: 5-point Whisper word-level acoustic probe with optional
    --repair-piecewise binary-search cut localization (e.g., Unrated vs Theatrical)
  - --mode auto: Uses Whisper if installed, else falls back seamlessly to VAD
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from .srt_utils import (
        CANDIDATE_FPS_SCALES,
        Cue,
        apply_transform,
        ms_to_srt,
        parse_subtitle_detailed,
        rasterize_cues,
        strip_subtitle_tags,
    )
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from srt_utils import (
        CANDIDATE_FPS_SCALES,
        Cue,
        apply_transform,
        ms_to_srt,
        parse_subtitle_detailed,
        rasterize_cues,
        strip_subtitle_tags,
    )


# ---------------------------------------------------------------------------
# FFprobe / FFmpeg stream inspection & extraction
# ---------------------------------------------------------------------------

def inspect_video_streams(video_path: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found on PATH.")
    cmd = [
        ffprobe, "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed ({res.returncode}): {res.stderr.strip()}")
    data = json.loads(res.stdout)
    fmt = data.get("format", {})
    duration_s = float(fmt.get("duration") or 0.0)

    video_streams, audio_streams, sub_streams = [], [], []
    for st in data.get("streams", []):
        ctype = st.get("codec_type")
        idx = st.get("index")
        tags = st.get("tags", {}) or {}
        lang = tags.get("language", "und")
        title = tags.get("title", "")
        if ctype == "video":
            video_streams.append({
                "index": idx,
                "codec": st.get("codec_name"),
                "r_frame_rate": st.get("r_frame_rate"),
                "avg_frame_rate": st.get("avg_frame_rate"),
                "width": st.get("width"),
                "height": st.get("height"),
            })
        elif ctype == "audio":
            audio_streams.append({
                "index": idx,
                "codec": st.get("codec_name"),
                "language": lang,
                "title": title,
                "channels": st.get("channels"),
            })
        elif ctype == "subtitle":
            sub_idx = len(sub_streams)
            sub_streams.append({
                "stream_index": idx,
                "sub_index": sub_idx,
                "codec": st.get("codec_name"),
                "language": lang,
                "title": title,
                "extract_cmd": f'subforge extract-sub --video "{video_path}" --sub-index {sub_idx} --out "extracted_s{sub_idx}_{lang}.srt"',
            })

    return {
        "video": str(video_path),
        "duration_s": round(duration_s, 3),
        "video_streams": video_streams,
        "audio_streams": audio_streams,
        "subtitle_streams": sub_streams,
    }


def extract_embedded_subtitle(video_path: Path, sub_index: int, out_path: Path) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-y", "-i", str(video_path), "-map", f"0:s:{sub_index}", str(out_path)]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg subtitle extraction failed: {res.stderr.strip()}")
    parsed = parse_subtitle_detailed(out_path, source="en")
    return {
        "video": str(video_path),
        "sub_index": sub_index,
        "output": str(out_path),
        "cues_extracted": len(parsed["cues"]),
    }


# ---------------------------------------------------------------------------
# Pure testable sync classification & transforms
# ---------------------------------------------------------------------------

_KNOWN_RATIOS = [
    ("25 -> 23.976", 23.976 / 25.0),
    ("23.976 -> 25", 25.0 / 23.976),
    ("25 -> 24", 24.0 / 25.0),
    ("24 -> 25", 25.0 / 24.0),
    ("24 -> 23.976", 23.976 / 24.0),
    ("23.976 -> 24", 24.0 / 23.976),
]


def classify_probe_deltas(probes: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Classify acoustic probe observations into IN_SYNC, CONSTANT_OFFSET,
    LINEAR_FPS_DRIFT, or PIECEWISE_CUT_JUMP.
    delta_ms = audio_ms - srt_ms -> t_synced = scale * t_srt + offset_ms.
    """
    valid = [p for p in probes if p.get("delta_ms") is not None and p.get("srt_ms") is not None]
    if len(valid) < 2:
        if len(valid) == 1:
            d = float(valid[0]["delta_ms"])
            if abs(d) <= 300:
                return {"status": "IN_SYNC", "scale": 1.0, "offset_ms": 0, "max_abs_delta_ms": abs(d)}
            return {"status": "CONSTANT_OFFSET", "scale": 1.0, "offset_ms": int(round(d)), "max_abs_delta_ms": abs(d)}
        return {"status": "INSUFFICIENT_DATA", "scale": 1.0, "offset_ms": 0, "max_abs_delta_ms": None}

    srt_t = np.array([float(p["srt_ms"]) for p in valid], dtype=np.float64)
    wh_t = np.array([float(p["whisper_ms"]) for p in valid], dtype=np.float64)
    deltas = wh_t - srt_t

    max_abs = float(np.max(np.abs(deltas)))
    std_delta = float(np.std(deltas))
    med_delta = float(np.median(deltas))

    if max_abs <= 300.0:
        return {
            "status": "IN_SYNC",
            "scale": 1.0,
            "offset_ms": 0,
            "median_delta_ms": round(med_delta, 1),
            "max_abs_delta_ms": round(max_abs, 1),
        }

    if std_delta <= 350.0:
        return {
            "status": "CONSTANT_OFFSET",
            "scale": 1.0,
            "offset_ms": int(round(med_delta)),
            "std_delta_ms": round(std_delta, 1),
            "median_delta_ms": round(med_delta, 1),
            "max_abs_delta_ms": round(max_abs, 1),
        }

    slope_d, intercept_b = np.polyfit(srt_t, deltas, 1)
    a = 1.0 + float(slope_d)
    pred_deltas = slope_d * srt_t + intercept_b
    ss_res = float(np.sum((deltas - pred_deltas) ** 2))
    ss_tot = float(np.sum((deltas - np.mean(deltas)) ** 2)) + 1e-9
    r2 = 1.0 - (ss_res / ss_tot)
    max_fit_err = float(np.max(np.abs(deltas - pred_deltas)))

    if r2 >= 0.985 and max_fit_err <= 750.0 and abs(a - 1.0) > 0.0005:
        fps_hint = ""
        for name, ratio in _KNOWN_RATIOS:
            if abs(a - ratio) <= 0.0025:
                fps_hint = name
                break
        return {
            "status": "LINEAR_FPS_DRIFT",
            "scale": round(a, 7),
            "offset_ms": int(round(intercept_b)),
            "r2": round(r2, 5),
            "max_fit_error_ms": round(max_fit_err, 1),
            "fps_hint": fps_hint or "custom_stretch",
            "max_abs_delta_ms": round(max_abs, 1),
        }

    ordered = sorted(valid, key=lambda p: p["srt_ms"])
    jumps = []
    for i in range(len(ordered) - 1):
        d1, d2 = float(ordered[i]["delta_ms"]), float(ordered[i + 1]["delta_ms"])
        if abs(d2 - d1) > 1500.0:
            jumps.append({
                "left_srt_ms": int(ordered[i]["srt_ms"]),
                "right_srt_ms": int(ordered[i + 1]["srt_ms"]),
                "between_srt": [ms_to_srt(int(ordered[i]["srt_ms"])), ms_to_srt(int(ordered[i + 1]["srt_ms"]))],
                "left_delta_ms": round(d1, 1),
                "right_delta_ms": round(d2, 1),
                "delta_jump_ms": round(d2 - d1, 1),
            })

    return {
        "status": "PIECEWISE_CUT_JUMP",
        "scale": 1.0,
        "offset_ms": 0,
        "r2": round(r2, 5),
        "jumps": jumps,
        "max_abs_delta_ms": round(max_abs, 1),
        "recommendation": "Video cut differs from SRT release (e.g., Unrated vs Theatrical). Extract embedded stream or run --repair-piecewise.",
    }


def apply_linear_sync(cues: list[Cue], scale: float, offset_ms: int) -> list[Cue]:
    return apply_transform(cues, scale=scale, offset_ms=offset_ms)


def apply_piecewise_sync(cues: list[Cue], segments: list[tuple[int, int]]) -> list[Cue]:
    """
    Apply piecewise constant offsets [(start_from_ms, offset_ms), ...] sorted by start_from_ms.
    Each cue is shifted by the offset of the latest segment with start_from_ms <= cue.start_ms.
    """
    ordered_segs = sorted(segments, key=lambda x: x[0])
    out: list[Cue] = []
    for c in cues:
        active_offset = ordered_segs[0][1] if ordered_segs else 0
        for seg_start, seg_off in ordered_segs:
            if c.start_ms >= seg_start:
                active_offset = seg_off
            else:
                break
        s = max(0, int(round(c.start_ms + active_offset)))
        e = max(s + 200, int(round(c.end_ms + active_offset)))
        out.append(Cue(id=c.id, start_ms=s, end_ms=e, text=c.text, pos_tag=c.pos_tag, italic=c.italic, source=c.source, meta=dict(c.meta)))
    return out


# ---------------------------------------------------------------------------
# Zero-ML VAD Acoustic Engine (FFmpeg bandpass RMS + FFT correlation)
# ---------------------------------------------------------------------------

def calibrate_vad_envelope(audio_rms_100ms: np.ndarray, cues: list[Cue], bin_ms: int = 100) -> dict[str, Any]:
    """
    Zero-ML speech-activity sync: correlates a 100ms audio speech-band RMS envelope
    against SRT cue rasterization across candidate cinema FPS ratios.
    Returns status, scale, offset_ms (t_audio = scale * t_srt + offset_ms), confidence.
    """
    if len(audio_rms_100ms) < 20 or not cues:
        return {"engine": "vad", "status": "INSUFFICIENT_DATA", "scale": 1.0, "offset_ms": 0, "confidence": 0.0}

    # Adaptive binary/soft VAD mask from bandpass RMS
    med = float(np.median(audio_rms_100ms))
    p75 = float(np.percentile(audio_rms_100ms, 75))
    thresh = med + 0.35 * max(1e-6, p75 - med)
    vad = np.clip((audio_rms_100ms - med) / max(1e-6, thresh - med), 0.0, 1.0).astype(np.float32)
    vad_energy = float(np.sum(vad * vad))
    if vad_energy <= 0:
        return {"engine": "vad", "status": "INSUFFICIENT_DATA", "scale": 1.0, "offset_ms": 0, "confidence": 0.0}

    max_cap_ms = max(len(vad) * bin_ms + 600_000, 18_000_000)
    best_score = -1.0
    best_raw_corr = 0.0
    best_scale = 1.0
    best_label = "1:1"
    best_offset_ms = 0

    for label, scale in CANDIDATE_FPS_SCALES:
        srt_arr = rasterize_cues(cues, scale, bin_ms=bin_ms, max_cap_ms=max_cap_ms)
        srt_energy = float(np.sum(srt_arr * srt_arr))
        if srt_energy <= 0:
            continue

        # Cross-correlate audio VAD against scaled SRT: peak lag gives audio - scale*srt
        corr = signal.correlate(vad, srt_arr, mode="full", method="fft")
        denom = float(np.sqrt(vad_energy * srt_energy)) + 1e-9
        norm_corr = corr / denom
        peak_idx = int(np.argmax(norm_corr))
        raw_corr = float(norm_corr[peak_idx])
        lag_bins = peak_idx - (len(srt_arr) - 1)
        offset_ms = lag_bins * bin_ms

        adj = raw_corr + (0.015 if label == "1:1" else 0.0)
        if adj > best_score:
            best_score = adj
            best_raw_corr = raw_corr
            best_scale = scale
            best_label = label
            best_offset_ms = offset_ms

    if abs(best_scale - 1.0) > 0.0005:
        status = "LINEAR_FPS_DRIFT"
    elif abs(best_offset_ms) > 300:
        status = "CONSTANT_OFFSET"
    else:
        status = "IN_SYNC"

    return {
        "engine": "vad",
        "status": status,
        "scale": round(best_scale, 7),
        "fps_hint": best_label,
        "offset_ms": int(round(best_offset_ms)),
        "confidence": round(best_raw_corr, 4),
    }


def run_vad_probe(video_path: Path, srt_path: Path) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH.")
    info = inspect_video_streams(video_path)
    cues = parse_subtitle_detailed(srt_path, source="en")["cues"]
    if not cues:
        raise RuntimeError(f"No valid cues parsed from {srt_path}")

    cmd = [
        ffmpeg, "-i", str(video_path), "-vn", "-ac", "1", "-ar", "8000",
        "-af", "highpass=f=300,lowpass=f=3400", "-f", "s16le", "pipe:1",
    ]
    res = subprocess.run(cmd, capture_output=True, check=True)
    pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32)
    samples_per_bin = 800  # 100ms at 8000 Hz
    n_bins = len(pcm) // samples_per_bin
    if n_bins < 20:
        raise RuntimeError("Audio stream too short for VAD analysis.")
    frames = pcm[: n_bins * samples_per_bin].reshape(n_bins, samples_per_bin)
    rms = np.sqrt(np.mean(frames * frames, axis=1))
    diagnosis = calibrate_vad_envelope(rms, cues, bin_ms=100)
    return {"video_info": info, "probes": [], "diagnosis": diagnosis}


# ---------------------------------------------------------------------------
# Whisper 5-point Acoustic Probe + Binary-Search Cut Locator
# ---------------------------------------------------------------------------

def _tokens(text: str) -> set[str]:
    clean = re.sub(r"[^a-z0-9\s]", " ", strip_subtitle_tags(text).lower())
    return {w for w in clean.split() if len(w) >= 2}


def _text_similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    jacc = len(ta & tb) / len(ta | tb)
    seq = difflib.SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio()
    return 0.55 * jacc + 0.45 * seq


def _pick_probe_windows(cues: list[Cue], duration_s: float, n_probes: int = 5) -> list[int]:
    fracs = [0.12, 0.30, 0.50, 0.70, 0.88] if n_probes == 5 else [0.10 + (0.80 * i / max(1, n_probes - 1)) for i in range(n_probes)]
    windows_start_s: list[int] = []
    for f in fracs:
        target_ms = int(duration_s * f * 1000)
        nearby = [c for c in cues if abs(c.start_ms - target_ms) <= 120_000 and len(strip_subtitle_tags(c.text)) >= 12]
        if nearby:
            best = min(nearby, key=lambda c: abs(c.start_ms - target_ms))
            start_s = max(0, int(best.start_ms // 1000) - 8)
        else:
            start_s = max(0, int(duration_s * f) - 15)
        if start_s + 45 > duration_s:
            start_s = max(0, int(duration_s) - 46)
        windows_start_s.append(start_s)
    return windows_start_s


def _probe_single_window(
    ffmpeg: str,
    video_path: Path,
    model: Any,
    cues: list[Cue],
    start_s: int,
    lang: str,
    tmp_dir: Path,
    probe_id: Any,
) -> dict[str, Any]:
    wav_path = tmp_dir / f"probe_{probe_id}.wav"
    cmd = [
        ffmpeg, "-ss", str(start_s), "-t", "45", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-y", str(wav_path),
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    res = model.transcribe(str(wav_path), fp16=False, language=lang)
    segments = res.get("segments", [])

    matched_deltas: list[float] = []
    matched_srt_mids: list[float] = []
    sample_matches: list[dict[str, Any]] = []

    for seg in segments:
        wh_text = (seg.get("text") or "").strip()
        if len(wh_text) < 10:
            continue
        wh_mid_ms = (start_s + (seg["start"] + seg["end"]) / 2.0) * 1000.0
        cands = [c for c in cues if abs(c.mid_ms - wh_mid_ms) <= 180_000]
        best_cue, best_sim = None, 0.0
        for c in cands:
            sim = _text_similarity(wh_text, c.text)
            if sim > best_sim:
                best_sim = sim
                best_cue = c
        if best_cue is not None and best_sim >= 0.55:
            delta = wh_mid_ms - best_cue.mid_ms
            matched_deltas.append(delta)
            matched_srt_mids.append(best_cue.mid_ms)
            if len(sample_matches) < 2:
                sample_matches.append({
                    "whisper": wh_text,
                    "srt": strip_subtitle_tags(best_cue.text).replace("\n", " "),
                    "sim": round(best_sim, 2),
                    "delta_ms": round(delta, 1),
                })

    if matched_deltas:
        med_d = float(np.median(matched_deltas))
        med_srt = float(np.median(matched_srt_mids))
        return {
            "probe": probe_id,
            "window_start_s": start_s,
            "matches": len(matched_deltas),
            "srt_ms": round(med_srt, 1),
            "whisper_ms": round(med_srt + med_d, 1),
            "delta_ms": round(med_d, 1),
            "samples": sample_matches,
        }
    return {
        "probe": probe_id,
        "window_start_s": start_s,
        "matches": 0,
        "srt_ms": None,
        "whisper_ms": None,
        "delta_ms": None,
        "samples": [],
    }


def run_whisper_probe(
    video_path: Path,
    srt_path: Path,
    n_probes: int = 5,
    model_name: str | None = None,
    lang: str = "en",
    repair_piecewise: bool = False,
) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH.")
    import whisper

    if model_name is None:
        model_name = "tiny.en" if lang == "en" else "tiny"

    info = inspect_video_streams(video_path)
    duration_s = info["duration_s"]
    cues = parse_subtitle_detailed(srt_path, source="en")["cues"]
    if not cues:
        raise RuntimeError(f"No valid cues parsed from {srt_path}")

    win_starts = _pick_probe_windows(cues, duration_s, n_probes=n_probes)
    model = whisper.load_model(model_name)
    probes: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="subsync_") as tmpdir:
        tmp = Path(tmpdir)
        for idx, start_s in enumerate(win_starts, 1):
            probes.append(_probe_single_window(ffmpeg, video_path, model, cues, start_s, lang, tmp, idx))

        diagnosis = classify_probe_deltas(probes)
        diagnosis["engine"] = "whisper"

        if repair_piecewise and diagnosis["status"] == "PIECEWISE_CUT_JUMP" and diagnosis.get("jumps"):
            # Binary search up to 3 iterations on each jump interval to pinpoint cut_ms
            piecewise_segments: list[tuple[int, int]] = [(0, int(round(diagnosis["jumps"][0]["left_delta_ms"])))]
            for j_idx, jmp in enumerate(diagnosis["jumps"], 1):
                lo_ms = int(jmp["left_srt_ms"])
                hi_ms = int(jmp["right_srt_ms"])
                left_d = float(jmp["left_delta_ms"])
                right_d = float(jmp["right_delta_ms"])
                for step in range(3):
                    mid_s = max(0, ((lo_ms + hi_ms) // 2) // 1000 - 15)
                    pr = _probe_single_window(ffmpeg, video_path, model, cues, mid_s, lang, tmp, f"cut_{j_idx}_{step}")
                    if pr["delta_ms"] is None:
                        break
                    if abs(pr["delta_ms"] - left_d) <= abs(pr["delta_ms"] - right_d):
                        lo_ms = int(pr["srt_ms"] or (lo_ms + hi_ms) // 2)
                    else:
                        hi_ms = int(pr["srt_ms"] or (lo_ms + hi_ms) // 2)
                cut_ms = (lo_ms + hi_ms) // 2
                jmp["localized_cut_ms"] = cut_ms
                jmp["localized_cut_srt"] = ms_to_srt(cut_ms)
                piecewise_segments.append((cut_ms, int(round(right_d))))
            diagnosis["piecewise_segments"] = piecewise_segments

    return {"video_info": info, "probes": probes, "diagnosis": diagnosis}


def write_synced_srt(cues: list[Cue], out_path: Path) -> None:
    blocks = [f"{seq}\n{c.time_str}\n{c.text}" for seq, c in enumerate(cues, 1)]
    out_path.write_bytes(("\n\n".join(blocks) + "\n").encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SubForge FA Dual-Engine Acoustic Sync Tool")
    parser.add_argument("--inspect-video", type=Path, help="Inspect streams & embedded subtitles in a video file.")
    parser.add_argument("--extract-sub", type=int, help="Extract embedded subtitle stream index (0, 1, ...) from --video.")
    parser.add_argument("--video", type=Path, help="Path to video file (.mkv, .mp4, etc.).")
    parser.add_argument("--srt", type=Path, help="Path to English master SRT.")
    parser.add_argument("--out", type=Path, help="Output path for repaired/extracted SRT.")
    parser.add_argument("--mode", choices=("auto", "vad", "whisper"), default="auto", help="Acoustic sync engine (default: auto)")
    parser.add_argument("--lang", default="en", help="Spoken audio language ISO code for Whisper (default: en)")
    parser.add_argument("--probes", type=int, default=5, help="Number of Whisper probe points (default: 5)")
    parser.add_argument("--model", default=None, help="Whisper model name (default: tiny.en for en, tiny otherwise)")
    parser.add_argument("--apply", action="store_true", help="Apply detected offset/FPS/piecewise repair to produce synced SRT")
    parser.add_argument("--repair-piecewise", action="store_true", help="Run binary search to localize theatrical/unrated cut jumps")
    parser.add_argument("--report", type=Path, help="Optional JSON report path")
    args = parser.parse_args(argv)

    if args.inspect_video:
        info = inspect_video_streams(args.inspect_video)
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if args.extract_sub is not None:
        if not args.video:
            parser.error("--extract-sub requires --video.")
        out_p = args.out or args.video.with_name(f"{args.video.stem}_s{args.extract_sub}.srt")
        res = extract_embedded_subtitle(args.video, args.extract_sub, out_p)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if not args.video or not args.srt:
        parser.error("Provide --inspect-video, --extract-sub, or both --video and --srt.")

    mode = args.mode
    if mode == "auto":
        try:
            import whisper  # noqa: F401
            mode = "whisper"
        except Exception:
            mode = "vad"

    if mode == "vad":
        report = run_vad_probe(args.video, args.srt)
    else:
        report = run_whisper_probe(
            args.video,
            args.srt,
            n_probes=args.probes,
            model_name=args.model,
            lang=args.lang,
            repair_piecewise=args.repair_piecewise,
        )

    diag = report["diagnosis"]
    if args.apply:
        cues = parse_subtitle_detailed(args.srt, source="en")["cues"]
        synced: list[Cue] | None = None
        if diag["status"] in ("CONSTANT_OFFSET", "LINEAR_FPS_DRIFT"):
            synced = apply_linear_sync(cues, diag["scale"], diag["offset_ms"])
        elif diag["status"] == "PIECEWISE_CUT_JUMP" and diag.get("piecewise_segments"):
            synced = apply_piecewise_sync(cues, [tuple(x) for x in diag["piecewise_segments"]])
        if synced is not None:
            out_path = args.out or args.srt.with_name(args.srt.stem + ".synced.srt")
            write_synced_srt(synced, out_path)
            report["repaired_srt"] = str(out_path)
            print(f"[SYNC APPLIED] Wrote repaired SRT to: {out_path}")

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if diag["status"] in ("IN_SYNC", "CONSTANT_OFFSET", "LINEAR_FPS_DRIFT") or report.get("repaired_srt") else 1


if __name__ == "__main__":
    sys.exit(main())
