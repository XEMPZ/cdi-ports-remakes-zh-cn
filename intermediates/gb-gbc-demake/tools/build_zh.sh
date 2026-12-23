#!/bin/bash
# 汉化版 ROM 构建脚本（GBC / CGB 模式）
# 用法: bash build_zh.sh [输出名]
ROOT=/home/user/workspace/10778812749891392801
CLI="$ROOT/toolchain/gbs/out/cli/gb-studio-cli.js"
PROJ="$ROOT/work/src/zeldas-adventure-2.2.0/gbstudio/vision-henge.gbsproj"
OUT="${1:-ZeldasAdventureDX-zh-cn.gbc}"
LOG="$ROOT/build/${OUT%.gbc}.log"

cd "$ROOT" || exit 1
rm -rf "$ROOT/.build_tmp"
mkdir -p "$ROOT/.build_tmp" "$ROOT/build"
rm -f "$ROOT/build/$OUT"

echo "=== build start $(date) ===" > "$LOG"
TMPDIR="$ROOT/.build_tmp" node "$CLI" --verbose make:rom "$PROJ" "$ROOT/build/$OUT" >> "$LOG" 2>&1
RC=$?
echo "=== build done rc=$RC $(date) ===" >> "$LOG"
ls -la "$ROOT/build/$OUT" >> "$LOG" 2>&1
echo "RC=$RC"
