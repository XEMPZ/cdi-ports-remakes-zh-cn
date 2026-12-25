#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从中文译文提取用字，渲染 12x12 点阵，生成引擎用 C 字库文件。

产出：
  zh/out/cjk_charset.json   字表（index -> 字符），index 0..94 = ASCII 32..126
  zh/out/cjk_font.c         可直接放进引擎 src/core/ 的 C 文件
"""
import json, os, sys, glob  # glob 用于清理旧的单文件字库

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The repository keeps the archived scripts and tables in one directory.
FLAT = not os.path.isdir(os.path.join(BASE, "translation"))
if FLAT:
    BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(BASE)
LOCAL_FONT = os.path.join(os.path.dirname(BASE), "font",
                          "fusion-pixel-12px-monospaced-zh_hans.ttf")
FONT_PATH = os.environ.get("CN_FONT_PATH") or (
    LOCAL_FONT if os.path.exists(LOCAL_FONT)
    else "fusion-pixel-12px-monospaced-zh_hans.ttf"
)
SRC_JSON = os.path.join(BASE, "translation", "zh_all.json")
OUT_DIR = BASE if FLAT else os.path.join(BASE, "out")
GLYPH_BYTES = 24          # 12 行，每行 2 字节
PAD = 32                  # 每字在 ROM 中占 32 字节（512 字/库）
PER_BANK = 512

EXTRA = "简体中文塞尔达传说存档读取退出游戏道具状态地图提示继续吃\u3000"  # Retain v4 indices, even after the dialogue edit.

# Fusion Pixel 12px lacks U+8F98. A non-empty .notdef square is not a glyph.
EXTRA_ROWS = {
    '辘': (0x408, 0xF7F, 0x44A, 0xA7F, 0xF4B, 0x27F, 0x240, 0xF55, 0x25E, 0x254, 0x295, 0x29B),
}

def render(char, font):
    if char in EXTRA_ROWS:
        return [(v >> 4, (v & 15) << 4) for v in EXTRA_ROWS[char]]

    from PIL import Image, ImageDraw
    im = Image.new("L", (12, 12), 0)
    d = ImageDraw.Draw(im)
    ox = 3 if ord(char) < 127 else 0
    d.text((ox, 0), char, fill=255, font=font)
    rows = []
    for y in range(12):
        hi = 0
        lo = 0
        for x in range(12):
            if im.getpixel((x, y)) > 96:
                if x < 8:
                    hi |= 0x80 >> x
                else:
                    lo |= 0x80 >> (x - 8)
        rows.append((hi, lo))
    return rows

def main():
    from PIL import ImageFont
    data = {}
    for _n in ("zh_all.json", "zh_extra.json", "ui_labels.json"):
        _p = os.path.join(BASE, _n) if FLAT else os.path.join(BASE, "translation", _n)
        if os.path.exists(_p):
            data.update(json.load(open(_p, encoding="utf-8")))
    used = set()
    for v in data.values():
        for ch in v:
            used.add(ch)
    cjk = sorted(c for c in used if ord(c) > 127)
    for c in EXTRA:
        if ord(c) > 127 and c not in cjk:
            cjk.append(c)
    cjk = sorted(set(cjk))

    ascii_chars = [chr(c) for c in range(32, 127)]
    charset = ascii_chars + cjk
    print("ASCII %d + CJK %d = %d 字" % (len(ascii_chars), len(cjk), len(charset)))

    font = ImageFont.truetype(FONT_PATH, 12)
    missing_box = render(chr(0x10ffff), font)
    glyphs = []
    blank = []
    for ch in charset:
        rows = render(ch, font)
        if ch not in (" ", "\u3000") and (rows == missing_box or not any(hi or lo for hi, lo in rows)):
            blank.append(ch)
        glyphs.append(rows)

    if blank:
        raise SystemExit("字库缺字（空白或缺字符号）: " + "".join(blank))

    nbanks = (len(glyphs) + PER_BANK - 1) // PER_BANK
    header = ["/* 自动生成：12x12 CJK 点阵字库；每字 32 字节（24 字节数据 + 8 字节填充） */",
              "#include <gbdk/platform.h>",
              "#include \"gbs_types.h\"",
              "",
              "#define CJK_ASCII_BASE 32u",
              "#define CJK_CJK_BASE 95u",
              "#define CJK_GLYPH_COUNT %du" % len(glyphs),
              "#define CJK_BANK_COUNT %du" % nbanks,
              "#define CJK_GLYPHS_PER_BANK %du" % PER_BANK,
              ""]
    # 关键：GB Studio 的 gbspack 按“单个 .o 文件的 bank 区大小”分配 ROM bank，
    # 上限 BANK_SIZE = 16384。同一文件里多个 `#pragma bank 255` 数组会被 SDCC 归入
    # 同一个 bank 区（3*16KB≈48KB）从而触发 "Object files too large to fit in bank"。
    # 因此每个字库单独写成一个 .c 文件，使每个 .o 的 bank 区不超过 16KB。
    # 注意：不生成 bank 号数组。BANK() 只能用于运行时表达式，不能出现在静态初始化式里；
    # 改由 ui.c 在渲染时用 BANK(cjk_glyphs_N) 直接取实际 bank 号。
    for b in range(nbanks):
        chunk = glyphs[b * PER_BANK:(b + 1) * PER_BANK]
        lines = list(header)
        lines.append("#pragma bank 255")
        lines.append("BANKREF(cjk_glyphs_%d)" % b)
        lines.append("const UBYTE cjk_glyphs_%d[%d] = {" % (b, max(1, len(chunk)) * PAD))
        body = []
        for rows in chunk:
            vals = []
            for hi, lo in rows:
                vals.append("0x%02X,0x%02X" % (hi, lo))
            vals.append("0,0,0,0,0,0,0,0")
            body.append(",".join(vals))
        lines.append(",\n".join(body))
        lines.append("};")
        lines.append("")
        open(os.path.join(OUT_DIR, "cjk_font_%d.c" % b), "w", encoding="utf-8").write("\n".join(lines))
    json.dump({"ascii_base": 32, "cjk_base": 95, "charset": charset},
              open(os.path.join(OUT_DIR, "cjk_charset.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # 按字表索引生成 python 映射，方便文本生成器使用
    idx = {ch: i for i, ch in enumerate(charset)}
    json.dump(idx, open(os.path.join(OUT_DIR, "cjk_index.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print("库数:", nbanks, "总字节:", len(glyphs) * PAD)
    print("已写出 cjk_font.c / cjk_charset.json / cjk_index.json")

if __name__ == "__main__":
    main()
