#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
EXPECTED_BASE_SHA256="7a924cf9bec27abc421fcd0076c3baa0fd8abbed70f54f35c1b3d24e1140d3ea"

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <extracted-original-game-dir> <new-output-dir>" >&2
  exit 2
fi
SOURCE_DIR="$(cd "$1" && pwd -P)"
OUTPUT_ARG="$2"
OUTPUT_PARENT_ARG="$(dirname "$OUTPUT_ARG")"
if [[ ! -d "$OUTPUT_PARENT_ARG" ]]; then
  echo "Output parent directory must already exist: $OUTPUT_PARENT_ARG" >&2
  exit 1
fi
OUTPUT_DIR="$(cd "$OUTPUT_PARENT_ARG" && pwd -P)/$(basename "$OUTPUT_ARG")"

if [[ ! -f "$SOURCE_DIR/data.win" ]]; then
  echo "Missing $SOURCE_DIR/data.win; extract the original v0.1.4 package first." >&2
  exit 1
fi
if [[ -e "$OUTPUT_DIR" ]]; then
  echo "Output path already exists; choose a new directory: $OUTPUT_DIR" >&2
  exit 1
fi
case "$OUTPUT_DIR/" in
  "$SOURCE_DIR/"*) echo "Output must be outside the original directory." >&2; exit 1 ;;
esac
command -v xdelta3 >/dev/null 2>&1 || { echo "xdelta3 is required and must be in PATH." >&2; exit 1; }

ACTUAL_BASE_SHA256="$(sha256sum "$SOURCE_DIR/data.win" | awk '{print $1}')"
if [[ "$ACTUAL_BASE_SHA256" != "$EXPECTED_BASE_SHA256" ]]; then
  echo "Wrong base data.win SHA-256: $ACTUAL_BASE_SHA256" >&2
  echo "Expected: $EXPECTED_BASE_SHA256" >&2
  exit 1
fi

mkdir -p "$OUTPUT_DIR"
cp -a "$SOURCE_DIR/." "$OUTPUT_DIR/"
chmod u+w "$OUTPUT_DIR/data.win" "$OUTPUT_DIR/Localization/AvailableLanguages.json"
xdelta3 -d -s "$SOURCE_DIR/data.win" \
  "$SCRIPT_DIR/patch/data.win.xdelta" "$OUTPUT_DIR/data.win.patch.tmp"
mv -f "$OUTPUT_DIR/data.win.patch.tmp" "$OUTPUT_DIR/data.win"
cp "$SCRIPT_DIR/overlay/Localization/AvailableLanguages.json" "$OUTPUT_DIR/Localization/AvailableLanguages.json"
cp "$SCRIPT_DIR/overlay/Localization/StringsCN.json" "$OUTPUT_DIR/Localization/StringsCN.json"
cp "$SCRIPT_DIR/overlay/CREDITS.md" "$OUTPUT_DIR/CREDITS.md"
mkdir -p "$OUTPUT_DIR/Localization/SpritesCN"
cp -a "$SCRIPT_DIR/overlay/Localization/SpritesCN/." "$OUTPUT_DIR/Localization/SpritesCN/"

echo "Simplified Chinese patch applied to: $OUTPUT_DIR"
echo "Original source directory was left unchanged."
