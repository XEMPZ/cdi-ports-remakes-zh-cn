# -*- coding: utf-8 -*-
"""合并 4 个翻译分表，并把结果与原英文文本集合做对照校验。"""
import json, importlib.util, os, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EN = os.path.join(BASE, "out", "en_unique.json")
TR = os.path.join(BASE, "translation")

def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

merged = {}
per_file = {}
for i in (1, 2, 3, 4):
    p = os.path.join(TR, "zh_part%d.py" % i)
    mod = load_mod(p, "zh_part%d" % i)
    d = None
    for k, v in vars(mod).items():
        if not k.startswith("_") and isinstance(v, dict):
            d = v
            break
    assert d is not None, "no dict in %s" % p
    per_file[i] = len(d)
    dup = 0
    for k, v in d.items():
        if k in merged and merged[k] != v:
            print("!! 冲突键（不同译文）: %r" % k)
        merged[k] = v

en = json.load(open(EN, encoding="utf-8"))

invalid = [k for k in merged if k not in en]
missing = [k for k in en if k not in merged]

print("各分表条数:", per_file, "合并后唯一键:", len(merged))
print("原文总数:", len(en))
print("无效键(不在原文中):", len(invalid))
for k in invalid[:40]:
    print("   INV:", repr(k))
print("未覆盖原文:", len(missing))
for k in missing[:60]:
    print("   MISS:", repr(k))

# 长度检查：单行不超过 9 个汉字
too_long = []
for k, v in merged.items():
    for ln in v.split("\n"):
        # 仅统计非 ASCII/非空格字符
        cn = sum(1 for ch in ln if ord(ch) > 0x2000)
        if cn > 9:
            too_long.append((k, ln, cn))
print("超长行(>9 汉字宽):", len(too_long))
for k, ln, cn in too_long[:20]:
    print("   LONG(%d): %s" % (cn, ln))

out = os.path.join(TR, "zh_all.json")
json.dump(merged, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写出:", out)

cov = len(merged) / float(len(en)) if en else 0
print("覆盖率: %.1f%%" % (cov * 100))
