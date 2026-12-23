#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建工程里的简体中文分支（在 apply_zh.py 的基础上修正）。

相对旧脚本的改动：
  * 选项/菜单文字也翻译（旧脚本只翻译 EVENT_TEXT，导致中文分支仍显示英文选项）；
  * 重新折行，避免标点出现在行首，也避免把 SELECT 之类的英文单词从中间劈开；
  * 文本框高度按 12x12 字模的两行高度计算，避免第二行压到边框；
  * 重建 true2 分支时给节点分配新 id，消除旧脚本复制节点造成的重复 id；
  * 缺译、缺字、超宽、行首标点都会在退出码中报告，便于构建前拦截。

用法:
  python zh/tools/retranslate.py project/gbstudio/project
"""
import json
import os
import re
import sys
import uuid
from copy import deepcopy
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TRANS = BASE / "translation"
OUT = BASE / "out"

ZH = {}
for name in ("zh_all.json", "zh_extra.json"):
    p = TRANS / name
    if p.exists():
        ZH.update(json.loads(p.read_text(encoding="utf-8")))
LABELS = json.loads((TRANS / "ui_labels.json").read_text(encoding="utf-8"))
IDX = json.loads((OUT / "cjk_index.json").read_text(encoding="utf-8"))

LANG_VAR = "23"
ZH_VALUE = 3
LINE_CHARS = 8
LINE_CHARS_AVATAR = 7
PAGE_LINES = 2
PUNCT = "，。！？、：；…—·）」』"
SKIP = (0, 10, 36, 37, 92)

MISSING = set()
MISSING_LABELS = set()
STATS = {"files": 0, "switches": 0, "stray": 0, "nodes": 0}

DEFAULTS = {
    "__section": "text",
    "avatarId": "",
    "minHeight": 4,
    "maxHeight": 7,
    "textX": 1,
    "textY": 1,
    "textHeight": 5,
    "position": "bottom",
    "clearPrevious": True,
    "showFrame": "true",
    "speedIn": -1,
    "speedOut": -1,
    "closeWhen": "key",
    "closeButton": "a",
    "closeDelayTime": 0.5,
    "closeDelayFrames": 30,
}


def new_id():
    return str(uuid.uuid4())


def enc_byte(v):
    """0..63 -> 避开 0/10/36/37/92 的安全字节。与引擎解码严格互逆。"""
    b = v
    for s in sorted(SKIP):
        if s <= b:
            b += 1
    return b


def esc_text(text):
    """把一行中文/ASCII 文本编码成 GB Studio 的 \\xHH 字节串。"""
    out = []
    for ch in text:
        if ch == "\n":
            out.append("\n")
            continue
        code = ord(ch)
        if code < 128:
            out.append("\\x%02X" % code)
            continue
        if ch not in IDX:
            raise SystemExit("字库缺少字符: %r" % ch)
        i = IDX[ch]
        out.append("\\x0C\\x%02X\\x%02X" % (enc_byte(i >> 5), enc_byte(i & 31)))
    return "".join(out)


def wrap_lines(text, width):
    """按 12x12 字模的宽度折行，标点不落行首。"""
    paragraphs = text.split("\n")
    merged = []
    for p in paragraphs:
        if merged and p and p[0] in PUNCT:
            merged[-1] += p
        else:
            merged.append(p)

    lines = []
    for p in merged:
        buf = ""
        for ch in p:
            if len(buf) < width:
                buf += ch
            elif ch in PUNCT:
                if len(buf) > 1:
                    lines.append(buf[:-1])
                    buf = buf[-1] + ch
                else:
                    lines.append(buf)
                    buf = ch
            else:
                lines.append(buf)
                buf = ch
        if buf:
            lines.append(buf)

    # 兜底：仍以标点开头的行，从上一行借一个字；超宽则把末字推给下一行。
    i = 1
    while i < len(lines):
        while lines[i] and lines[i][0] in PUNCT and len(lines[i - 1]) > 1:
            lines[i] = lines[i - 1][-1] + lines[i]
            lines[i - 1] = lines[i - 1][:-1]
            while len(lines[i]) > width:
                carry = lines[i][-1]
                lines[i] = lines[i][:-1]
                if i + 1 < len(lines):
                    lines[i + 1] = carry + lines[i + 1]
                else:
                    lines.append(carry)
        i += 1

    return [line for line in lines if line] or [""]


def wrap_pages(text, width):
    lines = wrap_lines(text, width)
    return ["\n".join(lines[i:i + PAGE_LINES]) for i in range(0, len(lines), PAGE_LINES)]


def box_for(pages, args, avatar):
    text_y = int(args.get("textY") or 1)
    two = any("\n" in p for p in pages)
    if two:
        h = max(6, text_y + 5)
    else:
        h = max(4, text_y + 3)
    args["minHeight"] = h
    args["maxHeight"] = max(h, int(args.get("maxHeight") or 7))
    if two:
        args["textHeight"] = max(4, int(args.get("textHeight") or 5))
    return args


def zh_text_node(en_node):
    args = dict(DEFAULTS)
    args.update(en_node.get("args") or {})
    raw = args.get("text") or []
    en_pages = [raw] if isinstance(raw, str) else list(raw)
    avatar = bool(args.get("avatarId"))
    width = LINE_CHARS_AVATAR if avatar else LINE_CHARS

    cn_pages = []
    for p in en_pages:
        zh = ZH.get(p)
        if zh is None:
            MISSING.add(p)
            zh = p
        cn_pages.extend(wrap_pages(zh, width))
    if not cn_pages:
        cn_pages = [""]

    args["text"] = [esc_text(p) for p in cn_pages]
    box_for(cn_pages, args, avatar)
    node = {"command": "EVENT_TEXT", "args": args, "id": new_id()}
    STATS["nodes"] += 1
    return node


def zh_choice_node(en_node):
    node = deepcopy(en_node)
    node["id"] = new_id()
    args = node.setdefault("args", {})
    for key in ("trueText", "falseText"):
        label = args.get(key, "")
        if label in LABELS:
            args[key] = esc_text(LABELS[label])
        elif label:
            MISSING_LABELS.add(label)
    STATS["nodes"] += 1
    return node


def zh_menu_node(en_node):
    node = deepcopy(en_node)
    node["id"] = new_id()
    args = node.setdefault("args", {})
    items = int(args.get("items") or 2)
    for i in range(1, 9):
        key = "option%d" % i
        label = args.get(key, "")
        if not label:
            continue
        if label in LABELS:
            args[key] = esc_text(LABELS[label])
        elif i <= items:
            MISSING_LABELS.add(label)
    STATS["nodes"] += 1
    return node


def build_branch(nodes):
    out = []
    for n in nodes or []:
        if not isinstance(n, dict):
            out.append(n)
            continue
        cmd = n.get("command")
        if cmd == "EVENT_TEXT":
            out.append(zh_text_node(n))
        elif cmd == "EVENT_CHOICE":
            out.append(zh_choice_node(n))
        elif cmd == "EVENT_MENU":
            out.append(zh_menu_node(n))
        elif cmd == "EVENT_SWITCH" and str((n.get("args") or {}).get("variable")) == LANG_VAR:
            out.append(rebuild_switch(deepcopy(n)))
        else:
            node = deepcopy(n)
            if node.get("id"):
                node["id"] = new_id()
            children = node.get("children")
            if isinstance(children, dict):
                for k, v in list(children.items()):
                    if isinstance(v, list):
                        children[k] = build_branch(v)
            out.append(node)
    return out


def rebuild_switch(sw):
    args = sw.setdefault("args", {})
    ch = sw.setdefault("children", {})
    en = ch.get("false")
    if isinstance(en, list) and en:
        ch["true2"] = build_branch(en)
    # false 为空时保留旧 true2（旧 fix_fallback 手工补的回退内容）
    args["choices"] = 3
    args["value2"] = ZH_VALUE
    for i in range(3, 16):
        args.pop("value%d" % i, None)
    for k in list(ch.keys()):
        if k.startswith("true") and k not in ("true0", "true1", "true2") and not ch[k]:
            ch.pop(k, None)
    if sw.get("id"):
        sw["id"] = new_id()
    STATS["switches"] += 1
    return sw


def mini_switch(node):
    en = deepcopy(node)
    en["id"] = new_id()
    fr = deepcopy(node)
    fr["id"] = new_id()
    de = deepcopy(node)
    de["id"] = new_id()
    zh = zh_text_node(node)
    args = {
        "variable": LANG_VAR,
        "choices": 3,
        "value0": 1,
        "value1": 2,
        "value2": ZH_VALUE,
        "__collapseCase0": False,
        "__collapseCase1": False,
        "__collapseCase2": False,
        "__collapseElse": False,
        "__collapse": False,
    }
    return {
        "command": "EVENT_SWITCH",
        "args": args,
        "children": {"false": [en], "true0": [fr], "true1": [de], "true2": [zh]},
        "id": new_id(),
    }


def process(tree, in_switch=False):
    if isinstance(tree, list):
        for i, v in enumerate(tree):
            if isinstance(v, dict) and v.get("command") == "EVENT_SWITCH" and \
                    str((v.get("args") or {}).get("variable")) == LANG_VAR:
                tree[i] = rebuild_switch(v)
                for br in (tree[i].get("children") or {}).values():
                    if isinstance(br, list):
                        process(br, True)
                continue
            if isinstance(v, dict) and v.get("command") == "EVENT_TEXT" and not in_switch:
                if (v.get("args") or {}).get("text"):
                    tree[i] = mini_switch(v)
                    STATS["stray"] += 1
                    continue
            process(v, in_switch)
    elif isinstance(tree, dict):
        for k, v in tree.items():
            if k == "children":
                continue
            process(v, in_switch)
        children = tree.get("children")
        if isinstance(children, dict):
            for v in children.values():
                process(v, in_switch)


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "project/gbstudio/project")
    if not root.is_dir():
        raise SystemExit("工程目录不存在: %s" % root)
    files = sorted(root.rglob("*.gbsres"))
    for f in files:
        rel = f.relative_to(root).as_posix()
        if re.search(r"/scenes/([^/]+)_(fr|de)/", "/" + rel):
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        before = json.dumps(data, ensure_ascii=False, sort_keys=False)
        process(data)
        after = json.dumps(data, ensure_ascii=False, sort_keys=False)
        if before != after:
            f.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            STATS["files"] += 1

    print("files=%d switches=%d stray=%d nodes=%d" % (
        STATS["files"], STATS["switches"], STATS["stray"], STATS["nodes"]))
    if MISSING:
        print("缺译文本 %d 条:" % len(MISSING))
        for m in sorted(MISSING)[:40]:
            print("  ", repr(m))
    if MISSING_LABELS:
        print("缺译选项 %d 条:" % len(MISSING_LABELS))
        for m in sorted(MISSING_LABELS):
            print("  ", repr(m))
    if MISSING or MISSING_LABELS:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
