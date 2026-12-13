#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3-Edition Release Packager for SubForge FA.
Builds completely self-contained, drop-in agent skill archives inside `dist/`:
  1. Edition 1 (Classic): SubForge-FA-v<v>-Classic.zip & subforge-fa-classic-v<v>.skill
  2. Edition 2 (Studio):  SubForge-FA-v<v>-Studio.zip  & subforge-fa-studio-v<v>.skill
  3. Edition 3 (Cinema):  SubForge-FA-v<v>-Cinema.zip  & subforge-fa-cinema-v<v>.skill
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


def _clean_stale_archives(dist_dir: Path) -> None:
    for pattern in ("*.zip", "*.skill", "SHA256SUMS.txt"):
        for stale in dist_dir.glob(pattern):
            stale.unlink(missing_ok=True)


def build_release_archives(repo_root: Path, version: str = "1.0.0") -> list[Path]:
    dist_dir = repo_root / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    _clean_stale_archives(dist_dir)

    canon_skill = repo_root / "skills" / "persian-subtitle-translator"
    canon_scripts = canon_skill / "scripts"
    canon_refs = canon_skill / "references"

    # 1. Edition 1: Classic (Pure Python stdlib)
    classic_root = repo_root / "editions" / "classic"
    classic_skill_dir = classic_root / "subforge-fa-classic"
    classic_files: list[tuple[Path, str]] = [
        (classic_skill_dir / "SKILL.md", "subforge-fa-classic/SKILL.md"),
        (classic_root / "README.md", "subforge-fa-classic/README.md"),
        (classic_root / "README.fa.md", "subforge-fa-classic/README.fa.md"),
    ]
    for py_f in sorted((classic_skill_dir / "scripts").glob("*.py")):
        classic_files.append((py_f, f"subforge-fa-classic/scripts/{py_f.name}"))

    classic_zip = dist_dir / f"SubForge-FA-v{version}-Classic.zip"
    classic_skill = dist_dir / f"subforge-fa-classic-v{version}.skill"
    _write_archive_pair(classic_files, classic_zip, classic_skill)

    # 2. Edition 2: Studio (Subtitle-only studio — excludes sync_audio.py & subforge_cli.py)
    studio_root = repo_root / "editions" / "studio"
    studio_scripts_allow = {
        "__init__.py",
        "srt_utils.py",
        "prepare_workpack.py",
        "validate_chunk.py",
        "build_subtitle.py",
        "verify_subtitles.py",
        "repair_subtitle.py",
        "batch_series.py",
    }
    studio_files: list[tuple[Path, str]] = [
        (studio_root / "SKILL.md", "subforge-fa-studio/SKILL.md"),
        (studio_root / "README.md", "subforge-fa-studio/README.md"),
        (studio_root / "README.fa.md", "subforge-fa-studio/README.fa.md"),
        (studio_root / "requirements.txt", "subforge-fa-studio/requirements.txt"),
        (studio_root / "studio_cli.py", "subforge-fa-studio/scripts/studio_cli.py"),
    ]
    for ref_f in sorted(canon_refs.glob("*")):
        if ref_f.is_file():
            studio_files.append((ref_f, f"subforge-fa-studio/references/{ref_f.name}"))
    for s_name in sorted(studio_scripts_allow):
        studio_files.append((canon_scripts / s_name, f"subforge-fa-studio/scripts/{s_name}"))

    studio_zip = dist_dir / f"SubForge-FA-v{version}-Studio.zip"
    studio_skill = dist_dir / f"subforge-fa-studio-v{version}.skill"
    _write_archive_pair(studio_files, studio_zip, studio_skill)

    # 3. Edition 3: Cinema (Full Audio+Video Studio Engine)
    cinema_root = repo_root / "editions" / "cinema"
    cinema_files: list[tuple[Path, str]] = [
        (cinema_root / "SKILL.md", "subforge-fa-cinema/SKILL.md"),
        (cinema_root / "README.md", "subforge-fa-cinema/README.md"),
        (cinema_root / "README.fa.md", "subforge-fa-cinema/README.fa.md"),
        (cinema_root / "requirements.txt", "subforge-fa-cinema/requirements.txt"),
        (cinema_root / "requirements-whisper.txt", "subforge-fa-cinema/requirements-whisper.txt"),
    ]
    for ref_f in sorted(canon_refs.glob("*")):
        if ref_f.is_file():
            cinema_files.append((ref_f, f"subforge-fa-cinema/references/{ref_f.name}"))
    for py_f in sorted(canon_scripts.glob("*.py")):
        cinema_files.append((py_f, f"subforge-fa-cinema/scripts/{py_f.name}"))

    cinema_zip = dist_dir / f"SubForge-FA-v{version}-Cinema.zip"
    cinema_skill = dist_dir / f"subforge-fa-cinema-v{version}.skill"
    _write_archive_pair(cinema_files, cinema_zip, cinema_skill)

    artifacts = [classic_zip, classic_skill, studio_zip, studio_skill, cinema_zip, cinema_skill]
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
