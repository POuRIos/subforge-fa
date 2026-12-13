#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Unit, Integration & Packaging Test Suite for SubForge FA.
Runs cleanly via `python -m unittest discover -s tests -v` or `pytest`.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "persian-subtitle-translator" / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from batch_series import batch_prepare, batch_status, batch_verify, discover_episodes
from build_subtitle import build_srt
from prepare_workpack import build_workpack, classify_and_clean_en_cue
from repair_subtitle import repair_subtitle_file
from srt_utils import (
    Cue,
    balance_persian_lines,
    calibrate_timeline,
    check_quarter_drift,
    clean_english_ocr,
    format_bidi_srt_line,
    ms_to_srt,
    normalize_persian_safe,
    parse_subtitle_detailed,
    rasterize_cues,
)
from subforge_cli import main as cli_main
from sync_audio import apply_linear_sync, apply_piecewise_sync, calibrate_vad_envelope, classify_probe_deltas
from validate_chunk import validate_chunk, workpack_status
from verify_subtitles import audit_subtitle, is_speaker_prefix, write_qa_report


class TestParsingAndOCR(unittest.TestCase):
    def test_01_srt_with_invalid_timestamp_and_multiline_sdh(self) -> None:
        res = parse_subtitle_detailed(FIXTURES_DIR / "sample_en_messy.srt")
        self.assertEqual(len(res["cues"]), 4)
        self.assertEqual(len(res["invalid_blocks"]), 1)
        self.assertEqual(res["invalid_blocks"][0]["reason"], "invalid_timestamp_range")
        cls_sdh = classify_and_clean_en_cue(res["cues"][1])
        self.assertTrue(cls_sdh["sdh_only"])

    def test_02_vtt_parsing(self) -> None:
        res = parse_subtitle_detailed(FIXTURES_DIR / "sample_vtt.vtt")
        self.assertEqual(len(res["cues"]), 2)
        self.assertEqual(res["cues"][0].start_ms, 5200)
        self.assertEqual(res["cues"][0].pos_tag, "{\\an8}")
        self.assertTrue(res["cues"][1].italic)

    def test_03_ass_combined_override_tags(self) -> None:
        res = parse_subtitle_detailed(FIXTURES_DIR / "sample_ass.ass")
        self.assertEqual(len(res["cues"]), 1)
        c = res["cues"][0]
        self.assertEqual(c.pos_tag, "{\\an8}")
        self.assertTrue(c.italic)
        self.assertIn("\n", c.text)

    def test_04_cp1256_arabic_decoding(self) -> None:
        res = parse_subtitle_detailed(FIXTURES_DIR / "sample_ar_25fps_cp1256.srt", source="ar")
        self.assertEqual(len(res["cues"]), 4)
        self.assertIn("ماركوس", res["cues"][0].text)

    def test_05_ocr_cleanup_generalized(self) -> None:
        cases = [
            ("Smoking ltem 9 right noW.", "Smoking Item 9 right now."),
            ("Yo?'ve been served.", "You've been served."),
            ("No blood leff and lost stuft.", "No blood left and lost stuff."),
            ("He drove a BMW at girls' night.", "He drove a BMW at girls' night."),
            ("Oh' shit, doWn!", "Oh, shit, down!"),
        ]
        for raw, exp in cases:
            got, _, suspect = clean_english_ocr(raw)
            self.assertEqual(got, exp)
            self.assertFalse(suspect)
        _, _, susp = clean_english_ocr("Wh?t is that?")
        self.assertTrue(susp)


