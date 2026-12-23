/* Localized in-game UI overlay & OSD for Zelda: The Wand of Gamelon. */
#include "recomp.h"
#include "runtime.h"
#include "ui_zh.h"
#include <stdlib.h>
#include <string.h>

typedef struct { char *en, *zh; } UiPair;
static UiPair *dict;
static int ndict, dcap;

typedef struct {
    int active;
    uint32_t plane;
    int x, y, eng_len, color, is_color;
    uint8_t bg_sig[6];
    int sig_valid;
    char zh[128];
} UiLabel;

#define MAX_LABELS 64
static UiLabel labels[MAX_LABELS];

static char seen_unmapped[64][64];
static int nseen;

static char osd_buf[128];
static int osd_ttl;

static void trim_copy(const char *s, char *out, size_t n) {
    while (*s == ' ' || *s == '\t') s++;
    size_t len = strlen(s);
    while (len > 0 && (s[len - 1] == ' ' || s[len - 1] == '\t' || s[len - 1] == '\r' || s[len - 1] == '\n')) len--;
    if (len >= n) len = n - 1;
    memcpy(out, s, len);
    out[len] = 0;
}

void ui_zh_load(const char *path) {
    FILE *f = asset_open(path);
    if (!f) { LOG("ui_zh: %s not found", path); return; }
    char line[512];
    while (fgets(line, sizeof line, f)) {
        char *p = line;
        while (*p == ' ' || *p == '\t') p++;
        if (*p == '#' || *p == '\r' || *p == '\n' || !*p) continue;
        char *tab = strchr(p, '\t');
        if (!tab) continue;
        *tab++ = 0;
        char en[160], zh[160];
        trim_copy(p, en, sizeof en);
        trim_copy(tab, zh, sizeof zh);
        if (!en[0] || !zh[0]) continue;
        if (ndict == dcap) {
            dcap = dcap ? dcap * 2 : 64;
            dict = (UiPair *)realloc(dict, (size_t)dcap * sizeof *dict);
        }
        dict[ndict].en = strdup(en);
        dict[ndict].zh = strdup(zh);
        ndict++;
    }
    fclose(f);
    LOG("ui_zh: %d entries from %s", ndict, path);
}

const char *ui_zh_lookup(const char *eng) {
    if (!eng || !*eng) return NULL;
    char key[160];
    trim_copy(eng, key, sizeof key);
    if (!key[0]) return NULL;
    for (int i = 0; i < ndict; i++)
        if (strcmp(dict[i].en, key) == 0) return dict[i].zh;
    return NULL;
}

static void log_once(const char *s, int x, int y, int color, int is_color, uint32_t plane) {
    for (int i = 0; i < nseen; i++)
        if (strcmp(seen_unmapped[i], s) == 0) return;
    if (nseen < 64) {
        snprintf(seen_unmapped[nseen++], 64, "%s", s);
        LOG("ui_str: '%s' @(%d,%d) plane=%06x col=%d isc=%d", s, x, y, plane, color, is_color);
    }
}

static void sample_plane(uint32_t plane, int x, int y, uint8_t out[6]) {
    for (int i = 0; i < 6; i++) {
        int sx = x + i * 10;
        int sy = y + 4;
        if (sx >= 0 && sx < 384 && sy >= 0 && sy < 240 && plane + (uint32_t)(sy * 384 + sx) < MEM_SIZE)
            out[i] = RAM[plane + sy * 384 + sx];
        else
            out[i] = 0;
    }
}

int ui_zh_draw_text(uint32_t plane, int x, int y, const char *str, int color, int is_color) {
    if (!str || !*str) return 0;
    int len = 0;
    while (str[len] && len < 80) {
        if ((unsigned char)str[len] < 0x20 || (unsigned char)str[len] > 0x7E) return 0;
        len++;
    }
    if (!len) return 0;
    const char *zh = ui_zh_lookup(str);
    log_once(str, x, y, color, is_color, plane);
    if (!zh) return 0;

    int slot = -1;
    for (int i = 0; i < MAX_LABELS; i++) {
        if (labels[i].active && labels[i].plane == plane &&
            abs(labels[i].x - x) <= 4 && abs(labels[i].y - y) <= 4) {
            slot = i;
            break;
        }
    }
    if (slot < 0) {
        for (int i = 0; i < MAX_LABELS; i++)
            if (!labels[i].active) { slot = i; break; }
    }
    if (slot < 0) slot = 0;

    UiLabel *L = &labels[slot];
    L->active = 1;
    L->plane = plane;
    L->x = x;
    L->y = y;
    L->eng_len = len;
    L->color = color;
    L->is_color = is_color;
    snprintf(L->zh, sizeof L->zh, "%s", zh);
    sample_plane(plane, x, y, L->bg_sig);
    L->sig_valid = 1;
    return 1;
}

