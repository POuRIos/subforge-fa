#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified CLI entrypoint for SubForge FA (`subforge <command> ...`).
Dispatches cleanly to sync_audio, prepare_workpack, validate_chunk,
build_subtitle, verify_subtitles, repair_subtitle, and batch_series.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from . import __version__
    from . import (
        batch_series,
        build_subtitle,
        prepare_workpack,
        repair_subtitle,
        sync_audio,
        validate_chunk,
        verify_subtitles,
    )
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from __init__ import __version__
    import batch_series
    import build_subtitle
    import prepare_workpack
    import repair_subtitle
    import sync_audio
    import validate_chunk
    import verify_subtitles


_COMMANDS = {
    "inspect": "Inspect MKV/MP4 video, audio, and embedded subtitle streams",
    "extract-sub": "Extract an embedded subtitle stream from MKV/MP4 via FFmpeg",
    "sync": "Verify or repair English master SRT sync against video audio (vad/whisper)",
    "prepare": "Build zero-drop workpack, calibrate AR/FR via FFT, and split <=60-cue chunks",
    "validate-chunk": "Validate a single translated chunk in <50ms",
    "status": "Show workpack translation progress & resume point",
    "build": "Assemble 1-to-1 Clean UTF-8 (no BOM) .srt/.vtt/.ass subtitle",
    "verify": "Run 14-Gate Studio QA & compute Composite Studio Score (0-100)",
    "repair": "Standalone Subtitle Doctor for existing messy Persian subtitles",
    "batch": "Multi-episode TV series season orchestrator (prepare/status/verify)",
}


def _print_help() -> None:
    print(f"SubForge FA v{__version__} — Studio Persian Subtitle Localization & 14-Gate QA Engine\n")
    print("Usage: subforge <command> [options]\n")
    print("Commands:")
    for cmd, desc in _COMMANDS.items():
        print(f"  {cmd:<16} {desc}")
    print("\nRun `subforge <command> --help` for command-specific options.")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        _print_help()
        return 0
    if args[0] in ("-V", "--version"):
        print(f"subforge-fa {__version__}")
        return 0

    cmd, rest = args[0], args[1:]
    if cmd == "inspect":
        if rest and not rest[0].startswith("-"):
            rest = ["--inspect-video", rest[0]] + rest[1:]
        return sync_audio.main(rest)
    if cmd == "extract-sub":
        # Support --sub-index as alias for --extract-sub
        norm_rest = ["--extract-sub" if x == "--sub-index" else x for x in rest]
        return sync_audio.main(norm_rest)
    if cmd == "sync":
        return sync_audio.main(rest)
    if cmd == "prepare":
        return prepare_workpack.main(rest)
    if cmd == "validate-chunk":
        return validate_chunk.main(rest)
    if cmd == "status":
        return validate_chunk.main(["--status"] + rest)
    if cmd == "build":
        return build_subtitle.main(rest)
    if cmd == "verify":
        return verify_subtitles.main(rest)
    if cmd == "repair":
        return repair_subtitle.main(rest)
    if cmd == "batch":
        return batch_series.main(rest)

    print(f"[FATAL] Unknown command: {cmd}", file=sys.stderr)
    _print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
