/* Localized in-game UI overlay & OSD for Hotel Mario. */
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
    int x, y, eng_len, loading;
    uint8_t bg_sig[6];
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

static void log_once(const char *s, int x, int y, uint32_t plane) {
    for (int i = 0; i < nseen; i++)
        if (strcmp(seen_unmapped[i], s) == 0) return;
    if (nseen < 64) {
        snprintf(seen_unmapped[nseen++], 64, "%s", s);
        LOG("ui_str: '%s' @(%d,%d) plane=%06x", s, x, y, plane);
    }
}

static void sample_plane(uint32_t plane, int x, int y, uint8_t out[6]) {
    for (int i = 0; i < 6; i++) {
        int sx = x + (i % 3) * 16;
        int sy = y + (i / 3) * 8;
        if (sx >= 0 && sx < 384 && sy >= 0 && sy < 240 && plane + (uint32_t)(sy * 384 + sx) < MEM_SIZE)
            out[i] = RAM[plane + sy * 384 + sx];
        else
            out[i] = 0;
    }
}

void ui_zh_clear_all(void) { memset(labels, 0, sizeof labels); }

/* Intercept alphablit (f_100890): d0=font_buf (572(a2)), d1=dest_ptr in Plane A, 4(sp)=str, 8(sp)=flag */
static int menu_player = 1;
int ui_zh_hotel_alphablit(void) {
    extern uint32_t game_struct(void);
    uint32_t dest = D(1);
    uint32_t sp = RL(A(7) + 4);
    if (sp >= MEM_SIZE) return 0;
    uint32_t plane = 0;
    uint32_t g = game_struct();
    if (g) {
        uint32_t pa = RL(g + 108);
        uint32_t pb = RL(g + 112);
        /* bonus() draws via the current destination at +128. */
        uint32_t target = RL(g + 128);
        if (target && dest - target < 384u * 240u) plane = target;
        else if (dest >= pa && dest < pa + 384u * 240u) plane = pa;
        else if (dest >= pb && dest < pb + 384u * 240u) plane = pb;
    }
    if (!plane) return 0;
    char s[96];
    int i = 0;
    while (i < 95 && sp + i < MEM_SIZE && RAM[sp + i]) {
        unsigned char c = RAM[sp + i];
        if (c < 0x20 || c > 0x7E) return 0;
        s[i++] = (char)c;
    }
    s[i] = 0;
    if (!i) return 0;
    uint32_t off = dest - plane;
    int x = (int)(off % 384u);
    int y = (int)(off / 384u);
    /* The intro module encodes 1/2 as backslash/bracket. Keep all four
       menu rows in the original plane so video.c can identify the page
       after a full intro, a skip or a snapshot. Never cache a menu row. */
    if (x == 200 && y == 137 && i == 1 && (s[0] == 92 || s[0] == 93))
        menu_player = s[0] - 91;
    if (!strcmp(s, "PLAYER") || (i == 8 && !strcmp(s+1, " PLAYER")) ||
        !strcmp(s, "HI SCORES") ||
        !strcmp(s, "DEMO") || !strcmp(s, "HIGH SCORES") ||
        !strcmp(s, "NEW") || !strcmp(s, "RESTORE")) {
        ui_zh_clear_all();
        return 0;
    }
    const char *zh = ui_zh_lookup(s);
    log_once(s, x, y, plane);
    if (!zh || getenv("CDI_NO_UI_ZH")) return 0;


    int slot = -1;
    for (int k = 0; k < MAX_LABELS; k++) {
        if (labels[k].active && labels[k].plane == plane &&
            abs(labels[k].x - x) <= 4 && abs(labels[k].y - y) <= 4) {
            slot = k; break;
        }
    }
    if (slot < 0) {
        for (int k = 0; k < MAX_LABELS; k++)
            if (!labels[k].active) { slot = k; break; }
    }
    if (slot < 0) slot = 0;

    UiLabel *L = &labels[slot];
    L->active = 1;
    L->plane = plane;
    L->x = x;
    L->y = y;
    L->eng_len = i;
    uint32_t caller = RL(A(7));
    L->loading = caller >= 0x107d48 && caller < 0x1080e8;
    snprintf(L->zh, sizeof L->zh, "%s", zh);
    sample_plane(plane, x, y, L->bg_sig);
    return 1;
}

