#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""运行时中文渲染验证：跑 ROM，定期截图，并导出窗口图块表 + 瓦片数据，
把文本区引用到的瓦片渲染成 ASCII 点阵，直接肉眼核对汉字是否画对。"""
import sys, os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
from pyboy import PyBoy

ROM = sys.argv[1]
OUT = sys.argv[2]
FRAMES = int(sys.argv[3]) if len(sys.argv) > 3 else 900
os.makedirs(OUT, exist_ok=True)

py = PyBoy(ROM, window="null", sound_emulated=False, cgb=True)
try:
    py.set_emulation_speed(0)
except Exception:
    pass

mem = py.memory


def read_vram(bank):
    try:
        mem[0xFF4F] = bank
    except Exception:
        pass
    return bytes(mem[0x8000:0xA000])


def read_map(where, bank):
    try:
        mem[0xFF4F] = bank
    except Exception:
        pass
    return bytes(mem[where:where + 0x400])


def snapshot(tag):
    try:
        im = py.screen.image
        p = os.path.join(OUT, tag + ".png")
        im.resize((im.width * 3, im.height * 3), 0).save(p)
        return p
    except Exception as e:
        print("shot fail:", e)
        return None


def tile_art(data, t):
    b = data[t * 16:(t + 1) * 16]
    out = []
    for r in range(8):
        lo = b[r * 2]
        hi = b[r * 2 + 1]
        line = ""
        for c in range(8):
            bit = 7 - c
            v = ((hi >> bit) & 1) * 2 + ((lo >> bit) & 1)
            line += "#" if v == 3 else ("+" if v == 2 else ("-" if v == 1 else "."))
        out.append(line)
    return out


for f in range(FRAMES):
    py.tick()
    if f % 60 == 59:
        snapshot("f%03d" % (f + 1))

print("=== final frame", py.frame_count)
print("WY=%02X SCY=%02X" % (mem[0xFF4A], mem[0xFF42]))

vram0 = read_vram(0)
vram1 = read_vram(1)
win0 = read_map(0x9C00, 0)
win1 = read_map(0x9C00, 1)

print("--- 窗口图块表(0x9C00 VBK0) 行0..7 ---")
for y in range(8):
    print("row%d %s" % (y, " ".join("%02X" % b for b in win0[y * 32:(y + 1) * 32][:20])))
print("--- 窗口属性(VBK1) 行0..7 ---")
for y in range(8):
    print("row%d %s" % (y, " ".join("%02X" % b for b in win1[y * 32:(y + 1) * 32][:20])))

print("--- 瓦片 ASCII 点阵（VBK0, 0xCC..0xE7, 每 2 个瓦片组成一个 8x16 字块）---")
for t in range(0xCC, 0xE8, 2):
    a1 = tile_art(vram0, t)
    a2 = tile_art(vram0, t + 1)
    print("tile %02X/%02X:" % (t, t + 1))
    for r in range(8):
        print("   " + a1[r] + "  " + a2[r])

py.stop()
print("DONE")
