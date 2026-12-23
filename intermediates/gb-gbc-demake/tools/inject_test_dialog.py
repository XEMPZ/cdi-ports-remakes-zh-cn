#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""临时插入测试对话（仅用于验证运行时中文渲染，验证后立即还原）。
用法: python3 inject_test_dialog.py apply|restore
"""
import json, os, shutil, sys, uuid

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.dirname(BASE)
SCENE = os.path.join(
    WORK,
    "work/src/zeldas-adventure-2.2.0/gbstudio/project/scenes/language/scene.gbsres",
)
BAK = SCENE + ".testbak"

IDX = json.load(open(os.path.join(BASE, "out", "cjk_index.json"), encoding="utf-8"))
SKIP = (0, 10, 36, 37, 92)


def enc_byte(v):
    b = v
    for s in sorted(SKIP):
        if s <= b:
            b += 1
    return b


def esc(page):
    s = []
    for ch in page:
        if ch == "\n":
            s.append("\n")
            continue
        code = ord(ch)
        if code < 128:
            s.append("\\x%02X" % code)
            continue
        i = IDX[ch]
        s.append("\\x0C\\x%02X\\x%02X" % (enc_byte(i >> 5), enc_byte(i & 31)))
    return "".join(s)


def main():
    action = sys.argv[1]
    if action == "restore":
        if os.path.exists(BAK):
            shutil.move(BAK, SCENE)
            print("已还原", SCENE)
        else:
            print("无需还原（备份不存在）")
        return
    if not os.path.exists(BAK):
        shutil.copy2(SCENE, BAK)
    d = json.load(open(SCENE, encoding="utf-8"))
    # 取工程真实译文（保证每个字都在 12x12 字库中）
    zh = json.load(open(os.path.join(BASE, "translation", "zh_all.json"), encoding="utf-8"))
    src = "啊，塞尔达。是我"
    lines = [src[i:i + 8] for i in range(0, len(src), 8)]
    pages = ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
    txt = [esc(p) for p in pages]
    ev = {
        "command": "EVENT_TEXT",
        "args": {
            "text": txt,
            "avatarId": "",
            "__collapse": False,
        },
        "id": str(uuid.uuid4()),
    }
    d["script"] = d.get("script", []) + [ev]
    json.dump(d, open(SCENE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("已注入测试对话：", pages)
    print("已备份：", BAK)


if __name__ == "__main__":
    main()
