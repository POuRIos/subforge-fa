#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Release Packager for SubForge FA.
Packages `skills/persian-subtitle-translator/` into clean, drop-in archives:
  - dist/subforge-fa-v<version>-skill.zip
  - dist/persian-subtitle-translator-v<version>.skill
  - dist/SHA256SUMS.txt
Excludes __pycache__, *.pyc, and temporary artifacts.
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


def build_release_archives(repo_root: Path, version: str = "1.0.0") -> list[Path]:
    skill_dir = repo_root / "skills" / "persian-subtitle-translator"
    if not skill_dir.exists():
        raise FileNotFoundError(f"Skill directory not found: {skill_dir}")

    dist_dir = repo_root / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    zip_path = dist_dir / f"subforge-fa-v{version}-skill.zip"
    skill_pkg_path = dist_dir / f"persian-subtitle-translator-v{version}.skill"

    files_to_pack = sorted(
        p for p in skill_dir.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and p.suffix.lower() not in (".pyc", ".pyo")
    )

    for target in (zip_path, skill_pkg_path):
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fp in files_to_pack:
                arcname = Path("persian-subtitle-translator") / fp.relative_to(skill_dir)
                zf.write(fp, arcname.as_posix())

    sums_path = dist_dir / "SHA256SUMS.txt"
    lines = [
        f"{_sha256(zip_path)}  {zip_path.name}",
        f"{_sha256(skill_pkg_path)}  {skill_pkg_path.name}",
    ]
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Packaged {len(files_to_pack)} files into:")
    for out in (zip_path, skill_pkg_path, sums_path):
        print(f"  - {out} ({out.stat().st_size} bytes)")
    return [zip_path, skill_pkg_path, sums_path]


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    build_release_archives(repo_root, version="1.0.0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
