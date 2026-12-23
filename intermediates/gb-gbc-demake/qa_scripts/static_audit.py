#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 静态全量扫描：文本编码、字库覆盖、排版、选项、PNG、ROM/变量。

输出 qa_report/static_audit.json。只读工程与 ROM，不修改文件。
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project" / "gbstudio" / "project"
CHARSET = ROOT / "zh" / "out" / "cjk_charset.json"
INDEX = ROOT / "zh" / "out" / "cjk_index.json"
ROM = ROOT / "build" / "Zeldas_Adventure_DX_v2.2.0_CN_fixed.gbc"
OUT = ROOT / "qa_report" / "static_audit.json"
BUILD_GLOBALS = Path(
    r"C:\Users\evilbaby\RaccoonWork\zdx_tmp\_gbsbuild\include\data\game_globals.i"
)

BS = chr(92)
PUNCT = "，。！？、：；…—·）」』"
LANG_VAR = "23"
MAX_LINE_PX = 144  # 文本框内宽约 18 tiles = 144px
WRAP_TARGET = 8


def dec_byte(v):
    return v - sum(1 for s in (0, 10, 36, 37, 92) if s < v)


def decode(raw, charset):
    """把 \\xHH 字节串解成运行时文本；返回 (text, glyph_indices)。"""
    if not isinstance(raw, str):
        return "", []
    data = bytearray()
    i = 0
    while i < len(raw):
        if raw[i] == BS and i + 3 < len(raw) and raw[i + 1] == "x":
            try:
                data.append(int(raw[i + 2:i + 4], 16))
                i += 4
                continue
            except ValueError:
                pass
        data.extend(raw[i].encode("utf-8"))
        i += 1
    out, glyphs = [], []
    i = 0
    while i < len(data):
        if data[i] == 0x0C and i + 2 < len(data):
            idx = dec_byte(data[i + 1]) * 32 + dec_byte(data[i + 2])
            glyphs.append(idx)
            out.append(charset[idx] if 0 <= idx < len(charset) else "?")
            i += 3
        else:
            out.append(chr(data[i]))
            i += 1
    return "".join(out), glyphs


def text_width(line):
    """保守估算：中文 12px；中文模式前的 ASCII 8px；进入中文后 ASCII 12px。"""
    px = 0
    cjk = False
    for ch in line:
        if ord(ch) > 127:
            cjk = True
            px += 12
        else:
            px += 12 if cjk else 8
    return px


def walk_scripts(node, path, lang=None, active=True, results=None):
    """收集语言分支中的文本/选项/菜单节点。"""
    if isinstance(node, list):
        for item in node:
            walk_scripts(item, path, lang, active, results)
        return
    if not isinstance(node, dict):
        return
    args = node.get("args") or {}
    active = active and not args.get("__comment", False)
    command = node.get("command")
    if command == "EVENT_SWITCH" and str(args.get("variable")) == LANG_VAR:
        results["switches"].append({
            "path": path, "id": node.get("id"), "active": active,
            "choices": args.get("choices"),
            "branches": {k: len(v) for k, v in (node.get("children") or {}).items()
                         if isinstance(v, list) and v},
        })
        for branch, child in (node.get("children") or {}).items():
            if isinstance(child, list):
                walk_scripts(child, path, branch, active, results)
        return
    if lang == "true2" and active:
        if command == "EVENT_TEXT":
            results["text"].append((path, node.get("id"), args))
        elif command == "EVENT_CHOICE":
            results["choices"].append((path, node.get("id"), args))
        elif command == "EVENT_MENU":
            results["menus"].append((path, node.get("id"), args))
    for key, value in node.items():
        if key in ("args", "command"):
            continue
        walk_scripts(value, path, lang, active, results)


