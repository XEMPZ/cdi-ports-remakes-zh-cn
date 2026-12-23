#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""菜单界面简体中文化：重绘 4 张静态菜单背景图（存档/退出、Game Over、Thank You、道具栏），
并把标题画面「无存档」运行时提示改成中文。

用法：
  python3 zh/tools/localize_menus.py check   # 只校验编码器与字库
  python3 zh/tools/localize_menus.py apply   # 实际改写（先备份到 bak_menu/）
"""
import json, os, sys, shutil

BASE = "/home/user/workspace/10778812749891392801"
ZH = os.path.join(BASE, "zh")
GBS = os.path.join(BASE, "work/src/zeldas-adventure-2.2.0/gbstudio")
BG = os.path.join(GBS, "assets/backgrounds")
BAK = os.path.join(BASE, "zh/bak_menu")
FONT = os.path.join(BASE, "unpack/game/汉化常用字体及说明",
                    "fusion-pixel-12px-monospaced-zh_hans.ttf")
SCENE_TITLE = os.path.join(GBS, "project/scenes/title/scene.gbsres")

IDX = json.load(open(os.path.join(ZH, "out/cjk_index.json"), encoding="utf-8"))
SKIP = (0, 10, 36, 37, 92)


def enc_byte(v):
    b = v
    for s in sorted(SKIP):
        if s <= b:
            b += 1
    return b


def dec_byte(e):
    for v in range(0, 64):
        if enc_byte(v) == e:
            return v
    raise ValueError("无法反解 %d" % e)


def esc_char(ch):
    """与 apply_zh.py 的编码一致"""
    code = ord(ch)
    if code < 128:
        return "\\x%02X" % code
    if ch not in IDX:
        raise KeyError("字库缺少：%s" % ch)
    i = IDX[ch]
    return "\\x0C" + "\\x%02X" % enc_byte(i >> 5) + "\\x%02X" % enc_byte(i & 31)


def esc_text(s):
    return "".join(esc_char(c) if c != "\n" else "\n" for c in s)


# ---------- 校验编码器 ----------
def check_encoder():
    """用工程里已有的中文串反推：inventory 场景 'Wand' 中文分支 '\\x0C\\x28\\x01\\x0C\\x16\\x02'"""
    tr = {}
    for n in ("zh_all.json", "zh_extra.json"):
        p = os.path.join(ZH, "translation", n)
        if os.path.exists(p):
            tr.update(json.load(open(p, encoding="utf-8")))
    sample_cn = tr.get("Wand")
    raw = "\\x0C\\x28\\x01\\x0C\\x16\\x02"
    # 反解 raw → 字形索引
    toks = raw.split("\\x")
    idxs = []
    i = 1
    while i < len(toks):
        b = int(toks[i], 16)
        if b == 0x0C:
            b1 = int(toks[i + 1], 16)
            b2 = int(toks[i + 2], 16)
            idxs.append((dec_byte(b1) << 5) | dec_byte(b2))
            i += 3
        else:
            i += 1
    back = []
    for k in idxs:
        # cjk_index.json 是 字符->索引，反查
        for ch, v in IDX.items():
            if v == k:
                back.append(ch)
                break
    print("工程内样例中文 = '%s' ; 译文表 Wand = '%s'" % ("".join(back), sample_cn))
    ok = "".join(back) == sample_cn
    print("编码器一致性：%s" % ("通过" if ok else "不一致（需人工核对）"))
    return ok


# ---------- 绘制 12x12 字形 ----------
def render_rows(char):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, 12)
    im = Image.new("L", (12, 12), 0)
    d = ImageDraw.Draw(im)
    ox = 3 if ord(char) < 127 else 0
    d.text((ox, 0), char, fill=255, font=f)
    return [[1 if im.getpixel((x, y)) > 96 else 0 for x in range(12)] for y in range(12)]


def paint_job(name, jobs):
    """jobs: [(y0,y1,x0,x1, 文本 or None)]  —— 清空该矩形并把文本水平居中绘制"""
    from PIL import Image
    import numpy as np
    path = os.path.join(BG, name)
    im0 = Image.open(path).convert("RGBA")
    a0 = np.array(im0)
    grey = a0[:, :, 0].astype(np.int32)
    rgbmap = {}
    for v in set(grey.flatten().tolist()):
        sel = (grey == v)
        rgbmap[int(v)] = tuple(a0[sel][0][:3])
    ink = 0 if rgbmap.get(0) is not None else min(rgbmap)
    plate = max(rgbmap)          # 代表底板（最亮）
    work = grey.copy()
    print("== %s  (底板灰度 %d / 字墨灰度 %d)" % (name, plate, ink))
    for (y0, y1, x0, x1, text) in jobs:
        work[y0:y1 + 1, x0:x1 + 1] = plate
        if text:
            n = len(text)
            xs = int(round((x0 + x1 + 1) / 2 - n * 6))
            ys = y0 + max(0, (y1 - y0 + 1 - 12) // 2)
            for k, ch in enumerate(text):
                rows = render_rows(ch)
                gx = xs + k * 12
                for r in range(12):
                    for c in range(12):
                        if rows[r][c]:
                            yy, xx = ys + r, gx + c
                            if 0 <= yy < work.shape[0] and 0 <= xx < work.shape[1]:
                                work[yy, xx] = ink
            print("   写入 '%s' @x=%d y=%d" % (text, xs, ys))
    # 回写 RGBA
    out = np.zeros(work.shape + (3,), dtype=np.uint8)
    for gv, rgb in rgbmap.items():
        sel = (work == gv)
        for c in range(3):
            out[sel, c] = rgb[c]
    im2 = Image.fromarray(out, "RGB").convert("RGBA")
    os.makedirs(BAK, exist_ok=True)
    if not os.path.exists(os.path.join(BAK, name)):
        shutil.copy2(path, os.path.join(BAK, name))
    im2.save(path)
    uniq = len({work[y:y + 8, x:x + 8].tobytes()
                for y in range(0, work.shape[0], 8)
                for x in range(0, work.shape[1], 8)})
    print("   唯一 8x8 图块 %d 个（GB Studio 上限约 192）" % uniq)


MENU_JOBS = {
    "save-quit.png": [
        (46, 58, 38, 120, "保存并继续"),
        (62, 74, 38, 104, "保存并退出"),
        (79, 97, 34, 127, "继续（不保存）"),
    ],
    "game-over.png": [
        (38, 60, 36, 124, "游戏结束"),
    ],
    "thank-you.png": [
        (40, 79, 37, 122, "感谢"),
        (80, 103, 45, 106, "游玩"),
    ],
    "inventory.png": [
        (5, 17, 5, 151, "武器"),
        (30, 50, 11, 149, "宝物"),
        (75, 89, 27, 107, "地图 保存"),
        (109, 121, 27, 91, "任务状态"),
    ],
}


def apply_menus():
    for name, jobs in MENU_JOBS.items():
        paint_job(name, jobs)


def fix_title_text():
    d = json.load(open(SCENE_TITLE, encoding="utf-8"))
    hits = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("command") == "EVENT_TEXT":
                t = o.get("args", {}).get("text")
                if t and "No Save Data" in (t if isinstance(t, str) else "".join(map(str, t))):
                    hits.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    print("标题场景含 'No Save Data' 的文字事件 %d 处" % len(hits))
    # 最后一处是 true2（中文分支）
    target = hits[-1]
    new = esc_text("未找到存档数据")
    target["args"]["text"] = new
    if not os.path.exists(os.path.join(BAK, "title_scene.gbsres")):
        shutil.copy2(SCENE_TITLE, os.path.join(BAK, "title_scene.gbsres"))
    json.dump(d, open(SCENE_TITLE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("已改写为：%s" % new)


if __name__ == "__main__":
    act = sys.argv[1] if len(sys.argv) > 1 else "check"
    if act == "check":
        check_encoder()
    elif act == "apply":
        check_encoder()
        apply_menus()
        fix_title_text()
        print("菜单汉化完成")
    else:
        sys.exit("未知动作 %s" % act)
