#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补齐缺失中文的语言分支：凡是变量23开关的 true2（var23=3，简体中文）分支里
完全没有中文（无 \\x0C 转义），就把该分支整体替换为英文分支内容作为回退，
避免中文玩家看到空白对白。"""
import json, os, copy

ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "work/src/zeldas-adventure-2.2.0/gbstudio/project",
)
if not os.path.isdir(ROOT):
    ROOT = "/home/user/workspace/10778812749891392801/work/src/zeldas-adventure-2.2.0/gbstudio/project"

fixed = []
files = 0
for dp, _, fn in os.walk(ROOT):
    for f in fn:
        if not f.endswith(".gbsres"):
            continue
        p = os.path.join(dp, f)
        try:
            t = open(p, encoding="utf-8").read()
        except Exception:
            continue
        if '"variable": "23"' not in t:
            continue
        files += 1
        try:
            d = json.loads(t)
        except Exception:
            continue
        changed = False

        def walk(o):
            global changed
            if isinstance(o, dict):
                a = o.get("args") or {}
                if o.get("command") == "EVENT_SWITCH" and str(a.get("variable")) == "23":
                    ch = o.get("children") or {}
                    src, dst = ch.get("false"), ch.get("true2")
                    if isinstance(src, list) and isinstance(dst, list):
                        if "\\x0C" not in json.dumps(dst, ensure_ascii=False):
                            o["children"]["true2"] = copy.deepcopy(src)
                            changed = True
                            fixed.append(p.replace(ROOT, ""))
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(d)
        if changed:
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print("扫描含变量23文件 %d 个；补齐回退分支 %d 处" % (files, len(fixed)))
for x in fixed[:40]:
    print("   ", x)
