"""验证运行时中文渲染：从 cjk_font_*.c 提取字形，切分为 8x8 半图块，
再扫描模拟器 VRAM（两个 CGB bank）里是否存在这些半图块。"""
import re, sys, os

FONTS = [
    "work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_0.c",
    "work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_1.c",
    "work/src/zeldas-adventure-2.2.0/gbstudio/assets/engine/src/core/cjk_font_2.c",
]


def load_glyphs():
    glyphs = []
    for path in FONTS:
        src = open(path, encoding="utf-8").read()
        body = re.search(r"= \{([^}]*)\}", src, re.S)
        toks = re.findall(r"0x[0-9a-fA-F]+|\d+", body.group(1))
        nums = [int(t, 16) if t.startswith("0x") else int(t) for t in toks]
        for gi in range(len(nums) // 32):
            rows = []
            for r in range(12):
                a = nums[gi * 32 + r * 2]
                b = nums[gi * 32 + r * 2 + 1]
                rows.append((a, b))
            glyphs.append(rows)
    return glyphs


def halftiles(glyphs):
    """返回 16 字节半图块集合：左半(px0-7)与右半(px8-15)，各分上下两段(行0-7/行4-11偏移)。"""
    left_top, left_bot, right_top, right_bot = set(), set(), set(), set()
    for rows in glyphs:
        def tile(sel, r0):
            by = bytearray()
            for r in range(r0, r0 + 8):
                a, b = rows[r] if r < 12 else (0, 0)
                if sel == "L":
                    by += bytes([0x00, a])
                else:
                    by += bytes([b, 0x00])
            return bytes(by)
        left_top.add(tile("L", 0))
        right_top.add(tile("R", 0))
        left_bot.add(tile("L", 4))
        right_bot.add(tile("R", 4))
    allt = left_top | right_top | left_bot | right_bot
    allt.discard(bytes(16))
    return allt


def vram_tiles(mem):
    out = []
    for bank in (0, 1):
        mem[0xFF4F] = bank
        data = bytes(mem[0x8000:0xA000])
        for i in range(0, len(data), 16):
            out.append(data[i:i + 16])
    mem[0xFF4F] = 0
    return out


if __name__ == "__main__":
    glyphs = load_glyphs()
    print("glyph count:", len(glyphs))
    ht = halftiles(glyphs)
    print("halftile patterns:", len(ht))
