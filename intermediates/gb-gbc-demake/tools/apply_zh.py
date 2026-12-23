#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把简体中文接入 GB Studio 工程（Zelda's Adventure DX）。

工程语言机制：变量 23（0=英 / 1=法 / 2=德）。本脚本：
 1) 给每个"变量 23"的语言开关追加第 3 个 case（value2=3 → children.true2），
    其内容由英文分支（children.false）生成：文本换成中文，其它指令（含场景切换）原样复制；
 2) 对开关"外"的孤立文本节点（道具名、存盘提示等），就地包一层变量 23 的小开关，
    英/法/德分支保持原样，中文分支（true2）用中文文本 —— 从而使英文场景的中文玩家也能看到中文；
 3) 法/德语言副本场景（inventory_fr/de、save_options_fr/de、game_over_*、thank_you_*）一律不动。

用法: python3 apply_zh.py <工程目录> [--dry-run]
"""
import json, os, sys, glob, re, uuid

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "translation")
ZH = {}
for name in ("zh_all.json", "zh_extra.json"):
    p = os.path.join(SRC, name)
    if os.path.exists(p):
        ZH.update(json.load(open(p, encoding="utf-8")))
IDX = json.load(open(os.path.join(BASE, "out", "cjk_index.json"), encoding="utf-8"))

MISSING = set()
LANG_VAR = "23"
ZH_VALUE = 3
LINE_CHARS = 8
LINE_CHARS_AVATAR = 7
PAGE_LINES = 2
PUNCT = "，。！？、：；…—·）」』"
ESCAPE = r"\x0C"
SKIP = (0, 10, 36, 37, 92)

DEFAULTS = {
    "__section": "text", "avatarId": "", "minHeight": 4, "maxHeight": 7, "textX": 1,
    "textY": 1, "textHeight": 5, "position": "bottom", "clearPrevious": True,
    "showFrame": "true", "speedIn": -1, "speedOut": -1, "closeWhen": "key",
    "closeButton": "a", "closeDelayTime": 0.5, "closeDelayFrames": 30,
}


def enc_byte(v):
    """把 0..63 的值映射为一个"安全字节"，避开 SKIP 中的 5 个字节。
    与引擎 ui.c 中 case 0x0c 的解码（依次 if (b>92)--, >37, >36, >10, >0）严格互逆。"""
    b = v
    for s in sorted(SKIP):
        if s <= b:
            b += 1
    return b


def esc_pages(pages):
    """把一页文本编码为 GB Studio 文本转义序列。

    关键约束（见 shared/lib/compiler/lexText.ts 与 shared/lib/helpers/fonts.ts）：
      * 编译期 lexText 会把 `\\ooo`（八进制）识别为控制码，把 `%d$`、`$..$`、`!..!`
        等识别为令牌；运行期引擎用单字节控制码。故除换行外，所有字符一律写成
        `\\xHH` 十六进制转义 —— lexText 不识别 `\\x`，会整体当普通文本，再由
        encodeString 还原成字节，既避开令牌又避开八进制 gotoxy 误判。
      * encodeString 的 `\\x([0-9A-Fa-f]+)` 是贪婪匹配，若 `\\xHH` 后紧跟十六进制
        字符（0-9 a-f A-F）会被吞并。这里把前后字符全部转义为 `\\xHH`，使每个转义
        序列后面只可能是 `\\x` 或真实换行，彻底规避。
      * 换行必须保留为真实 '\\n'，否则 textNumLines 数不到行数，对话框高度会算错。
      * 汉字编码为 ESC(0x0C) + 两个安全字节，共 3 字节，对应索引 i：
        i>>5 与 i&31 各经 enc_byte 映射。"""
    out = []
    for page in pages:
        s = []
        for ch in page:
            if ch == "\n":
                s.append("\n")
                continue
            code = ord(ch)
            if code < 128:
                s.append("\\x%02X" % code)
                continue
            if ch not in IDX:
                raise SystemExit("字库缺少字符: %r" % ch)
            i = IDX[ch]
            s.append("\\x0C\\x%02X\\x%02X" % (enc_byte(i >> 5), enc_byte(i & 31)))
        out.append("".join(s))
    return out


def wrap(zh, width):
    raw = zh.split("\n")
    chars, brk = [], set()
    for i, line in enumerate(raw):
        for ch in line:
            chars.append(ch)
        if i != len(raw) - 1 and chars:
            brk.add(len(chars) - 1)
    for i, ch in enumerate(chars):
        if ch in PUNCT:
            brk.add(i)
    lines, start = [], 0
    while start < len(chars):
        end = start + width
        if end >= len(chars):
            lines.append("".join(chars[start:]))
            break
        cut = None
        low = start + max(1, int(width * 0.55))
        for j in range(end, low - 1, -1):
            if (j - 1) in brk:
                cut = j
                break
        if cut is None:
            cut = end
        lines.append("".join(chars[start:cut]))
        start = cut
    return ["\n".join(lines[i:i + PAGE_LINES]) for i in range(0, len(lines), PAGE_LINES)]


def zh_text_node(en_node):
    """由英文文本节点生成中文文本节点。"""
    args = dict(DEFAULTS)
    args.update(en_node.get("args") or {})
    en_pages = [p for p in (args.get("text") or [])]
    if any(ord(c) >= 127 for c in "".join(en_pages)):
        node = json.loads(json.dumps(en_node, ensure_ascii=False))
        node["id"] = str(uuid.uuid4())
        return node
    avatar = bool(args.get("avatarId"))
    width = LINE_CHARS_AVATAR if avatar else LINE_CHARS
    cn_pages = []
    for p in en_pages:
        zh = ZH.get(p)
        if zh is None:
            MISSING.add(p)
            node = json.loads(json.dumps(en_node, ensure_ascii=False))
            node["id"] = str(uuid.uuid4())
            return node
        cn_pages.extend(wrap(zh, width))
    single = len(en_pages) == 1 and "\n" not in en_pages[0] and (args.get("textHeight") or 5) <= 5 and not avatar
    if not single:
        args["minHeight"] = 6
        args["maxHeight"] = 7
        args["textHeight"] = 4
        args["textY"] = 1
        args["textX"] = 1
    args["text"] = esc_pages(cn_pages)
    node = {"command": "EVENT_TEXT", "args": args, "id": str(uuid.uuid4())}
    return node


def zh_branch(en_branch):
    """递归地把英文分支转换为中文分支。"""
    out = []
    for n in en_branch:
        if not isinstance(n, dict):
            out.append(n)
            continue
        cmd = n.get("command")
        if cmd == "EVENT_TEXT":
            out.append(zh_text_node(n))
            continue
        if cmd == "EVENT_SWITCH":
            node = json.loads(json.dumps(n))
            ch = node.get("children") or {}
            if str((node.get("args") or {}).get("variable")) == LANG_VAR:
                node = patch_switch(node)
                out.append(node)
                continue
            for k in list(ch.keys()):
                if isinstance(ch[k], list):
                    ch[k] = zh_branch(ch[k])
            out.append(node)
            continue
        # 其它指令原样复制（含场景切换），但若内部还有语言开关需要一并处理
        node = json.loads(json.dumps(n))
        if _has_lang_switch(n):
            out.append(_rebuild(node))
        else:
            out.append(node)
    return out


def _has_lang_switch(n):
    if isinstance(n, dict):
        if n.get("command") == "EVENT_SWITCH" and str((n.get("args") or {}).get("variable")) == LANG_VAR:
            return True
        return any(_has_lang_switch(v) for k, v in n.items() if k != "children") or \
            any(_has_lang_switch(v) for v in (n.get("children") or {}).values())
    if isinstance(n, list):
        return any(_has_lang_switch(v) for v in n)
    return False


def _rebuild(node):
    if isinstance(node, dict):
        node = {k: _rebuild(v) for k, v in node.items()}
        if node.get("command") == "EVENT_SWITCH" and \
                str((node.get("args") or {}).get("variable")) == LANG_VAR:
            return patch_switch(node)
    elif isinstance(node, list):
        node = [_rebuild(v) for v in node]
    return node


def patch_switch(sw):
    """给语言开关补上第 3 个 case（中文）。"""
    ch = sw.get("children") or {}
    args = sw.get("args") or {}
    if str(args.get("variable")) != LANG_VAR:
        return sw
    if isinstance(ch.get("true2"), list) and ch["true2"]:
        return sw
    en = ch.get("false")
    zh_nodes = zh_branch(en) if isinstance(en, list) else []
    args["choices"] = 3
    args["value2"] = ZH_VALUE
    args.setdefault("__collapseCase2", False)
    ch["true2"] = zh_nodes
    sw["args"] = args
    sw["children"] = ch
    return sw


def mini_switch(node):
    """把孤立文本节点包一层语言开关。"""
    ch = {
        "false": [node],
        "true0": [json.loads(json.dumps(node, ensure_ascii=False))],
        "true1": [json.loads(json.dumps(node, ensure_ascii=False))],
        "true2": [zh_text_node(node)],
    }
    ch["true0"][0]["id"] = str(uuid.uuid4())
    ch["true1"][0]["id"] = str(uuid.uuid4())
    args = {"variable": LANG_VAR, "choices": 3, "value0": 1, "value1": 2, "value2": ZH_VALUE,
            "__collapseCase0": False, "__collapseCase1": False, "__collapseCase2": False,
            "__collapseElse": False, "__collapse": False}
    return {"command": "EVENT_SWITCH", "args": args, "children": ch, "id": str(uuid.uuid4())}


def process(tree, stats, in_switch=False):
    """遍历并就地改造：语言开关补真二分支；开关外文本包小开关。"""
    if isinstance(tree, list):
        for i, v in enumerate(tree):
            if isinstance(v, dict) and v.get("command") == "EVENT_SWITCH" and \
                    str((v.get("args") or {}).get("variable")) == LANG_VAR:
                before = json.dumps(v.get("children", {}).get("true2"), ensure_ascii=False)
                v = patch_switch(v)
                if json.dumps(v.get("children", {}).get("true2"), ensure_ascii=False) != before:
                    stats["switches"] += 1
                tree[i] = v
                for k, br in (v.get("children") or {}).items():
                    if isinstance(br, list):
                        process(br, stats, True)
                continue
            if isinstance(v, dict) and v.get("command") == "EVENT_TEXT" and not in_switch:
                if (v.get("args") or {}).get("text"):
                    tree[i] = mini_switch(v)
                    stats["stray"] += 1
                    continue
            process(tree[i], stats, in_switch)
    elif isinstance(tree, dict):
        for k, v in tree.items():
            if k == "children":
                continue
            process(v, stats, in_switch)
        if isinstance(tree.get("children"), dict):
            for k, v in (tree.get("children") or {}).items():
                process(v, stats, in_switch or str((tree.get("args") or {}).get("variable")) == LANG_VAR)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    dry = "--dry-run" in sys.argv
    files = sorted(glob.glob(os.path.join(root, "**", "*.gbsres"), recursive=True))
    stat = {"files": 0, "switches": 0, "stray": 0}
    for f in files:
        rel = f.replace(root, "")
        m = re.search(r"/(scenes|scripts)/([^/]+)/", rel)
        if m and m.group(2).endswith(("_fr", "_de")):
            continue          # 法/德语言副本场景一律不动
        try:
            data = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        before = json.dumps(data, ensure_ascii=False)
        process(data, stat)
        after = json.dumps(data, ensure_ascii=False)
        if before == after:
            continue
        stat["files"] += 1
        if not dry:
            json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("已改造文件 %d 个；语言开关补中文分支 %d 处；孤立文本包语言开关 %d 处 %s" %
          (stat["files"], stat["switches"], stat["stray"], "(dry-run)" if dry else ""))
    if MISSING:
        print("缺译文本 %d 条:" % len(MISSING))
        for m in sorted(MISSING)[:40]:
            print("   ", repr(m))


if __name__ == "__main__":
    main()
