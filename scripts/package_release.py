#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3-Edition Release Packager for SubForge FA.
Builds self-contained, drop-in agent skill archives inside `dist/`:
  1. Sade:   SubForge-FA-v<v>-Sade.zip   & subforge-sade-v<v>.skill
  2. Virast: SubForge-FA-v<v>-Virast.zip & subforge-virast-v<v>.skill
  3. Parde:  SubForge-FA-v<v>-Parde.zip  & subforge-parde-v<v>.skill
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

    # 1. Sade (Pure Python stdlib)
    sade_root = repo_root / "editions" / "sade"
    sade_skill_dir = sade_root / "subforge-sade"
    sade_files: list[tuple[Path, str]] = [
        (sade_skill_dir / "SKILL.md", "subforge-sade/SKILL.md"),
        (sade_root / "README.md", "subforge-sade/README.md"),
        (sade_root / "README.fa.md", "subforge-sade/README.fa.md"),
    ]
    for py_f in sorted((sade_skill_dir / "scripts").glob("*.py")):
        sade_files.append((py_f, f"subforge-sade/scripts/{py_f.name}"))

    sade_zip = dist_dir / f"SubForge-FA-v{version}-Sade.zip"
    sade_skill = dist_dir / f"subforge-sade-v{version}.skill"
    _write_archive_pair(sade_files, sade_zip, sade_skill)

    # 2. Virast (Subtitle-only — excludes sync_audio.py & subforge_cli.py)
    virast_root = repo_root / "editions" / "virast"
    virast_scripts_allow = {
        "__init__.py",
        "srt_utils.py",
        "prepare_workpack.py",
        "validate_chunk.py",
        "build_subtitle.py",
        "verify_subtitles.py",
        "repair_subtitle.py",
        "batch_series.py",
    }
    virast_files: list[tuple[Path, str]] = [
        (virast_root / "SKILL.md", "subforge-virast/SKILL.md"),
        (virast_root / "README.md", "subforge-virast/README.md"),
        (virast_root / "README.fa.md", "subforge-virast/README.fa.md"),
        (virast_root / "requirements.txt", "subforge-virast/requirements.txt"),
        (virast_root / "virast_cli.py", "subforge-virast/scripts/virast_cli.py"),
    ]
    for ref_f in sorted(canon_refs.glob("*")):
        if ref_f.is_file():
            virast_files.append((ref_f, f"subforge-virast/references/{ref_f.name}"))
    for s_name in sorted(virast_scripts_allow):
        virast_files.append((canon_scripts / s_name, f"subforge-virast/scripts/{s_name}"))

    virast_zip = dist_dir / f"SubForge-FA-v{version}-Virast.zip"
    virast_skill = dist_dir / f"subforge-virast-v{version}.skill"
    _write_archive_pair(virast_files, virast_zip, virast_skill)

    # 3. Parde (Full Video+Audio Engine)
    parde_root = repo_root / "editions" / "parde"
    parde_files: list[tuple[Path, str]] = [
        (parde_root / "SKILL.md", "subforge-parde/SKILL.md"),
        (parde_root / "README.md", "subforge-parde/README.md"),
        (parde_root / "README.fa.md", "subforge-parde/README.fa.md"),
        (parde_root / "requirements.txt", "subforge-parde/requirements.txt"),
        (parde_root / "requirements-whisper.txt", "subforge-parde/requirements-whisper.txt"),
    ]
    for ref_f in sorted(canon_refs.glob("*")):
        if ref_f.is_file():
            parde_files.append((ref_f, f"subforge-parde/references/{ref_f.name}"))
    for py_f in sorted(canon_scripts.glob("*.py")):
        parde_files.append((py_f, f"subforge-parde/scripts/{py_f.name}"))

    parde_zip = dist_dir / f"SubForge-FA-v{version}-Parde.zip"
    parde_skill = dist_dir / f"subforge-parde-v{version}.skill"
    _write_archive_pair(parde_files, parde_zip, parde_skill)

    artifacts = [sade_zip, sade_skill, virast_zip, virast_skill, parde_zip, parde_skill]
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
