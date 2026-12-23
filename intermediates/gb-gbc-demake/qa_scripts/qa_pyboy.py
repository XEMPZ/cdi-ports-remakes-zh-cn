#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 2 动态截图：GBC / DMG 双模式标题、语言菜单、标题选项、道具栏。

用法:
  python qa_report/scripts/qa_pyboy.py <rom> <outdir> [--dmg]

语言选择是点选场景：持续按住 Down 约 105 帧走到“简体中文”，再按 A。
PyBoy 的 button() 只按 1 帧，必须用 button_press/button_release。
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pyboy import PyBoy

rom = sys.argv[1]
out = Path(sys.argv[2])
dmg = "--dmg" in sys.argv[3:]
out.mkdir(parents=True, exist_ok=True)

py = PyBoy(rom, window="null", sound_emulated=False, cgb=not dmg)
py.set_emulation_speed(0)


def tick(n):
    for _ in range(n):
        py.tick()


def hold(button, frames, after=20):
    py.button_press(button)
    tick(frames)
    py.button_release(button)
    tick(after)


def tap(button, frames=6, after=30):
    hold(button, frames, after)


def shot(name):
    image = py.screen.image
    image.resize((image.width * 3, image.height * 3), 0).save(out / (name + ".png"))
    print("SHOT", name, "frame", py.frame_count,
          "LCDC=%02X" % py.memory[0xFF40], "WY=%02X" % py.memory[0xFF4A])


tick(180)
shot("00_boot")

hold("down", 105, after=15)
shot("01_language_cn")
tap("a", 20, 30)
tick(700)
shot("02_title_logo")

tap("start", 20, 90)
shot("03_title_choice_cn")

tap("a", 20, 500)
shot("04_new_game_map")

tap("start", 20, 120)
shot("05_inventory_cn")

py.stop()
print("DONE", out, "dmg" if dmg else "gbc")
