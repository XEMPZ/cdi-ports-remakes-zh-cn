#!/bin/bash
# 组装并打包简体中文汉化交付物
set -u
ROOT=/home/user/workspace/10778812749891392801
DIST="$ROOT/dist/Zeldas_Adventure_DX_CN_汉化包"
cd "$ROOT" || exit 1
rm -rf "$DIST"
mkdir -p "$DIST"/{汉化产物,补丁,引擎补丁源码,汉化工具,译文,文档,验证截图}

# --- 汉化产物 ---
for f in build/Zeldas_Adventure_DX_v2.2.0_CN.gbc build/Zeldas_Adventure_DX_v2.2.0_CN_DMG.gb; do
  [ -f "$f" ] && cp -f "$f" "$DIST/汉化产物/"
done
[ -f build/vanilla.gbc ] && cp -f build/vanilla.gbc "$DIST/汉化产物/ZeldasAdventureDX-v2.2.0-vanilla.gbc"
[ -f build/zh_t3.gbc ] && cp -f build/zh_t3.gbc "$DIST/汉化产物/ZeldasAdventureDX-zh-cn-中间版本.gbc"

# --- 补丁 ---
for f in build/*.bps build/*.ips; do
  [ -f "$f" ] && cp -f "$f" "$DIST/补丁/"
done

# --- 引擎补丁源码 ---
cp -f work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/ui.c   "$DIST/引擎补丁源码/"
cp -f work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/include/ui.h   "$DIST/引擎补丁源码/" 2>/dev/null
cp -f work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/vm_ui.c "$DIST/引擎补丁源码/" 2>/dev/null
cp -f work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_0.c "$DIST/引擎补丁源码/" 2>/dev/null
cp -f work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_1.c "$DIST/引擎补丁源码/" 2>/dev/null
cp -f work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_2.c "$DIST/引擎补丁源码/" 2>/dev/null

# --- 汉化工具 ---
cp -f zh/tools/*.py    "$DIST/汉化工具/" 2>/dev/null
cp -f zh/tools/*.js    "$DIST/汉化工具/" 2>/dev/null
cp -f zh/tools/*.sh    "$DIST/汉化工具/" 2>/dev/null

# --- 译文 ---
cp -f zh/translation/*.json "$DIST/译文/" 2>/dev/null
cp -f zh/out/cjk_charset.json zh/out/cjk_index.json "$DIST/译文/" 2>/dev/null

# --- 文档 ---
cp -f 交付/汉化技术报告.md "$DIST/文档/" 2>/dev/null
cp -f README-汉化包使用说明.md "$DIST/" 2>/dev/null

# --- 验证截图 ---
cp -f verify/t3/*.png "$DIST/验证截图/" 2>/dev/null
cp -f zh/menu_blobs/*_bin.png zh/menu_blobs/*_lines.png zh/menu_blobs/*_diff.png "$DIST/验证截图/" 2>/dev/null

ZIP="$ROOT/dist/Zeldas_Adventure_DX_CN_汉化包.zip"
rm -f "$ZIP"
cd "$ROOT/dist" && zip -r -q "$ZIP" "Zeldas_Adventure_DX_CN_汉化包"
echo "打包完成: $ZIP"
ls -la "$ZIP"
