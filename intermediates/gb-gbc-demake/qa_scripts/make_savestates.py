#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 PyBoy 即时存档：语言菜单、标题中文选项、进入游戏、道具栏。

用法:
  python qa_report/scripts/make_savestates.py <rom> <outdir> [--dmg]

注意：PyBoy 的 .state 只保证同版本 PyBoy（本包 2.9.1）可读；
mGBA / BGB / SameBoy 的即时存档格式不同，不能直接混用。
"""
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pyboy import PyBoy

rom = Path(sys.argv[1])
out = Path(sys.argv[2])
dmg = "--dmg" in sys.argv[3:]
out.mkdir(parents=True, exist_ok=True)

py = PyBoy(str(rom), window="null", sound_emulated=False, cgb=not dmg)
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


def record(name):
    state = out / (name + ".state")
    with state.open("wb") as f:
        py.save_state(f)
    image = py.screen.image
    png = out / (name + ".png")
    image.resize((image.width * 3, image.height * 3), 0).save(png)
    print("STATE", name, "frame", py.frame_count, state.stat().st_size, "bytes")
    return {
        "name": name,
        "frame": py.frame_count,
        "state": state.name,
        "state_sha256": hashlib.sha256(state.read_bytes()).hexdigest(),
        "screenshot": png.name,
    }


items = []
tick(180)
# 语言菜单：走到第四行“简体中文”
hold("down", 105, after=15)
items.append(record("01_language_cn"))
# A 确认，等过场到标题 LOGO
tap("a", 20, 30)
tick(700)
# START 弹出“新游戏/继续”
tap("start", 20, 90)
items.append(record("02_title_choice_cn"))
# 选“新游戏”
tap("a", 20, 500)
items.append(record("03_new_game_map"))
# START 打开道具栏；DMG/GBC 都等 120 帧，避开白场过渡
tap("start", 20, 120)
items.append(record("04_inventory_cn"))

meta = {
    "rom": rom.name,
    "rom_sha256": hashlib.sha256(rom.read_bytes()).hexdigest(),
    "mode": "DMG" if dmg else "GBC",
    "pyboy": "2.9.1",
    "states": items,
}
(out / "states.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
py.stop()
print("DONE", out)