/* ---------------------------------------------------------------- OSD translation */
static void translate_osd(const char *src, char *dst, size_t n) {
    int slot = 0;
    char s[64];
    if (sscanf(src, "Saved slot %d", &slot) == 1) snprintf(dst, n, "已保存至槽位 %d", slot);
    else if (sscanf(src, "Loaded slot %d", &slot) == 1) snprintf(dst, n, "已读取槽位 %d", slot);
    else if ((strstr(src, " is empty") && sscanf(src, "Slot %d", &slot) == 1)) snprintf(dst, n, "槽位 %d 为空", slot);
    else if ((strstr(src, ": save failed") && sscanf(src, "Slot %d", &slot) == 1)) snprintf(dst, n, "槽位 %d 保存失败", slot);
    else if ((strstr(src, ": not a valid save") && sscanf(src, "Slot %d", &slot) == 1)) snprintf(dst, n, "槽位 %d 存档无效", slot);
    else if (strstr(src, "(empty)") && sscanf(src, "Slot %d", &slot) == 1) snprintf(dst, n, "当前槽位 %d（空）", slot);
    else if (sscanf(src, "Slot %d", &slot) == 1) snprintf(dst, n, "当前槽位 %d", slot);
    else if (!strcmp(src, "Can't save now")) snprintf(dst, n, "当前无法保存");
    else if (!strcmp(src, "Can't load now")) snprintf(dst, n, "当前无法读取");
    else if (sscanf(src, "Invincibility %63s", s) == 1) snprintf(dst, n, "无敌模式：%s", !strcmp(s, "on") ? "开启" : "关闭");
    else if (sscanf(src, "Sprite interpolation %63s", s) == 1) snprintf(dst, n, "精灵插值：%s", !strcmp(s, "on") ? "开启" : "关闭");
    else if (sscanf(src, "Run-ahead %d", &slot) == 1) snprintf(dst, n, "预跑帧：%d 帧", slot);
    else if (!strcmp(src, "Run-ahead off")) snprintf(dst, n, "预跑帧：关闭");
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

/* ---------------------------------------------------------------- Title & submenu overlay
   video.c inspects raw Plane A / Plane B and restores pristine Plane B under
   the English bitmap menu text before presenting (setting g_hotel_menu_mode). */
extern int g_hotel_menu_mode;

static void draw_hotel_title_zh(float dst_x, float dst_y, float dst_w, float dst_h,
                                UiTextFn text_fn) {
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;
    static const struct { float tx, ty; const char *zh; } items[4] = {
        { 0.396f, 0.4875f, "单人游戏" },
        { 0.396f, 0.5708f, "双人游戏" },
        { 0.396f, 0.6542f, "最高分榜" },
        { 0.396f, 0.7375f, "演示"     },
    };
    for (int i = 0; i < 4; i++) {
        text_fn(dst_x + items[i].tx * dst_w, dst_y + items[i].ty * dst_h,
                scale, ui_rgba(255, 248, 0, 255), ui_rgba(0, 0, 0, 255), items[i].zh, 0, 0);
    }
}

static void draw_hotel_play_submenu_zh(float dst_x, float dst_y, float dst_w, float dst_h,
                                       UiTextFn text_fn) {
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;
    static const struct { float tx, ty; const char *zh; } items[3] = {
        { 0.344f, 0.4875f, "玩家 1"   },
        { 0.344f, 0.5708f, "新游戏"   },
        { 0.344f, 0.6208f, "读取存档" },
    };
    float small = scale * 0.78f;
    if (small < 1.0f) small = 1.0f;
    for (int i = 0; i < 3; i++) {
        const char *label = (!i && menu_player == 2) ? "玩家 2" : items[i].zh;
        text_fn(dst_x + items[i].tx * dst_w, dst_y + items[i].ty * dst_h,
                i ? small : scale, ui_rgba(255, 248, 0, 255), ui_rgba(0, 0, 0, 255), label, 0, 0);
    }
}

void ui_zh_draw(float dst_x, float dst_y, float dst_w, float dst_h,
                int cw, int ch, const uint32_t *fb, int fw, int fh,
                UiRectFn rect_fn, UiTextFn text_fn) {
    (void)cw; (void)ch;
    float sx = dst_w / 384.0f;
    float sy = dst_h / 240.0f;
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;

    if (getenv("CDI_NO_UI_ZH")) return;
    extern int g_hotel_hud;
    if (g_hotel_hud) {
        float hs = dst_h / 480.0f;
        if (hs < 1.0f) hs = 1.0f;
        uint32_t orange = ui_rgba(255, 164, 28, 255), black = ui_rgba(0, 0, 0, 255);
        text_fn(dst_x + 34*sx, dst_y + 20*sy, hs, orange, black, "关卡", 1, 45*sx);
        text_fn(dst_x + 126*sx, dst_y + 28*sy, hs, orange, black, "时间", 1, 33*sx);
        if (g_hotel_hud == 2)
            text_fn(dst_x + 34*sx, dst_y + 28*sy, hs, ui_rgba(255, 84, 84, 255), black, "马里奥", 1, 43*sx);
    }
    if (g_hotel_menu_mode) ui_zh_clear_all();
    if (g_hotel_menu_mode == 3) {
        text_fn(dst_x, dst_y + 100*sy, scale, ui_rgba(255,248,0,255),
                ui_rgba(0,0,0,255), "最高分榜", 1, dst_w);
    } else if (g_hotel_menu_mode == 1) {
        draw_hotel_title_zh(dst_x, dst_y, dst_w, dst_h, text_fn);
    } else if (g_hotel_menu_mode == 2) {
        draw_hotel_play_submenu_zh(dst_x, dst_y, dst_w, dst_h, text_fn);
    }

    for (int i = 0; i < MAX_LABELS; i++) {
        UiLabel *L = &labels[i];
        if (!L->active) continue;
        if (L->loading) {
            /* The old page remains in RAM throughout the animation. Only
               the black loading card owns these lines, never a hotel sign. */
            int lit = 0;
            if (!fb || (fw != 768 && fw != 384) || fh != 240) continue;
            for (int y = 40; y <= 200; y += 20)
                for (int x = 100; x < 680; x += 40)
                    if (fb[y*fw+x*fw/768] & 0xf8f8f8) lit++;
            if (lit > 4) {
                if (L->loading == 2) L->active = 0;
                continue;
            }
            L->loading = 2;
            float row = L->y < 115 ? 94 : L->y < 135 ? 114 : 144;
            text_fn(dst_x, dst_y+row*sy, scale, ui_rgba(255,244,140,255),
                    ui_rgba(0,0,0,255), L->zh, 1, dst_w);
            continue;
        }
        uint8_t cur[6];
        sample_plane(L->plane, L->x, L->y, cur);
        int diff = 0;
        for (int k = 0; k < 6; k++) if (cur[k] != L->bg_sig[k]) diff++;
        if (diff >= 3) { L->active = 0; continue; }
        if (!strcmp(L->zh, "马里奥") || !strcmp(L->zh, "路易吉") ||
            !strcmp(L->zh, "关卡完成")) {
            text_fn(dst_x, dst_y + L->y * sy, scale,
                    ui_rgba(255, 244, 140, 255), ui_rgba(0, 0, 0, 255), L->zh, 1, dst_w);
            continue;
        }
        if (g_hotel_menu_mode) continue;
        float lx = dst_x + L->x * sx;
        float ly = dst_y + L->y * sy;
        text_fn(lx, ly, scale, ui_rgba(255, 244, 140, 255), ui_rgba(0, 0, 0, 255), L->zh, 0, 0);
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
