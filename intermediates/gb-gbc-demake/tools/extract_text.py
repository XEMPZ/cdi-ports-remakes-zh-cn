# -*- coding: utf-8 -*-
"""提取 GB Studio 工程内所有 EVENT_TEXT 文本"""
import json, os, glob, re, collections, sys

ROOT = "/home/user/workspace/10778812749891392801/work/src/zeldas-adventure-2.2.0/gbstudio"

def walk(node, out):
    if isinstance(node, dict):
        if node.get("command") == "EVENT_TEXT":
            t = node.get("args", {}).get("text", "")
            vals = t if isinstance(t, list) else [t]
            for v in vals:
                if isinstance(v, str) and v.strip():
                    out.append(("", v))
        for v in node.values():
            walk(v, out)
    elif isinstance(node, list):
        for v in node:
            walk(v, out)

def main():
    alltexts = []
    files = glob.glob(os.path.join(ROOT, "project", "scenes", "**", "*.gbsres"), recursive=True)
    for f in files:
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception as e:
            print("SKIP", f, e, file=sys.stderr); continue
        tmp = []
        walk(d, tmp)
        for path, v in tmp:
            alltexts.append((os.path.relpath(f, ROOT), v))
    # also custom events / any other resources with EVENT_TEXT
    print("文本事件总数:", len(alltexts))
    uniq = sorted(set(v for _, v in alltexts))
    print("唯一文本数:", len(uniq))
    total_chars = sum(len(v) for v in uniq)
    print("唯一文本总字符数:", total_chars)
    chars = collections.Counter()
    for v in uniq:
        for ch in v:
            chars[ch] += 1
    non_ascii = [c for c in chars if ord(c) > 126]
    print("非 ASCII 字符数:", len(non_ascii), "样例:", "".join(non_ascii[:80]))
    json.dump({"count": len(alltexts), "unique": uniq}, open("/home/user/workspace/10778812749891392801/zh/out/text_raw.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    # save all occurrences (file + text)
    json.dump(alltexts, open("/home/user/workspace/10778812749891392801/zh/out/text_occurrences.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    print("已写出 text_raw.json / text_occurrences.json")

main()
