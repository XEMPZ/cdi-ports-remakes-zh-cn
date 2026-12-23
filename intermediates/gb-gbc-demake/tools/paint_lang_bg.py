#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 language.png 背景图第 4 行绘制「简体中文」，复用 12x12 字库数据，保证与引擎渲染一致。

用法: python3 paint_lang_bg.py
输入: zh/out/cjk_index.json + zh/out/cjk_font_{0,1,2}.c
输出: 覆盖 gbstudio/assets/backgrounds/language.png（先备份为 language.orig.png）
"""
import json
import os
import re
import sys
import shutil

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.dirname(BASE)  # 工作区根

BG = os.path.join(
    WORK,
    "work/src/zeldas-adventure-2.2.0/gbstudio/assets/backgrounds/language.png",
)
INDEX = os.path.join(BASE, "out", "cjk_index.json")

GLYPHS_PER_BANK = 512
GLYPH_BYTES = 32  # 24 数据 + 8 填充

# 调色板（RGBA 原图 4 色）
PAL_RGB = {
    0: (0, 0, 0),
    1: (107, 107, 107),
    2: (187, 187, 187),
    3: (255, 255, 255),
}


_GLYPH_CACHE = {}


def load_glyph_lines(bank):
    if bank in _GLYPH_CACHE:
        return _GLYPH_CACHE[bank]
    path = os.path.join(BASE, "out", "cjk_font_%d.c" % bank)
    txt = open(path, encoding="utf-8").read()
    body = txt[txt.index("{") + 1 : txt.rindex("}")]
    lines = []
    for line in body.split("\n"):
        line = line.strip()
        if not line:
            continue
        # 每行一个字：24 个 0xHH 数据 + 8 个十进制 0 填充
        lines.append([int(v, 0) for v in line.split(",") if v.strip()])
    _GLYPH_CACHE[bank] = lines
    return lines


def glyph_row_bits(index):
    bank = index // GLYPHS_PER_BANK
    row = index % GLYPHS_PER_BANK
    g = load_glyph_lines(bank)[row]
    rows = []
    for r in range(12):
        hi = g[r * 2]
        lo = g[r * 2 + 1]
        v = (hi << 4) | (lo >> 4)
        rows.append([(v >> (11 - k)) & 1 for k in range(12)])
    return rows


def main():
    idx_map = json.load(open(INDEX, encoding="utf-8"))
    chars = ["简", "体", "中", "文"]
    missing = [c for c in chars if c not in idx_map]
    if missing:
        sys.exit("字库缺少: %s" % missing)

    im = Image.open(BG).convert("RGBA")
    a = np.array(im)
    # 建索引图
    g = a[:, :, 0]
    idx = np.zeros(g.shape, dtype=np.uint8)
    idx[g == 107] = 1
    idx[g == 187] = 2
    idx[g == 255] = 3

    x0, y0 = 40, 112  # 与前三行同一列起点；第 4 行像素 y=112..123
    step = 12
    for n, ch in enumerate(chars):
        rows = glyph_row_bits(idx_map[ch])
        gx = x0 + n * step
        for r in range(12):
            for k in range(12):
                if rows[r][k]:
                    idx[y0 + r, gx + k] = 3

    # 转回 RGBA（4 色，alpha=255）
    out = np.zeros((idx.shape[0], idx.shape[1], 4), dtype=np.uint8)
    for v, rgb in PAL_RGB.items():
        m = idx == v
        out[m, 0] = rgb[0]
        out[m, 1] = rgb[1]
        out[m, 2] = rgb[2]
        out[m, 3] = 255
    Image.fromarray(out, "RGBA").save(BG)
    print("已写入 %s" % BG)

    # 输出统计
    uniq = {}
    for ty in range(0, idx.shape[0], 8):
        for tx in range(0, idx.shape[1], 8):
            uniq[idx[ty : ty + 8, tx : tx + 8].tobytes()] = 1
    print("唯一 8x8 图块数: %d (上限约 192)" % len(uniq))


if __name__ == "__main__":
    main()
