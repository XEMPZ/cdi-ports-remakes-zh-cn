#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 12x12 中文渲染器补丁打进 GB Studio 引擎模板（appData/src/gb）。

用法: python3 patch_engine.py [引擎目录]
默认引擎目录: /tmp/gbs/appData/src/gb
可重复执行（已打过则跳过）。
"""
import os, shutil, sys, glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/gbs/appData/src/gb"

FONT_DIR = os.path.join(BASE, "out")
UI_C = os.path.join(ENGINE, "src", "core", "ui.c")
UI_H = os.path.join(ENGINE, "include", "ui.h")

CJK_BLOCK = r'''
// ==================== 12x12 中文(CJK)文本渲染 ====================
// 字库放在独立 ROM Bank，显示时按需把 12x12 点阵光栅化进对话窗口的瓦片缓冲。
// 每字 12x12 像素、横向推进 12 像素、纵向占两个瓦片行。

/* ui_set_tile 定义在本文件靠后位置，此处前向声明供 CJK 渲染器调用 */
void ui_set_tile(UBYTE * addr, UBYTE tile, UBYTE bank);

static UBYTE cjk_mode;       // 1 = 当前页走中文渲染
static UBYTE cjk_ofs;        // 缓冲瓦片已占用像素列数 (0..7)
static UBYTE cjk_next;       // 下一组可用瓦片号
static UBYTE cjk_fill;       // 背景填充字节
static UBYTE * cjk_top_ptr;  // 上排瓦片在窗口图块表中的地址
static UBYTE cjk_bot[16];    // 下排瓦片缓冲

static const UBYTE * cjk_glyph_ptr(UWORD index, UBYTE * bank_out) {
    UBYTE b = (UBYTE)(index >> 9);
    UWORD off = (UWORD)((index & 511u) << 5);
    if (b == 0u) { *bank_out = BANK(cjk_glyphs_0); return cjk_glyphs_0 + off; }
    if (b == 1u) { *bank_out = BANK(cjk_glyphs_1); return cjk_glyphs_1 + off; }
    *bank_out = BANK(cjk_glyphs_2);
    return cjk_glyphs_2 + off;
}

static void cjk_flush_pair(void) {
    UBYTE t = cjk_next;
#ifdef CGB
    VBK_REG = 0;
#endif
    set_bkg_data(t, 1, vwf_tile_data);
    ui_set_tile(cjk_top_ptr, t, 0);
    set_bkg_data(t + 1, 1, cjk_bot);
    ui_set_tile(cjk_top_ptr + 32, t + 1, 0);
    cjk_next = (UBYTE)(t + 2);
    if (!cjk_next) cjk_next = TEXT_BUFFER_START;
    cjk_top_ptr++;
    cjk_ofs = 0;
    memset(vwf_tile_data, cjk_fill, 16);
    memset(cjk_bot, cjk_fill, 16);
}

static void cjk_place(UWORD index, UBYTE k0, UBYTE k1, UBYTE pos0) {
    UBYTE bank;
    const UBYTE * g = cjk_glyph_ptr(index, &bank);
    UBYTE r, k;
    for (r = 0; r < 12u; r++) {
        UBYTE hi = ReadBankedUBYTE(g + (r << 1), bank);
        UBYTE lo = ReadBankedUBYTE(g + (r << 1) + 1u, bank);
        UWORD v = ((UWORD)hi << 4) | (UWORD)(lo >> 4);
        UBYTE * buf = (r < 8u) ? (vwf_tile_data + (r << 1)) : (cjk_bot + ((r - 8u) << 1));
        for (k = k0; k < k1; k++) {
            UBYTE m = (UBYTE)(1u << (7u - (UBYTE)(pos0 + k - k0)));
            UBYTE on = (UBYTE)((v >> (11u - k)) & 1u);
            if (cjk_fill) on ^= 1u;
            if (on) *buf |= m; else *buf &= (UBYTE)(~m);
        }
    }
}

static void cjk_render(UWORD index) {
    UBYTE k1 = (UBYTE)(8u - cjk_ofs);
    cjk_place(index, 0u, k1, cjk_ofs);
    cjk_flush_pair();
    cjk_place(index, k1, 12u, 0u);
    cjk_ofs = (UBYTE)(12u - k1);
    if (cjk_ofs >= 8u) cjk_flush_pair();
}

static void cjk_enter(void) {
    cjk_mode = 1u;
    cjk_ofs = 0u;
    cjk_next = ui_current_tile;
    cjk_fill = (text_bkg_fill) ? 0xFFu : 0x00u;
    memset(vwf_tile_data, cjk_fill, 16);
    memset(cjk_bot, cjk_fill, 16);
    cjk_top_ptr = ui_dest_ptr;
}

static void cjk_newline(void) {
    if (cjk_ofs) cjk_flush_pair();
    ui_dest_ptr = ui_dest_base += 64u;
    cjk_top_ptr = ui_dest_ptr;
}

static void cjk_end(void) {
    if (cjk_ofs) cjk_flush_pair();
    cjk_mode = 0u;
}

void ui_init(void) BANKED {'''

REPL = [
    # 1) 插入渲染器主体
    ("void ui_init(void) BANKED {", CJK_BLOCK),
    # 2) 0x00 文本结束：退出中文模式
    ("""                text_draw_speed = current_text_draw_speed;
                return FALSE;""",
     """                text_draw_speed = current_text_draw_speed;
                cjk_end();
                return FALSE;"""),
    # 3) 新增 0x0C 转义：取 2 字节字模序号，按 12x12 绘制
    ("""            case 0x09:
                break;""",
     """            case 0x09:
                break;
            case 0x0c: {
                // CJK 字模：ESC + 高位字节 + 低位字节（编码时跳过了 0/10/36/37/92 五个字节）
                UBYTE b1 = *(++ui_text_ptr);
                UBYTE b2 = *(++ui_text_ptr);
                if (b1 > 92u) b1--;
                if (b1 > 37u) b1--;
                if (b1 > 36u) b1--;
                if (b1 > 10u) b1--;
                if (b1 > 0u) b1--;
                if (b2 > 92u) b2--;
                if (b2 > 37u) b2--;
                if (b2 > 36u) b2--;
                if (b2 > 10u) b2--;
                if (b2 > 0u) b2--;
                // 解码 = 该字节在"非跳过字节"里的序号：b - #{s in {0,10,36,37,92} : s < b}
                if (!cjk_mode) cjk_enter();
                cjk_render((UWORD)(((UWORD)b1 << 5) | (UWORD)b2));
                break;
            }"""),
    # 4) 换行：中文占两个瓦片行
    ("""            case '\\n':  // 0x0a
                // carriage return
                ui_dest_ptr = ui_dest_base += 32u;
                if (vwf_current_offset) ui_print_reset();
                break;""",
     """            case '\\n':  // 0x0a
                // carriage return
                if (cjk_mode) {
                    cjk_newline();
                } else {
                    ui_dest_ptr = ui_dest_base += 32u;
                    if (vwf_current_offset) ui_print_reset();
                }
                break;"""),
    # 5) 普通字符：中文模式下全部走 12x12 字库
    ("""            default:
                if (ui_print_render(*ui_text_ptr)) {""",
     """            default:
                if (cjk_mode) {
                    if ((*ui_text_ptr >= 32u) && (*ui_text_ptr < 127u)) cjk_render((UWORD)(*ui_text_ptr - 32u));
                    ui_text_ptr++;
                    return TRUE;
                }
                if (ui_print_render(*ui_text_ptr)) {"""),
    # 6) 重置每页的瓦片分配状态
    ("""void ui_set_start_tile(UBYTE start_tile, UBYTE start_tile_bank) BANKED {
    ui_prev_tile = ui_current_tile = start_tile;
    ui_prev_tile_bank = ui_current_tile_bank = start_tile_bank;
    vwf_current_offset = 0;
    memset(vwf_tile_data, text_bkg_fill, sizeof(vwf_tile_data));
}""",
     """void ui_set_start_tile(UBYTE start_tile, UBYTE start_tile_bank) BANKED {
    ui_prev_tile = ui_current_tile = start_tile;
    ui_prev_tile_bank = ui_current_tile_bank = start_tile_bank;
    vwf_current_offset = 0;
    cjk_mode = 0;
    cjk_ofs = 0;
    cjk_next = TEXT_BUFFER_START;
    cjk_fill = (text_bkg_fill) ? 0xFFu : 0x00u;
    memset(vwf_tile_data, text_bkg_fill, sizeof(vwf_tile_data));
    memset(cjk_bot, cjk_fill, 16);
}"""),
]

HEADER_ADD = """extern UBYTE vwf_tile_data[16 * 2];

/* 12x12 中文字库数据（见 src/core/cjk_font.c），独立 ROM Bank */
extern const UBYTE cjk_glyphs_0[];
extern const UBYTE cjk_glyphs_1[];
extern const UBYTE cjk_glyphs_2[];
BANKREF_EXTERN(cjk_glyphs_0)
BANKREF_EXTERN(cjk_glyphs_1)
BANKREF_EXTERN(cjk_glyphs_2)"""


def main():
    if not os.path.isdir(os.path.join(ENGINE, "src", "core")):
        sys.exit("找不到引擎目录: %s" % ENGINE)
    core = os.path.join(ENGINE, "src", "core")
    # 清掉旧的单文件字库，逐个复制每库一个 .c（保证每个 .o 的 bank 区 ≤ 16KB）
    for old in glob.glob(os.path.join(core, "cjk_font*.c")):
        os.remove(old)
    fonts = sorted(glob.glob(os.path.join(FONT_DIR, "cjk_font_*.c")))
    if not fonts:
        sys.exit("未找到字库文件: %s/cjk_font_*.c（请先运行 gen_cjk.py）" % FONT_DIR)
    for f in fonts:
        shutil.copyfile(f, os.path.join(core, os.path.basename(f)))
    print("已复制字库 %d 个 → src/core/ (%s)" % (len(fonts), ", ".join(os.path.basename(f) for f in fonts)))

    h = open(UI_H, encoding="utf-8").read()
    if "cjk_glyphs_0" not in h:
        assert "extern UBYTE vwf_tile_data[16 * 2];" in h
        h = h.replace("extern UBYTE vwf_tile_data[16 * 2];", HEADER_ADD)
        open(UI_H, "w", encoding="utf-8").write(h)
        print("已补丁 include/ui.h")
    else:
        print("include/ui.h 已打过补丁")

    c = open(UI_C, encoding="utf-8").read()
    if "cjk_flush_pair" in c:
        print("src/core/ui.c 已打过补丁")
        return
    for old, new in REPL:
        if old not in c:
            sys.exit("补丁锚点未找到:\n%s" % old[:120])
        assert c.count(old) == 1, "锚点不唯一: %s" % old[:80]
        c = c.replace(old, new)
    open(UI_C, "w", encoding="utf-8").write(c)
    print("已补丁 src/core/ui.c（新增 %d 处）" % len(REPL))


if __name__ == "__main__":
    main()