void ui_zh_erase_text(uint32_t plane, int x, int y, const char *str) {
    (void)str;
    for (int i = 0; i < MAX_LABELS; i++) {
        if (labels[i].active && labels[i].plane == plane &&
            abs(labels[i].x - x) <= 12 && abs(labels[i].y - y) <= 8) {
            labels[i].active = 0;
        }
    }
}

void ui_zh_clear_plane(uint32_t plane) {
    for (int i = 0; i < MAX_LABELS; i++)
        if (labels[i].active && labels[i].plane == plane)
            labels[i].active = 0;
}

void ui_zh_clear_all(void) {
    memset(labels, 0, sizeof labels);
}

/* Hook entry points invoked from gen/recomp_0_cdi_zelda_*.c */
int ui_zh_wand_hook(uint32_t pc) {
    uint32_t plane = RL(A(5) - 9426);
    if (pc == 0x101a94u || pc == 0x101b42u) {
        int x = (int)RL(A(7) + 4);
        int y = (int)RL(A(7) + 8);
        uint32_t sp = RL(A(7) + 12);
        int col = (pc == 0x101b42u) ? (int)(RL(A(7) + 16) & 0xFF) : 0;
        if (sp >= MEM_SIZE) return 0;
        char s[96];
        int i = 0;
        while (i < 95 && sp + i < MEM_SIZE && RAM[sp + i]) { s[i] = (char)RAM[sp + i]; i++; }
        s[i] = 0;
        return ui_zh_draw_text(plane, x, y, s, col, pc == 0x101b42u);
    }
    if (pc == 0x101bf4u) {
        int x = (int)RL(A(7) + 4);
        int y = (int)RL(A(7) + 8);
        ui_zh_erase_text(plane, x, y, NULL);
        return 0;
    }
    if (pc == 0x107ab0u) {
        ui_zh_clear_all();
        return 0;
    }
    if (pc == 0x107b14u) {
        /* mmenu_clear_area clears only the option list below the title header (y >= 46) */
        for (int i = 0; i < MAX_LABELS; i++)
            if (labels[i].active && labels[i].y >= 46)
                labels[i].active = 0;
        return 0;
    }
    return 0;
}

/* ---------------------------------------------------------------- OSD */
static void translate_osd(const char *src, char *dst, size_t n) {
    int slot = 0;
    if (sscanf(src, "Snapshot %d saved", &slot) == 1) snprintf(dst, n, "已保存快照 %d", slot);
    else if (sscanf(src, "Snapshot %d restored", &slot) == 1) snprintf(dst, n, "已恢复快照 %d", slot);
    else if (sscanf(src, "Snapshot %d: no saved state", &slot) == 1) snprintf(dst, n, "快照 %d 为空", slot);
    else if (sscanf(src, "Snapshot %d: save failed", &slot) == 1) snprintf(dst, n, "快照 %d 保存失败", slot);
    else if (strstr(src, "(empty)") && sscanf(src, "Selected snapshot %d", &slot) == 1) snprintf(dst, n, "当前快照 %d（空）", slot);
    else if (sscanf(src, "Selected snapshot %d", &slot) == 1) snprintf(dst, n, "当前快照 %d", slot);
    else if (strstr(src, "Invincibility ON")) snprintf(dst, n, "无敌模式：开启");
    else if (strstr(src, "Invincibility OFF")) snprintf(dst, n, "无敌模式：关闭");
    else if (strstr(src, "Run-ahead ON")) snprintf(dst, n, "预跑帧：开启");
    else if (strstr(src, "Run-ahead OFF")) snprintf(dst, n, "预跑帧：关闭");
    else snprintf(dst, n, "%s", src);
}

