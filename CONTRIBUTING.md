# Contributing to SubForge FA

Contributions are welcome! Whether you are fixing a Persian Virastar edge case, adding a new subtitle format feature, or improving acoustic sync precision:

## Development Setup
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
python -m unittest discover -s tests -v
```

## Guidelines
1. Keep **zero code duplication** between the `subforge` CLI package and `skills/persian-subtitle-translator/scripts/`.
2. Every script must support both `subforge_fa.*` package imports and direct `python path/to/script.py` execution.
3. Add unit or integration tests in `tests/test_subforge.py` for every bugfix or new QA gate.
4. Never commit personal file paths, copyrighted movie subtitles, or temporary workpacks.
5. Follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`).
