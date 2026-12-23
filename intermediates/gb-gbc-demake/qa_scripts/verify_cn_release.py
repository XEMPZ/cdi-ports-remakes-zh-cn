#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PyBoy 无头验收：启动、选简体中文、标题选项、进入游戏、START 菜单。

注意：语言选择场景是“走到某一行再按 A”的点选场景，不是普通光标菜单。
PyBoy 的 button() 只按 1 帧，必须用 button_press/button_release 才能真正
让角色持续移动。这里把实测有效的帧数固定下来。

用法:
  python tools/verify_cn.py <rom> <outdir>
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pyboy import PyBoy

rom = sys.argv[1]
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
py = PyBoy(rom, window="null", sound_emulated=False, cgb=True)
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
    print("SHOT", name, "frame", py.frame_count, "LCDC=%02X" % py.memory[0xFF40],
          "WY=%02X" % py.memory[0xFF4A])


tick(180)
shot("00_boot")

# 语言菜单：走到第四行“简体中文”（实测约 105 帧），A 确认。
hold("down", 105, after=15)
shot("01_language_cn")
tap("a", 20, 30)
tick(700)
shot("02_title_logo")

# 标题 LOGO 后按 START 才弹出“新游戏 / 继续”选项框。
tap("start", 20, 90)
shot("03_title_choice_cn")

# 选“新游戏”，进入 Vision Henge。
tap("a", 20, 500)
shot("04_new_game_map")

# START 打开道具栏（静态 PNG 菜单）。
tap("start", 20, 60)
shot("05_inventory_cn")
tap("start", 20, 60)
shot("06_inventory_closed")

py.stop()
print("DONE", out)