class TestPersianVirastarAndFormatting(unittest.TestCase):
    def test_06_virastar_orthography_and_noun_safety(self) -> None:
        raw = "من میخوام بچه ها رو ببینم و نمیتونم با کار ها و حرف های بزرگ تر برم خونه ی دوستم، تروخدا يا ابلفضل"
        norm = normalize_persian_safe(raw)
        self.assertIn("می‌خوام", norm)
        self.assertIn("نمی‌تونم", norm)
        self.assertIn("بچه‌ها", norm)
        self.assertIn("کارها", norm)
        self.assertIn("حرف‌های", norm)
        self.assertIn("بزرگ‌تر", norm)
        self.assertIn("خونه‌ی", norm)
        self.assertIn("تو رو خدا", norm)
        self.assertIn("ابوالفضل", norm)
        self.assertNotIn("\u064A", norm)

        # Must NOT corrupt real Persian nouns starting with می/نمی
        nouns = normalize_persian_safe("زمین تمیز و امید و فامیل و میراث و میله")
        self.assertEqual(nouns, "زمین تمیز و امید و فامیل و میراث و میله")

    def test_07_he_gi_and_copula(self) -> None:
        s = normalize_persian_safe("وقتی جنده‌گی و بچه گی دیده ام")
        self.assertIn("جندگی", s)
        self.assertIn("بچگی", s)
        self.assertIn("دیده‌ام", s)

    def test_08_line_balancer_and_two_speaker_split(self) -> None:
        long_fa = "حالا فهمیدم اون راننده‌ی دیوونه‌ای که جلو خونه‌م پارک کرده بود یکی از آدم‌های خودته."
        balanced = balance_persian_lines(long_fa, max_line_len=42).split("\n")
        self.assertEqual(len(balanced), 2)
        self.assertTrue(all(len(ln) <= 45 for ln in balanced))

        two_spk = "- سلام خوبی؟ - مرسی، تو چطوری؟"
        split_lines = balance_persian_lines(two_spk).split("\n")
        self.assertEqual(len(split_lines), 2)
        self.assertTrue(split_lines[0].startswith("-") and split_lines[1].startswith("-"))

    def test_09_bidi_tag_ordering_and_balanced_inline_italics(self) -> None:
        full_it = format_bidi_srt_line("سلام رفیق!", pos_tag="{\\an8}", italic=True)
        self.assertEqual(full_it, "{\\an8}<i>\u202Bسلام رفیق!\u202C</i>")

        inline_it = format_bidi_srt_line("گفتی <i>برگرد</i> و نرو!")
        self.assertEqual(inline_it, "\u202Bگفتی <i>برگرد</i> و نرو!\u202C")

    def test_10_smart_speaker_prefix_ban(self) -> None:
        self.assertTrue(is_speaker_prefix("مارکوس: سلام", {"مارکوس"})[0])
        self.assertTrue(is_speaker_prefix("گارسون: بفرمایید")[0])
        self.assertFalse(is_speaker_prefix("قضیه اینه: اولاً پر از نره‌خره!")[0])
        self.assertFalse(is_speaker_prefix("یادمه پیش خودم گفتم: «این عالیه.»")[0])
        self.assertFalse(is_speaker_prefix("موضوع امروز: شروعی دوباره.")[0])