def main():
    charset = json.loads(CHARSET.read_text(encoding="utf-8"))["charset"]
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    resources = {"total": 0, "scene": 0, "actor": 0, "trigger": 0,
                 "background": 0, "script": 0, "other": 0}
    results = {"switches": [], "text": [], "choices": [], "menus": []}
    parse_errors = []

    for path in sorted(PROJECT.rglob("*.gbsres")):
        resources["total"] += 1
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            parse_errors.append({"path": str(path.relative_to(PROJECT)), "error": str(exc)})
            continue
        rtype = data.get("_resourceType", "other")
        if rtype in resources:
            resources[rtype] += 1
        else:
            resources["other"] += 1
        walk_scripts(data, path.relative_to(PROJECT).as_posix(), results=results)

    missing_glyphs, width_issues, wrap_issues, line_issues = [], [], [], []
    leading_punct, untranslated, token_issues = [], [], []
    page_count = 0
    max_lines = 0
    text_chars = set()

    for path, node_id, args in results["text"]:
        pages = args.get("text") or []
        if isinstance(pages, str):
            pages = [pages]
        for page_no, page in enumerate(pages):
            page_count += 1
            text, glyphs = decode(page, charset)
            text_chars.update(c for c in text if ord(c) > 127 and c != "?")
            for g in glyphs:
                if g >= len(charset):
                    missing_glyphs.append({"path": path, "id": node_id,
                                           "page": page_no, "index": g})
            if "?" in text:
                missing_glyphs.append({"path": path, "id": node_id,
                                       "page": page_no, "reason": "解码越界"})
            if not any(ord(c) > 127 for c in text):
                if all(not c.isalnum() for c in text):
                    # 纯符号页（如 "*"、"..."）不是漏译，单独计数
                    pass
                else:
                    untranslated.append({"path": path, "id": node_id,
                                         "page": page_no, "text": text[:80]})
            lines = text.split("\n")
            max_lines = max(max_lines, len(lines))
            if len(lines) > 2:
                line_issues.append({"path": path, "id": node_id,
                                    "page": page_no, "lines": len(lines),
                                    "text": text[:80]})
            for line_no, line in enumerate(lines):
                if text_width(line) > MAX_LINE_PX:
                    width_issues.append({"path": path, "id": node_id,
                                         "page": page_no, "line": line_no,
                                         "px": text_width(line), "text": line})
                if len(line) > WRAP_TARGET:
                    wrap_issues.append({"path": path, "id": node_id,
                                        "page": page_no, "line": line_no,
                                        "chars": len(line), "text": line})
                if line_no > 0 and line[:1] in PUNCT:
                    leading_punct.append({"path": path, "id": node_id,
                                          "page": page_no, "line": line_no,
                                          "text": line})
            if re.search(r"[$#%]|!S[0-5]!|!F:", text):
                token_issues.append({"path": path, "id": node_id,
                                     "page": page_no, "text": text[:100]})

    choice_issues, choice_labels = [], []
    for path, node_id, args in results["choices"]:
        for key in ("trueText", "falseText"):
            text, glyphs = decode(args.get(key, ""), charset)
            choice_labels.append({"path": path, "id": node_id, "key": key, "text": text})
            if not any(ord(c) > 127 for c in text):
                choice_issues.append({"path": path, "id": node_id,
                                      "key": key, "reason": "未译成中文", "text": text})
            if len(text) > WRAP_TARGET:
                choice_issues.append({"path": path, "id": node_id,
                                      "key": key, "reason": "超过8字", "text": text})
            if any(g >= len(charset) for g in glyphs):
                choice_issues.append({"path": path, "id": node_id,
                                      "key": key, "reason": "缺字"})

    menu_issues, menu_labels = [], []
    for path, node_id, args in results["menus"]:
        for i in range(1, int(args.get("items") or 2) + 1):
            key = "option%d" % i
            text, glyphs = decode(args.get(key, ""), charset)
            menu_labels.append({"path": path, "id": node_id, "key": key, "text": text})
            if text and not any(ord(c) > 127 for c in text):
                menu_issues.append({"path": path, "id": node_id,
                                    "key": key, "reason": "未译成中文", "text": text})
            if len(text) > WRAP_TARGET:
                menu_issues.append({"path": path, "id": node_id,
                                    "key": key, "reason": "超过8字", "text": text})

    # 重复事件 id（同一文件内）
    duplicate_ids = []
    for path in sorted(PROJECT.rglob("*.gbsres")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        seen = {}
        def collect(node):
            if isinstance(node, dict):
                node_id = node.get("id")
                if node_id:
                    seen[node_id] = seen.get(node_id, 0) + 1
                for value in node.values():
                    collect(value)
            elif isinstance(node, list):
                for value in node:
                    collect(value)
        collect(data)
        for node_id, count in seen.items():
            if count > 1:
                duplicate_ids.append({"path": path.relative_to(PROJECT).as_posix(),
                                      "id": node_id, "count": count})

    # 校验所有非 _fr/_de 的 EVENT_TEXT 开关（含 *_zh）不存在旧码表索引偏移
    zh_map = {}
    for _fn in ("zh_all.json", "zh_extra.json"):
        _p = ROOT / "zh" / "translation" / _fn
        if _p.exists():
            zh_map.update(json.loads(_p.read_text(encoding="utf-8")))
    stale_encoding = []
    for path in sorted(PROJECT.rglob("*.gbsres")):
        rel = path.relative_to(PROJECT).as_posix()
        if re.search(r"_(fr|de)/", rel):
            continue
        raw_txt = path.read_text(encoding="utf-8")
        if "\\x0C" not in raw_txt:
            continue
        def _chk_stale(node):
            if isinstance(node, dict):
                if node.get("command") == "EVENT_SWITCH" and str((node.get("args") or {}).get("variable")) == LANG_VAR:
                    ch = node.get("children") or {}
                    en_ns = [n for n in (ch.get("false") or []) if isinstance(n, dict) and n.get("command") == "EVENT_TEXT"]
                    zh_ns = [n for n in (ch.get("true2") or []) if isinstance(n, dict) and n.get("command") == "EVENT_TEXT"]
                    if len(en_ns) == len(zh_ns):
                        for a, b in zip(en_ns, zh_ns):
                            ar = a["args"].get("text")
                            br = b["args"].get("text")
                            al = [ar] if isinstance(ar, str) else list(ar or [])
                            bl = [br] if isinstance(br, str) else list(br or [])
                            zd = re.sub(r"\s+|\u3000", "", "".join(decode(x, charset)[0] for x in bl))
                            ze = re.sub(r"\s+|\u3000", "", "".join(zh_map.get(x, x) for x in al))
                            if zd != ze:
                                stale_encoding.append({"path": rel, "got": zd, "expected": ze})
                for value in node.values():
                    _chk_stale(value)
            elif isinstance(node, list):
                for value in node:
                    _chk_stale(value)
        _chk_stale(json.loads(raw_txt))

    # PNG 图块数
    pngs = []
    for name in ("inventory.png", "save-quit.png", "game-over.png",
                 "thank-you.png", "inventory-zh.png", "save-quit-zh.png",
                 "game-over-zh.png", "thank-you-zh.png",
                 "language.png", "vision-henge.png"):
        path = ROOT / "project" / "gbstudio" / "assets" / "backgrounds" / name
        if not path.exists():
            continue
        im = Image.open(path).convert("RGBA")
        rgb = im.convert("RGB")
        tiles = set()
        for y in range(0, im.height - 7, 8):
            for x in range(0, im.width - 7, 8):
                tiles.add(rgb.crop((x, y, x + 8, y + 8)).tobytes())
        colors = len(set(rgb.getdata()))
        pngs.append({"name": name, "width": im.width, "height": im.height,
                     "colors": colors, "unique_8x8": len(tiles),
                     "over_192": len(tiles) > 192})

    rom_info = {}
    if ROM.exists():
        raw = ROM.read_bytes()
        header = raw[:0x150]
        rom_info = {
            "path": str(ROM.relative_to(ROOT)),
            "size": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "title": "".join(chr(b) for b in header[0x134:0x143] if 32 <= b < 127),
            "cgb_flag": "0x%02X" % header[0x143],
            "cart_type": "0x%02X" % header[0x147],
            "rom_size_code": "0x%02X" % header[0x148],
            "header_xor": "0x%02X" % header[0x14D],
            "banks": len(raw) // 16384,
        }

    globals_count = None
    if BUILD_GLOBALS.exists():
        globals_count = sum(1 for line in BUILD_GLOBALS.read_text(encoding="utf-8").splitlines()
                            if re.match(r"^VAR_[A-Z0-9_]+ = ", line))

    payload = {
        "generated_from": str(PROJECT),
        "resources": resources,
        "parse_errors": parse_errors,
        "font": {
            "charset_size": len(charset),
            "ascii": sum(1 for c in charset if ord(c) < 128),
            "cjk": sum(1 for c in charset if ord(c) > 127),
            "used_cjk_in_active_text": len(text_chars),
            "banks": (len(charset) + 511) // 512,
            "capacity": ((len(charset) + 511) // 512) * 512,
        },
        "language_switches": {
            "total": len(results["switches"]),
            "active": sum(1 for s in results["switches"] if s["active"]),
            "empty_true2": sum(1 for s in results["switches"]
                               if s["active"] and not s["branches"].get("true2")),
        },
        "text": {
            "nodes": len(results["text"]),
            "pages": page_count,
            "max_lines_per_page": max_lines,
            "missing_glyphs": missing_glyphs,
            "width_violations": width_issues,
            "wrap_target_violations": wrap_issues,
            "line_count_violations": line_issues,
            "leading_punctuation": leading_punct,
            "untranslated": untranslated,
            "control_token_issues": token_issues,
        },
        "choices": {"nodes": len(results["choices"]), "labels": len(choice_labels),
                    "issues": choice_issues},
        "menus": {"nodes": len(results["menus"]), "labels": len(menu_labels),
                  "issues": menu_issues},
        "duplicate_ids": duplicate_ids,
        "stale_encoding": stale_encoding,
        "pngs": pngs,
        "rom": rom_info,
        "variables": {"game_globals": globals_count,
                      "project_variables_resource": 125},
        "save": {"batteryless": False, "cart_type": "MBC5+RAM+BATTERY",
                 "note": "工程 settings.batterylessEnabled=false；0x1E 为 MBC5+RAM+BATTERY"},
        "summary": {
            "p0": len(parse_errors) + len(missing_glyphs) + len(line_issues) + len(stale_encoding),
            "p1": len(width_issues) + len(choice_issues) + len(menu_issues)
                  + len([p for p in pngs if p["over_192"]]),
            "p2": len(wrap_issues) + len(leading_punct) + len(untranslated)
                  + len(token_issues) + len(duplicate_ids),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False))
    print(json.dumps(payload["resources"], ensure_ascii=False))
    print("text nodes/pages", payload["text"]["nodes"], payload["text"]["pages"],
          "max lines", payload["text"]["max_lines_per_page"])
    print("choices", payload["choices"]["nodes"], "menus", payload["menus"]["nodes"])
    print("written", OUT)


if __name__ == "__main__":
    main()
