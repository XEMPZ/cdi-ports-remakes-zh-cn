#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""载入 PyBoy 即时存档。

用法:
  python load_state.py <rom> <state> [--dmg] [--headless] [--screenshot out.png]

默认打开 PyBoy SDL2 窗口，可以直接用键盘继续玩；
--headless 不打开窗口，配合 --screenshot 只导出当前画面。
"""
import os
import sys
from pathlib import Path

if "--headless" in sys.argv:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pyboy import PyBoy

rom = sys.argv[1]
state = sys.argv[2]
dmg = "--dmg" in sys.argv
headless = "--headless" in sys.argv
shot = None
if "--screenshot" in sys.argv:
    shot = Path(sys.argv[sys.argv.index("--screenshot") + 1])

py = PyBoy(rom, window="null" if headless else "SDL2",
           sound_emulated=False, cgb=not dmg, scale=3)
with open(state, "rb") as f:
    py.load_state(f)
py.tick()
print("loaded", state, "frame", py.frame_count, "ROM", rom)

if shot:
    image = py.screen.image
    image.resize((image.width * 3, image.height * 3), 0).save(shot)
    print("screenshot", shot)
    py.stop()
else:
    while py.tick():
        pass