class TestTimelineAndDualAcousticSync(unittest.TestCase):
    def test_11_fft_25fps_offset_and_outlier_guard(self) -> None:
        en_cues, ar_cues = [], []
        true_scale = 23.976 / 25.0
        true_offset = 4500
        t = 12_000
        for i in range(1, 181):
            t += 1800 + ((i * 7919) % 4700)
            dur = 1200 + ((i * 3571) % 2100)
            en_cues.append(Cue(id=i, start_ms=t, end_ms=t + dur, text=f"Line {i}"))
            s_ar = int(round((t - true_offset) / true_scale))
            e_ar = int(round((t + dur - true_offset) / true_scale))
            if s_ar > 0:
                ar_cues.append(Cue(id=i, start_ms=s_ar, end_ms=e_ar, text=f"سطر {i}", source="ar"))
        # Inject corrupted 99-hour outlier cue -> must not OOM or break calibration
        ar_cues.append(Cue(id=999, start_ms=356_400_000, end_ms=356_402_000, text="Bad outlier"))

        cal = calibrate_timeline(en_cues, ar_cues)
        self.assertLessEqual(abs(cal["scale"] - true_scale), 0.002)
        self.assertLessEqual(abs(cal["offset_ms"] - true_offset), 250)
        self.assertGreaterEqual(cal["matched_ratio"], 0.90)
        self.assertFalse(cal["quarter_drift"]["piecewise_cut_suspected"])

    def test_12_quarter_drift_detector(self) -> None:
        ref = [Cue(id=i, start_ms=i * 10_000, end_ms=i * 10_000 + 2000, text="hi") for i in range(1, 41)]
        aln = [
            Cue(id=i, start_ms=i * 10_000 + (0 if i <= 20 else 4000), end_ms=i * 10_000 + (2000 if i <= 20 else 6000), text="hi")
            for i in range(1, 41)
        ]
        qd = check_quarter_drift(ref, aln)
        self.assertTrue(qd["piecewise_cut_suspected"])
        self.assertGreater(qd["spread_ms"], 1800.0)

    def test_13_zero_ml_vad_sync(self) -> None:
        cues = []
        t = 5000
        for i in range(1, 81):
            t += 2000 + ((i * 3137) % 3500)
            cues.append(Cue(id=i, start_ms=t, end_ms=t + 1400, text=f"Speech {i}"))
        # Audio RMS envelope at 23.976fps vs 25fps SRT + 3200ms offset
        true_scale = 25.0 / 23.976
        true_offset = 3200
        shifted_cues = apply_linear_sync(cues, true_scale, true_offset)
        rms = rasterize_cues(shifted_cues, 1.0, bin_ms=100) * 1000.0 + 50.0
        res = calibrate_vad_envelope(rms, cues, bin_ms=100)
        self.assertEqual(res["status"], "LINEAR_FPS_DRIFT")
        self.assertLessEqual(abs(res["scale"] - true_scale), 0.002)
        self.assertLessEqual(abs(res["offset_ms"] - true_offset), 300)

    def test_14_whisper_classifier_and_piecewise_sync(self) -> None:
        self.assertEqual(
            classify_probe_deltas([{"srt_ms": 500_000, "whisper_ms": 500_050, "delta_ms": 50}, {"srt_ms": 2_000_000, "whisper_ms": 1_999_950, "delta_ms": -50}])["status"],
            "IN_SYNC",
        )
        c_off = classify_probe_deltas([{"srt_ms": 500_000, "whisper_ms": 502_400, "delta_ms": 2400}, {"srt_ms": 2_000_000, "whisper_ms": 2_002_450, "delta_ms": 2450}])
        self.assertEqual(c_off["status"], "CONSTANT_OFFSET")

        ratio = 23.976 / 25.0
        p_fps = [{"srt_ms": m, "whisper_ms": ratio * m + 1200, "delta_ms": ratio * m + 1200 - m} for m in [600_000, 1_500_000, 2_700_000, 3_900_000]]
        self.assertEqual(classify_probe_deltas(p_fps)["status"], "LINEAR_FPS_DRIFT")

        p_jump = [
            {"srt_ms": 500_000, "whisper_ms": 500_050, "delta_ms": 50},
            {"srt_ms": 1_500_000, "whisper_ms": 1_500_080, "delta_ms": 80},
            {"srt_ms": 3_000_000, "whisper_ms": 3_018_550, "delta_ms": 18550},
        ]
        self.assertEqual(classify_probe_deltas(p_jump)["status"], "PIECEWISE_CUT_JUMP")

        pw = apply_piecewise_sync(
            [Cue(id=1, start_ms=100_000, end_ms=101_000, text="a"), Cue(id=2, start_ms=2_500_000, end_ms=2_501_000, text="b")],
            [(0, 100), (2_000_000, 18_500)],
        )
        self.assertEqual(pw[0].start_ms, 100_100)
        self.assertEqual(pw[1].start_ms, 2_518_500)


