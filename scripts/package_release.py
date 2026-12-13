#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3-Edition Release Packager for SubForge FA.
Builds completely self-contained, drop-in agent skill archives inside `dist/`:
  1. Edition 1 (Lite):     subforge-fa-v<v>-lite.zip     & persian-subtitle-lite-v<v>.skill
  2. Edition 2 (Standard): subforge-fa-v<v>-standard.zip & persian-subtitle-standard-v<v>.skill
  3. Edition 3 (Ultimate): subforge-fa-v<v>-ultimate.zip & persian-subtitle-ultimate-v<v>.skill
  4. SHA256SUMS.txt covering all 6 archives.
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_archive_pair(
    file_mappings: list[tuple[Path, str]],
    zip_path: Path,
    skill_path: Path,
) -> None:
    for target in (zip_path, skill_path):
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for src, arcname in file_mappings:
                zf.write(src, arcname)


def build_release_archives(repo_root: Path, version: str = "1.0.0") -> list[Path]:
    dist_dir = repo_root / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    canon_skill = repo_root / "skills" / "persian-subtitle-translator"
    canon_scripts = canon_skill / "scripts"
    canon_refs = canon_skill / "references"

    # 1. Edition 1: Lite (Pure Python stdlib)
    lite_root = repo_root / "editions" / "lite"
    lite_skill_dir = lite_root / "persian-subtitle-lite"
    lite_files: list[tuple[Path, str]] = [
        (lite_skill_dir / "SKILL.md", "persian-subtitle-lite/SKILL.md"),
        (lite_root / "README.md", "persian-subtitle-lite/README.md"),
        (lite_root / "README.fa.md", "persian-subtitle-lite/README.fa.md"),
    ]
    for py_f in sorted((lite_skill_dir / "scripts").glob("*.py")):
        lite_files.append((py_f, f"persian-subtitle-lite/scripts/{py_f.name}"))

    lite_zip = dist_dir / f"subforge-fa-v{version}-lite.zip"
    lite_skill = dist_dir / f"persian-subtitle-lite-v{version}.skill"
    _write_archive_pair(lite_files, lite_zip, lite_skill)

    # 2. Edition 2: Standard (Subtitle-only studio — excludes sync_audio.py & subforge_cli.py)
    std_root = repo_root / "editions" / "standard"
    std_scripts_allow = {
        "__init__.py",
        "srt_utils.py",
        "prepare_workpack.py",
        "validate_chunk.py",
        "build_subtitle.py",
        "verify_subtitles.py",
        "repair_subtitle.py",
        "batch_series.py",
    }
    std_files: list[tuple[Path, str]] = [
        (std_root / "SKILL.md", "persian-subtitle-standard/SKILL.md"),
        (std_root / "README.md", "persian-subtitle-standard/README.md"),
        (std_root / "README.fa.md", "persian-subtitle-standard/README.fa.md"),
        (std_root / "requirements.txt", "persian-subtitle-standard/requirements.txt"),
        (std_root / "standard_cli.py", "persian-subtitle-standard/scripts/standard_cli.py"),
    ]
    for ref_f in sorted(canon_refs.glob("*")):
        if ref_f.is_file():
            std_files.append((ref_f, f"persian-subtitle-standard/references/{ref_f.name}"))
    for s_name in sorted(std_scripts_allow):
        std_files.append((canon_scripts / s_name, f"persian-subtitle-standard/scripts/{s_name}"))

    std_zip = dist_dir / f"subforge-fa-v{version}-standard.zip"
    std_skill = dist_dir / f"persian-subtitle-standard-v{version}.skill"
    _write_archive_pair(std_files, std_zip, std_skill)

    # 3. Edition 3: Ultimate (Full Audio+Video Studio Engine)
    ult_root = repo_root / "editions" / "ultimate"
    ult_files: list[tuple[Path, str]] = [
        (ult_root / "SKILL.md", "persian-subtitle-ultimate/SKILL.md"),
        (ult_root / "README.md", "persian-subtitle-ultimate/README.md"),
        (ult_root / "README.fa.md", "persian-subtitle-ultimate/README.fa.md"),
        (ult_root / "requirements.txt", "persian-subtitle-ultimate/requirements.txt"),
        (ult_root / "requirements-whisper.txt", "persian-subtitle-ultimate/requirements-whisper.txt"),
    ]
    for ref_f in sorted(canon_refs.glob("*")):
        if ref_f.is_file():
            ult_files.append((ref_f, f"persian-subtitle-ultimate/references/{ref_f.name}"))
    for py_f in sorted(canon_scripts.glob("*.py")):
        ult_files.append((py_f, f"persian-subtitle-ultimate/scripts/{py_f.name}"))

    ult_zip = dist_dir / f"subforge-fa-v{version}-ultimate.zip"
    ult_skill = dist_dir / f"persian-subtitle-ultimate-v{version}.skill"
    _write_archive_pair(ult_files, ult_zip, ult_skill)

    artifacts = [lite_zip, lite_skill, std_zip, std_skill, ult_zip, ult_skill]
    sums_path = dist_dir / "SHA256SUMS.txt"
    sums_lines = [f"{_sha256(p)}  {p.name}" for p in artifacts]
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    all_out = artifacts + [sums_path]
    print(f"Packaged 3 editions ({len(all_out)} artifacts):")
    for out in all_out:
        print(f"  - {out.name} ({out.stat().st_size} bytes)")
    return all_out


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    build_release_archives(repo_root, version="1.0.0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
