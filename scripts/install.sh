#!/usr/bin/env bash
# SubForge FA — macOS / Linux 1-Line Installer
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.sh | bash -s -- studio claude

set -euo pipefail

EDITION="${1:-studio}"
AGENT="${2:-antigravity}"
VERSION="${3:-1.0.0}"

case "$EDITION" in
  classic) TITLE="Classic"; FOLDER="subforge-fa-classic" ;;
  studio)  TITLE="Studio";  FOLDER="subforge-fa-studio" ;;
  cinema)  TITLE="Cinema";  FOLDER="subforge-fa-cinema" ;;
  *)
    echo "Invalid edition '$EDITION'. Choose: classic | studio | cinema" >&2
    exit 1
    ;;
esac

case "$AGENT" in
  antigravity) DEST_ROOT="$HOME/.gemini/config/skills" ;;
  claude)      DEST_ROOT="$HOME/.claude/skills" ;;
  cursor)      DEST_ROOT="$PWD/.cursor/skills" ;;
  *)
    echo "Invalid agent '$AGENT'. Choose: antigravity | claude | cursor" >&2
    exit 1
    ;;
esac

ZIP_NAME="SubForge-FA-v${VERSION}-${TITLE}.zip"
URL="https://github.com/POuRIos/subforge-fa/releases/download/v${VERSION}/${ZIP_NAME}"
TMP_ZIP="$(mktemp -t subforge-XXXX.zip)"

mkdir -p "$DEST_ROOT"
echo "Downloading SubForge FA (${TITLE} v${VERSION})..."
curl -fsSL "$URL" -o "$TMP_ZIP"

rm -rf "${DEST_ROOT:?}/${FOLDER}"
unzip -q -o "$TMP_ZIP" -d "$DEST_ROOT"
rm -f "$TMP_ZIP"

TARGET_DIR="${DEST_ROOT}/${FOLDER}"
echo ""
echo "Installed ${TITLE} edition to: ${TARGET_DIR}"
if [ "$EDITION" = "classic" ]; then
  echo "Next step: Zero dependencies required! Start translating right away."
elif [ "$EDITION" = "studio" ]; then
  echo "Next step: pip install -r \"${TARGET_DIR}/requirements.txt\""
else
  echo "Next step: pip install -r \"${TARGET_DIR}/requirements.txt\"  (plus ffmpeg on PATH)"
fi
