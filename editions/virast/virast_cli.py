#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified CLI entrypoint for SubForge FA — Virast (Subtitle-Only Edition).
Exposes prepare, validate-chunk, status, build, verify, repair, and batch.
Does not require FFmpeg or Whisper.
"""
from __future__ import annotations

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
    import validate_chunk
    import verify_subtitles


_COMMANDS = {
    "prepare": "Build workpack, calibrate AR/FR via FFT, and split <=60-cue chunks",
    "validate-chunk": "Validate a single translated chunk in <50ms",
    "status": "Show workpack translation progress & resume point",
    "build": "Assemble 1-to-1 Clean UTF-8 (no BOM) .srt/.vtt/.ass subtitle",
    "verify": "Run 14-Gate QA & compute quality score (0-100)",
    "repair": "Standalone repair for existing messy Persian subtitles",
    "batch": "Multi-episode TV series season orchestrator (prepare/status/verify)",
}


def _print_help() -> None:
    print(f"SubForge FA Virast v{__version__} — Subtitle-Only Persian Localization & 14-Gate QA\n")
    print("Usage: python virast_cli.py <command> [options]\n")
    print("Commands:")
    for cmd, desc in _COMMANDS.items():
        print(f"  {cmd:<16} {desc}")
    print("\nRun `python virast_cli.py <command> --help` for command-specific options.")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        _print_help()
        return 0
    if args[0] in ("-V", "--version"):
        print(f"subforge-virast {__version__}")
        return 0

    cmd, rest = args[0], args[1:]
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