void ui_zh_set_osd(const char *text, int fields) {
    if (!text || !*text) { osd_ttl = 0; osd_buf[0] = 0; return; }
    translate_osd(text, osd_buf, sizeof osd_buf);
    osd_ttl = fields;
}

void ui_zh_tick_osd(void) {
    if (osd_ttl > 0) osd_ttl--;
}

const char *ui_zh_get_osd(void) {
    return osd_ttl > 0 && osd_buf[0] ? osd_buf : NULL;
}

static int is_parchment_px(uint32_t p) {
    int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
    return abs(r - 153) <= 22 && abs(g - 94) <= 22 && abs(b - 53) <= 22;
}

void ui_zh_draw(float dst_x, float dst_y, float dst_w, float dst_h,
                int cw, int ch, const uint32_t *fb, int fw, int fh,
                UiRectFn rect_fn, UiTextFn text_fn) {
    (void)cw; (void)ch; (void)fw; (void)fh;
    float sx = dst_w / 384.0f;
    float sy = dst_h / 240.0f;
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;

    for (int i = 0; i < MAX_LABELS; i++) {
        UiLabel *L = &labels[i];
        if (!L->active) continue;
        if (L->sig_valid) {
            uint8_t cur[6];
            sample_plane(L->plane, L->x, L->y, cur);
            int diff = 0;
            for (int k = 0; k < 6; k++) if (cur[k] != L->bg_sig[k]) diff++;
            if (diff >= 5) {
                LOG("ui_expire: '%s' @(%d,%d) diff=%d", L->zh, L->x, L->y, diff);
                L->active = 0;
                continue;
            }
        }
        int on_scroll = 0;
        if (fb && fw >= 768 && fh >= 240) {
            int py = L->y + 8;
            if (py >= 0 && py < fh) {
                if (is_parchment_px(fb[py * fw + 200]) &&
                    is_parchment_px(fb[py * fw + 384]) &&
                    is_parchment_px(fb[py * fw + 568])) {
                    on_scroll = 1;
                }
            }
            if (L->is_color && !on_scroll && (L->color == 77 || L->color == 78 || L->color == 79 || L->color == 82))
                continue;
        }
        uint32_t fg = ui_rgba(255, 255, 255, 255);
        uint32_t out = ui_rgba(0, 0, 0, 255);
        float lx = dst_x + L->x * sx;
        float ly = dst_y + (L->y + 1) * sy;
        if (L->is_color && on_scroll) {
            if (L->color == 77 || strstr(L->zh, "加梅隆之杖")) {
                text_fn(dst_x + 70.0f * sx, dst_y + (L->y + 7) * sy, scale,
                        ui_rgba(240, 224, 90, 255), ui_rgba(52, 24, 8, 220), L->zh, 1, 244.0f * sx);
                continue;
            }
            if (L->color == 78 || strstr(L->zh, "游戏菜单")) {
                text_fn(dst_x + 70.0f * sx, dst_y + (L->y + 6) * sy, scale,
                        ui_rgba(44, 16, 6, 255), ui_rgba(0, 0, 0, 0), L->zh, 1, 244.0f * sx);
                continue;
            }
            if (L->color == 79) {
                fg = ui_rgba(76, 12, 56, 255);
                out = ui_rgba(0, 0, 0, 0);
            } else {
                fg = ui_rgba(255, 196, 255, 255);
                out = ui_rgba(72, 16, 56, 220);
            }
        }
        text_fn(lx, ly, scale, fg, out, L->zh, 0, 0);
    }

    const char *osd = ui_zh_get_osd();
    if (osd && rect_fn) {
        int units = 0;
        for (const char *p = osd; *p; p++) if (((unsigned char)*p & 0xC0) != 0x80) units++;
        float ow = (float)units * 11.0f * scale + 12.0f * scale;
        float oh = 16.0f * scale;
        float ox = dst_x + 8.0f * scale;
        float oy = dst_y + 8.0f * scale;
        rect_fn(ox, oy, ow, oh, ui_rgba(0, 0, 0, 175));
        text_fn(ox + 6.0f * scale, oy + 1.0f * scale, scale,
                ui_rgba(255, 236, 105, 255), ui_rgba(0, 0, 0, 255), osd, 0, 0);
    }
}
