#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线预测：按修正后的 ui.c 逻辑，算出测试文本在窗口图块表/瓦片数据里的预期结果。
用于与实际模拟器 VRAM 逐字节比对。"""
import re, json, os, sys

BASE = "/home/user/workspace/10778812749891392801"
FONTS = [
    os.path.join(BASE, "work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_0.c"),
    os.path.join(BASE, "work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_1.c"),
    os.path.join(BASE, "work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_2.c"),
]

TEXT = sys.argv[1] if len(sys.argv) > 1 else "啊，塞尔达。是我"
TEXT_BUFFER_START = 0xCC
ROW_BYTES = 32
BASE_ROW, BASE_COL = 1, 1


def load_glyphs():
    g = []
    for path in FONTS:
        src = open(path, encoding="utf-8").read()
        body = re.search(r"= \{([^}]*)\}", src, re.S).group(1)
        toks = re.findall(r"0x[0-9a-fA-F]+|\d+", body)
        nums = [int(t, 16) if t.startswith("0x") else int(t) for t in toks]
        for gi in range(len(nums) // 32):
            rows = [[nums[gi * 32 + r * 2], nums[gi * 32 + r * 2 + 1]] for r in range(12)]
            g.append(rows)
    return g


GLYPHS = load_glyphs()
IDX = json.load(open(os.path.join(BASE, "zh/out/cjk_index.json"), encoding="utf-8"))
print("glyph count:", len(GLYPHS))

FILL = 0x00
INK = 0xFF
top = bytearray([FILL] * 16)
bot = bytearray([FILL] * 16)
tiles = {}
cells = {}
state = {"ofs": 0, "next": TEXT_BUFFER_START, "row": BASE_ROW, "col": BASE_COL}


def place(index, k0, k1, pos0):
    rows = GLYPHS[index]
    for r in range(12):
        hi, lo = rows[r]
        v = (hi << 4) | (lo >> 4)
        buf = top if r < 8 else bot
        off = (r << 1) if r < 8 else ((r - 8) << 1)
        for k in range(k0, k1):
            m = 1 << (7 - (pos0 + k - k0))
            bit = (INK if ((v >> (11 - k)) & 1) else FILL) & m
            buf[off] = (buf[off] & ~m & 0xFF) | bit
            buf[off + 1] = (buf[off + 1] & ~m & 0xFF) | bit


def flush():
    t = state["next"]
    tiles[t] = bytes(top)
    cells[(state["row"], state["col"])] = t
    tiles[t + 1] = bytes(bot)
    cells[(state["row"] + 1, state["col"])] = t + 1
    state["next"] = (t + 2) & 0xFF
    if state["next"] == 0:
        state["next"] = TEXT_BUFFER_START
    state["col"] += 1
    state["ofs"] = 0
    top[:] = bytes([FILL] * 16)
    bot[:] = bytes([FILL] * 16)


def render(index):
    k1 = 8 - state["ofs"]
    place(index, 0, k1, state["ofs"])
    flush()
    place(index, k1, 12, 0)
    state["ofs"] = 12 - k1
    if state["ofs"] >= 8:
        flush()


def newline():
    if state["ofs"]:
        flush()
    state["row"] += 2
    state["col"] = BASE_COL
    state["ofs"] = 0


lines = [TEXT[i:i + 8] for i in range(0, len(TEXT), 8)]
pages = ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
print("pages:", pages)

for pi, pg in enumerate(pages):
    for ch in pg:
        if ch == "\n":
            newline()
            continue
        i = IDX[ch]
        render(i)

print("--- 预期窗口图块表（行,列）与瓦片号 ---")
for (r, c), t in sorted(cells.items()):
    print("  row%d col%d -> tile %02X" % (r, c, t))

print("--- 预期瓦片内容（连续不同瓦片号）---")


def art(b):
    out = []
    for r in range(8):
        lo, hi = b[r * 2], b[r * 2 + 1]
        out.append("".join("#" if (((hi >> (7 - c)) & 1) * 2 + ((lo >> (7 - c)) & 1)) == 3
                           else ("+" if (((hi >> (7 - c)) & 1) * 2 + ((lo >> (7 - c)) & 1)) == 2
                                 else ("-" if (((hi >> (7 - c)) & 1) * 2 + ((lo >> (7 - c)) & 1)) == 1
                                       else ".")) for c in range(8)))
    return out


used = sorted(tiles.keys())
for t in used:
    print("tile %02X: %s" % (t, " ".join("%02X" % x for x in tiles[t])))
for ca, cb in zip(used[0::2], used[1::2]):
    print("pairs %02X/%02X:" % (ca, cb))
    a1, a2 = art(tiles[ca]), art(tiles[cb])
    for r in range(8):
        print("   " + a1[r] + "  " + a2[r])

json.dump({"cells": {"%d,%d" % k: v for k, v in cells.items()},
           "tiles": {str(k): list(v) for k, v in tiles.items()}},
          open(os.path.join(BASE, "zh/out/predict.json"), "w"), ensure_ascii=False)
print("saved zh/out/predict.json")