class TestWorkpackValidateBuildVerify(unittest.TestCase):
    def test_15_trust_gate_blocks_mismatched_aux_track(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            en_p = tmp / "en.srt"
            ar_wrong = tmp / "ar_wrong.srt"
            en_p.write_text("\n\n".join(f"{i}\n{ms_to_srt(i*4000)} --> {ms_to_srt(i*4000+1500)}\nLine {i}" for i in range(1, 21)), encoding="utf-8")
            # Completely unrelated timestamps (only 2 cues far away)
            ar_wrong.write_text("1\n01:30:00,000 --> 01:30:03,000\nنص غريب\n\n2\n01:45:00,000 --> 01:45:03,000\nنص آخر\n", encoding="utf-8")
            summary = build_workpack(en_p, tmp / "wp", ar_path=ar_wrong)
            self.assertFalse(summary["calibration"]["ar"]["trusted"])
            self.assertEqual(summary["stats"]["foreign_recovered"], 0)

    def test_16_full_pipeline_validate_chunk_and_14_gates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            movie_dir = tmp / "Film"
            wp_dir = tmp / "wp"
            movie_dir.mkdir()

            en_extra = []
            ar_extra = []
            fr_extra = []
            for idx in range(5, 25):
                s = 30_000 + (idx - 5) * 4000
                e = s + 2200
                en_extra.append(f"{idx}\n{ms_to_srt(s)} --> {ms_to_srt(e)}\nWhere is Marcus going?")
                ar_extra.append(f"{idx}\n{ms_to_srt(s + 2000)} --> {ms_to_srt(e + 2000)}\nأين يذهب ماركوس؟")
                fr_extra.append(f"{idx}\n{ms_to_srt(s + 2000)} --> {ms_to_srt(e + 2000)}\nOù va Marcus ?")

            en_p = movie_dir / "Sample.Film.2026.srt"
            en_p.write_text((FIXTURES_DIR / "sample_en_messy.srt").read_text(encoding="utf-8").replace("5\n01:55:00", "\n\n".join(en_extra) + "\n\n25\n01:55:00"), encoding="utf-8")
            ar_p = movie_dir / "ar.srt"
            ar_txt = (FIXTURES_DIR / "sample_ar_25fps_cp1256.srt").read_bytes().decode("cp1256") + "\n\n" + "\n\n".join(ar_extra)
            ar_p.write_bytes(ar_txt.encode("cp1256"))
            fr_p = movie_dir / "fr.srt"
            fr_p.write_text((FIXTURES_DIR / "sample_fr_hardsub.srt").read_text(encoding="utf-8") + "\n\n" + "\n\n".join(fr_extra), encoding="utf-8")

            summary = build_workpack(en_p, wp_dir, ar_path=ar_p, fr_path=fr_p, chunk_size=15)
            self.assertEqual(summary["stats"]["pure_sdh_skipped"], 1)
            self.assertGreaterEqual(summary["stats"]["foreign_recovered"], 1)

            bible = {
                "title": "Sample Film",
                "register_profile": "colloquial_natural",
                "glossary": {
                    "Marcus": {"fa": "مارکوس", "aliases": [], "forbidden": ["مرکوس"]},
                    "Elena": {"fa": "النا", "aliases": [], "forbidden": []},
                },
                "characters": [{"name_en": "Marcus", "name_fa": "مارکوس"}],
            }
            (wp_dir / "bible.json").write_text(json.dumps(bible, ensure_ascii=False, indent=2), encoding="utf-8")

            for cf in sorted((wp_dir / "chunks").glob("chunk_*.json")):
                cdoc = json.loads(cf.read_text(encoding="utf-8"))
                out_map = {}
                for c in cdoc["cues"]:
                    en_t = c["en"]
                    if "Item 9" in en_t:
                        out_map[str(c["id"])] = "داریم ماده ۹ می‌کشیم، مارکوس."
                    elif "♪" in en_t:
                        out_map[str(c["id"])] = "♪ کنار رودخونه می‌تازیم ♪"
                    elif "Elena" in en_t:
                        out_map[str(c["id"])] = "- به النا زنگ زدی؟\n- آره، زدم!"
                    elif "FOREIGN" in en_t:
                        out_map[str(c["id"])] = "سرورم، قصر کجاست؟"
                    else:
                        out_map[str(c["id"])] = "مارکوس کجا داره می‌ره؟"
                (wp_dir / "translations" / cf.name).write_text(json.dumps(out_map, ensure_ascii=False, indent=2), encoding="utf-8")

            # Real-time validate_chunk & status
            vc = validate_chunk(wp_dir, "1")
            self.assertTrue(vc["passed"], f"validate_chunk failed: {vc}")
            st = workpack_status(wp_dir)
            self.assertEqual(st["progress_pct"], 100.0)
            self.assertTrue(st["bible_locked"])

            # Test completeness lock refusal on missing key
            tr1 = wp_dir / "translations" / "chunk_01.json"
            orig1 = json.loads(tr1.read_text(encoding="utf-8"))
            bad1 = dict(orig1)
            bad1.pop(next(iter(bad1)))
            tr1.write_text(json.dumps(bad1, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ValueError):
                build_srt(wp_dir)
            tr1.write_text(json.dumps(orig1, ensure_ascii=False, indent=2), encoding="utf-8")

            # Build SRT + VTT + ASS
            brep = build_srt(wp_dir, fmt="srt")
            out_srt = Path(brep["output_path"])
            self.assertEqual(out_srt.name, "Sample.Film.2026.fa.srt")
            self.assertFalse(out_srt.read_bytes().startswith(b"\xef\xbb\xbf"))

            qa = audit_subtitle(out_srt, workpack_dir=wp_dir, strict=True)
            self.assertTrue(qa["passed"], f"Expected strict PASS: {qa['hard_errors']}")
            self.assertGreaterEqual(qa["studio_score_100"], 98.0)
            write_qa_report(qa, wp_dir / "qa_review.md")
            self.assertTrue((wp_dir / "qa_review.md").exists())

            ass_rep = build_srt(wp_dir, out_path=movie_dir / "out.fa.ass", fmt="ass")
            self.assertIn("Vazirmatn", Path(ass_rep["output_path"]).read_text(encoding="utf-8"))
            vtt_rep = build_srt(wp_dir, out_path=movie_dir / "out.fa.vtt", fmt="vtt")
            self.assertTrue(Path(vtt_rep["output_path"]).read_text(encoding="utf-8").startswith("WEBVTT"))

    def test_17_dual_layer_an8_overlap_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            wp = tmp / "wp"
            (wp / "chunks").mkdir(parents=True)
            (wp / "translations").mkdir(parents=True)
            master = {
                "master_en_path": str(tmp / "m.srt"),
                "master_en_name": "m.srt",
                "recommended_output_name": "m.fa.srt",
                "cues": [
                    {"id": 1, "start_ms": 1000, "end_ms": 4000, "pos_tag": "", "italic": False, "sdh_only": False},
                    {"id": 2, "start_ms": 2000, "end_ms": 4500, "pos_tag": "{\\an8}", "italic": False, "sdh_only": False},
                ],
            }
            (wp / "master_timeline.json").write_text(json.dumps(master), encoding="utf-8")
            (wp / "translations" / "chunk_01.json").write_text(json.dumps({"1": "دیالوگ پایین", "2": "تیتر بالا"}, ensure_ascii=False), encoding="utf-8")
            brep = build_srt(wp)
            self.assertEqual(brep["dual_layer_overlaps"], 1)
            qa = audit_subtitle(Path(brep["output_path"]))
            self.assertTrue(qa["passed"])

    def test_18_gates_13_14_and_hallucination_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            fa_p = tmp / "bad.fa.srt"
            # Flash cue (<450ms, >=12ch), formal leak, latin leak, speaker prefix, bracket note
            cues = [
                f"1\n00:00:01,000 --> 00:00:01,300\n\u202Bسلام دوست من حالت چطور است؟\u202C",
                f"2\n00:00:05,000 --> 00:00:08,000\n\u202Bمن نمی‌توانم به شما بگویم شاید tomorrow بروم.\u202C",
                f"3\n00:00:10,000 --> 00:00:25,000\n\u202Bمارکوس: این یه توضیح [تست] دیگه.\u202C",
            ]
            fa_p.write_bytes(("\n\n".join(cues) + "\n").encode("utf-8"))
            qa = audit_subtitle(fa_p)
            self.assertFalse(qa["passed"])
            self.assertEqual(len(qa["details"]["flash_cues"]), 1)
            self.assertEqual(len(qa["details"]["stuck_cues"]), 1)
            self.assertGreaterEqual(len(qa["details"]["register_leaks"]), 1)
            self.assertGreaterEqual(len(qa["details"]["latin_leaks"]), 1)
            self.assertLess(qa["studio_score_100"], 75.0)

        # Hallucinated fixture audit
        qa_hal = audit_subtitle(FIXTURES_DIR / "sample_hallucinated_fa.srt", en_path=FIXTURES_DIR / "sample_en_messy.srt")
        self.assertFalse(qa_hal["passed"])
        self.assertGreaterEqual(len(qa_hal["details"]["speaker_prefixes"]), 1)

    def test_19_comfort_timing_extends_short_cue(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            wp = tmp / "wp"
            (wp / "chunks").mkdir(parents=True)
            (wp / "translations").mkdir(parents=True)
            master = {
                "master_en_path": str(tmp / "m.srt"),
                "master_en_name": "m.srt",
                "recommended_output_name": "m.fa.srt",
                "cues": [
                    {"id": 1, "start_ms": 1000, "end_ms": 1600, "pos_tag": "", "italic": False, "sdh_only": False},
                    {"id": 2, "start_ms": 6000, "end_ms": 8000, "pos_tag": "", "italic": False, "sdh_only": False},
                ],
            }
            (wp / "master_timeline.json").write_text(json.dumps(master), encoding="utf-8")
            (wp / "translations" / "chunk_01.json").write_text(
                json.dumps({"1": "این جمله خیلی سریع بود و نیاز به زمان بیشتری دارد.", "2": "خوب."}, ensure_ascii=False),
                encoding="utf-8",
            )
            brep = build_srt(wp, comfort_timing=True)
            self.assertEqual(brep["comfort_extended_cues"], 1)


class TestRepairBatchCLIAndPackaging(unittest.TestCase):
    def test_20_repair_subtitle_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            messy = tmp / "messy.fa.srt"
            clean = tmp / "clean.fa.srt"
            txt = (
                "1\r\n00:00:08,000 --> 00:00:13,000\r\n"
                "من میخوام با بچه ها به خونه ي بزرگ تر برم و اين خيلي طولانيه تا ببيني چقدر خراب بوده.\r\n\r\n"
                "2\r\n00:00:12,500 --> 00:00:15,500\r\n"
                "- سلام خوبي؟ - مرسي داداش!\r\n"
            )
            messy.write_bytes(txt.replace("ی", "ي").replace("ک", "ك").encode("cp1256"))
            rep = repair_subtitle_file(messy, clean, shift_ms=500, fps_from=25.0, fps_to=23.976)
            self.assertTrue(rep["passed_after"])
            self.assertGreaterEqual(rep["score_after"], 95.0)
            self.assertFalse(clean.read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_24_verify_json_report_and_standalone_en_sdh_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            en_p = tmp / "Movie.srt"
            fa_p = tmp / "Movie.fa.srt"
            en_p.write_text(
                "1\n00:00:02,000 --> 00:00:04,000\n[SIGHS]\n\n"
                "2\n00:00:05,000 --> 00:00:08,000\nHello friend.\n\n"
                "3\n01:50:00,000 --> 01:50:03,000\nDownloaded from OpenSubtitles.org\n",
                encoding="utf-8",
            )
            fa_p.write_bytes("1\n00:00:05,000 --> 00:00:08,000\n\u202Bسلام رفیق.\u202C\n".encode("utf-8"))
            json_rep = tmp / "qa.json"
            rc = cli_main(["verify", str(fa_p), "--json", str(json_rep)])
            self.assertEqual(rc, 0)
            data = json.loads(json_rep.read_text(encoding="utf-8"))
            self.assertTrue(data["passed"])
            self.assertEqual(data["ref_cues"], 1)

    def test_25_repair_ass_export_format(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            messy = tmp / "in.fa.srt"
            out_ass = tmp / "out.fa.ass"
            messy.write_text("1\n00:00:01,000 --> 00:00:03,000\n{\\an8}<i>سلام دنیا</i>\n", encoding="utf-8")
            rep = repair_subtitle_file(messy, out_ass, fmt="ass")
            self.assertEqual(rep["format"], "ass")
            ass_txt = out_ass.read_text(encoding="utf-8")
            self.assertIn("[V4+ Styles]", ass_txt)
            self.assertIn("{\\an8}", ass_txt)
            self.assertIn("{\\i1}", ass_txt)

    def test_21_batch_series_season_orchestrator(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            s_dir = tmp / "Season01"
            wp_root = tmp / "wp_season"
            s_dir.mkdir()
            for ep in ("S01E01", "S01E02"):
                (s_dir / f"Show.{ep}.en.srt").write_text(
                    f"1\n00:00:02,000 --> 00:00:05,000\nHello Sherlock in {ep}.\n", encoding="utf-8"
                )
                (s_dir / f"Show.{ep}.ar.srt").write_text(
                    f"1\n00:00:02,000 --> 00:00:05,000\nمرحباً يا شيرلوك.\n", encoding="utf-8"
                )
            eps = discover_episodes(s_dir)
            self.assertEqual(list(eps.keys()), ["S01E01", "S01E02"])
            prep = batch_prepare(s_dir, wp_root)
            self.assertEqual(prep["episodes_prepared"], 2)
            self.assertTrue(Path(prep["series_bible_seed"]).exists())
            st = batch_status(wp_root)
            self.assertEqual(st["episodes"], 2)

            # Build FA for both episodes and verify season scorecard
            for ep in ("S01E01", "S01E02"):
                (wp_root / ep / "translations" / "chunk_01.json").write_text(
                    json.dumps({"1": f"سلام شرلوک در {ep}."}, ensure_ascii=False), encoding="utf-8"
                )
                build_srt(wp_root / ep)
            ver = batch_verify(s_dir, wp_root)
            self.assertTrue(ver["all_passed"])
            self.assertGreaterEqual(ver["average_studio_score_100"], 95.0)

    def test_22_subforge_cli_dispatch(self) -> None:
        self.assertEqual(cli_main(["--version"]), 0)
        self.assertEqual(cli_main(["--help"]), 0)

    def test_23_package_release_creates_clean_archives(self) -> None:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        from package_release import build_release_archives

        artifacts = build_release_archives(REPO_ROOT, version="1.0.0")
        self.assertEqual(len(artifacts), 7)
        for z_p in [a for a in artifacts if a.suffix in (".zip", ".skill")]:
            with zipfile.ZipFile(z_p, "r") as zf:
                names = zf.namelist()
                self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in names))


class TestThreeEditions(unittest.TestCase):
    def test_26_classic_zero_external_dependencies(self) -> None:
        import ast

        classic_scripts = REPO_ROOT / "editions" / "classic" / "subforge-fa-classic" / "scripts"
        forbidden_pkgs = {"numpy", "scipy", "charset_normalizer", "chardet", "whisper", "torch", "pysrt"}
        for py_f in sorted(classic_scripts.glob("*.py")):
            tree = ast.parse(py_f.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], forbidden_pkgs, f"External import in {py_f.name}: {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], forbidden_pkgs, f"External import in {py_f.name}: {node.module}")

    def test_27_classic_end_to_end_pipeline(self) -> None:
        import subprocess

        classic_scripts = REPO_ROOT / "editions" / "classic" / "subforge-fa-classic" / "scripts"
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            en_p = tmp / "Movie.en.srt"
            ar_p = tmp / "Movie.ar.srt"
            fr_p = tmp / "Movie.fr.srt"
            work = tmp / "work"
            out_fa = tmp / "Movie.en.fa.srt"

            en_p.write_text(
                "1\n00:00:05,000 --> 00:00:08,000\nStop right there!\n\n"
                "2\n00:00:09,000 --> 00:00:11,000\n[SIGHS]\n\n"
                "3\n01:55:00,000 --> 01:60:00,000\nVisit HD-BB.ORG\n",
                encoding="utf-8",
            )
            ar_p.write_bytes("1\r\n00:00:05,000 --> 00:00:08,000\r\nتوقّفوا!\r\n".encode("cp1256"))
            fr_p.write_text("1\n00:00:05,000 --> 00:00:08,000\nArrêtez !\n\n2\n00:00:14,000 --> 00:00:16,000\n{\\an8}Où est l'empereur ?\n", encoding="utf-8")

            r1 = subprocess.run([sys.executable, str(classic_scripts / "classic_align.py"), "--en", str(en_p), "--ar", str(ar_p), "--fr", str(fr_p), "--out", str(work)], capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            hardsubs = json.loads((work / "fr_hardsubs.json").read_text(encoding="utf-8"))
            self.assertEqual(len(hardsubs), 1)

            # Refusal on missing key
            (work / "translations" / "chunk_01.json").write_text("{}", encoding="utf-8")
            r_bad = subprocess.run([sys.executable, str(classic_scripts / "classic_build.py"), "--work", str(work), "--out", str(out_fa)], capture_output=True, text=True)
            self.assertNotEqual(r_bad.returncode, 0)

            # Complete translation + build + verify
            (work / "translations" / "chunk_01.json").write_text(json.dumps({"1": "همون‌جا وایسین!"}, ensure_ascii=False), encoding="utf-8")
            r2 = subprocess.run([sys.executable, str(classic_scripts / "classic_build.py"), "--work", str(work), "--out", str(out_fa)], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertFalse(out_fa.read_bytes().startswith(b"\xef\xbb\xbf"))

            r3 = subprocess.run([sys.executable, str(classic_scripts / "classic_verify.py"), str(out_fa), "--en", str(en_p)], capture_output=True, text=True)
            self.assertEqual(r3.returncode, 0, r3.stdout + r3.stderr)

    def test_28_package_all_three_editions(self) -> None:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        from package_release import build_release_archives

        artifacts = build_release_archives(REPO_ROOT, version="1.0.0")
        names_out = {a.name for a in artifacts}
        self.assertEqual(
            names_out,
            {
                "SubForge-FA-v1.0.0-Classic.zip",
                "subforge-fa-classic-v1.0.0.skill",
                "SubForge-FA-v1.0.0-Studio.zip",
                "subforge-fa-studio-v1.0.0.skill",
                "SubForge-FA-v1.0.0-Cinema.zip",
                "subforge-fa-cinema-v1.0.0.skill",
                "SHA256SUMS.txt",
            },
        )
        with zipfile.ZipFile(REPO_ROOT / "dist" / "SubForge-FA-v1.0.0-Classic.zip", "r") as zf:
            ns = set(zf.namelist())
            self.assertIn("subforge-fa-classic/SKILL.md", ns)
            self.assertIn("subforge-fa-classic/scripts/classic_align.py", ns)
            self.assertFalse(any("sync_audio.py" in x or "srt_utils.py" in x for x in ns))
        with zipfile.ZipFile(REPO_ROOT / "dist" / "SubForge-FA-v1.0.0-Studio.zip", "r") as zf:
            ns = set(zf.namelist())
            self.assertIn("subforge-fa-studio/SKILL.md", ns)
            self.assertIn("subforge-fa-studio/scripts/studio_cli.py", ns)
            self.assertFalse(any("sync_audio.py" in x for x in ns))
        with zipfile.ZipFile(REPO_ROOT / "dist" / "SubForge-FA-v1.0.0-Cinema.zip", "r") as zf:
            ns = set(zf.namelist())
            self.assertIn("subforge-fa-cinema/SKILL.md", ns)
            self.assertIn("subforge-fa-cinema/scripts/sync_audio.py", ns)
            self.assertIn("subforge-fa-cinema/scripts/subforge_cli.py", ns)
            self.assertIn("subforge-fa-cinema/requirements-whisper.txt", ns)

    def test_29_extracted_studio_zip_runs_standalone(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            with zipfile.ZipFile(REPO_ROOT / "dist" / "SubForge-FA-v1.0.0-Studio.zip", "r") as zf:
                zf.extractall(tmp)
            cli = tmp / "subforge-fa-studio" / "scripts" / "studio_cli.py"
            self.assertEqual(subprocess.run([sys.executable, str(cli), "--version"], check=False).returncode, 0)
            en_p = tmp / "film.srt"
            en_p.write_text("1\n00:00:05,000 --> 00:00:08,000\nHello world.\n", encoding="utf-8")
            wp = tmp / "wp"
            out_fa = tmp / "film.fa.srt"
            self.assertEqual(subprocess.run([sys.executable, str(cli), "prepare", "--en", str(en_p), "--out", str(wp)], capture_output=True).returncode, 0)
            (wp / "translations" / "chunk_01.json").write_text(json.dumps({"1": "سلام دنیا."}, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(subprocess.run([sys.executable, str(cli), "build", "--workpack", str(wp), "--out", str(out_fa)], capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run([sys.executable, str(cli), "verify", str(out_fa), "--workpack", str(wp)], capture_output=True).returncode, 0)

    def test_30_extracted_cinema_zip_runs_standalone(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            with zipfile.ZipFile(REPO_ROOT / "dist" / "SubForge-FA-v1.0.0-Cinema.zip", "r") as zf:
                zf.extractall(tmp)
            cli = tmp / "subforge-fa-cinema" / "scripts" / "subforge_cli.py"
            self.assertEqual(subprocess.run([sys.executable, str(cli), "--version"], check=False).returncode, 0)
            en_p = tmp / "film.srt"
            en_p.write_text("1\n00:00:05,000 --> 00:00:08,000\nHello cinema.\n", encoding="utf-8")
            wp = tmp / "wp"
            out_fa = tmp / "film.fa.srt"
            self.assertEqual(subprocess.run([sys.executable, str(cli), "prepare", "--en", str(en_p), "--out", str(wp)], capture_output=True).returncode, 0)
            (wp / "translations" / "chunk_01.json").write_text(json.dumps({"1": "سلام سینما."}, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(subprocess.run([sys.executable, str(cli), "build", "--workpack", str(wp), "--out", str(out_fa)], capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run([sys.executable, str(cli), "verify", str(out_fa), "--workpack", str(wp)], capture_output=True).returncode, 0)

    def test_31_showcase_benchmark_reproducible(self) -> None:
        from verify_subtitles import audit_subtitle

        en_ref = REPO_ROOT / "showcase" / "sintel_excerpt_en.srt"
        naive_fa = REPO_ROOT / "showcase" / "sintel_naive_ai.fa.srt"
        subforge_fa = REPO_ROOT / "showcase" / "sintel_subforge.fa.srt"

        rep_naive = audit_subtitle(naive_fa, en_path=en_ref)
        self.assertFalse(rep_naive["passed"])
        self.assertLess(rep_naive["studio_score_100"], 80.0)

        rep_sub = audit_subtitle(subforge_fa, en_path=en_ref)
        self.assertTrue(rep_sub["passed"], rep_sub)
        self.assertGreaterEqual(rep_sub["studio_score_100"], 95.0)

    def test_32_visual_assets_site_and_installers_present(self) -> None:
        required = [
            REPO_ROOT / "assets" / "hero-banner.png",
            REPO_ROOT / "assets" / "social-preview.png",
            REPO_ROOT / "assets" / "before-after.png",
            REPO_ROOT / "assets" / "demo.gif",
            REPO_ROOT / "site" / "index.html",
            REPO_ROOT / "scripts" / "install.ps1",
            REPO_ROOT / "scripts" / "install.sh",
        ]
        for p in required:
            self.assertTrue(p.exists(), f"Missing showcase asset: {p}")
            self.assertGreater(p.stat().st_size, 0, f"Empty file: {p}")
        self.assertLess((REPO_ROOT / "assets" / "demo.gif").stat().st_size, 2 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main(verbosity=2)
