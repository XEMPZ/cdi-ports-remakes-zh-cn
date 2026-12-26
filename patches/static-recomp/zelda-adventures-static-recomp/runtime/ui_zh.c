/* Localized in-game UI overlay & OSD for Zelda's Adventure. */
#include "recomp.h"
#include "runtime.h"
#include "ui_zh.h"
#include <stdlib.h>
#include <string.h>

typedef struct { char *en, *zh; } UiPair;
static UiPair *dict;
static int ndict, dcap;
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

void ui_zh_set_osd(const char *text, int fields) {
    if (!text || !*text) { osd_ttl = 0; osd_buf[0] = 0; return; }
    snprintf(osd_buf, sizeof osd_buf, "%s", text);
    osd_ttl = fields;
}

void ui_zh_tick_osd(void) { if (osd_ttl > 0) osd_ttl--; }
const char *ui_zh_get_osd(void) { return osd_ttl > 0 && osd_buf[0] ? osd_buf : NULL; }

/* ---------------------------------------------------------------- Stone-tablet File Select detector */
static int near_rgb(uint32_t px, int r, int g, int b, int tol) {
    int pr = (px >> 16) & 0xFF, pg = (px >> 8) & 0xFF, pb = px & 0xFF;
    return abs(pr - r) <= tol && abs(pg - g) <= tol && abs(pb - b) <= tol;
}

static uint32_t sample_fb(const uint32_t *fb, int fw, int fh, float u, float v) {
    int x = (int)(u * fw), y = (int)(v * fh);
    if (x < 0) x = 0;
    if (x >= fw) x = fw - 1;
    if (y < 0) y = 0;
    if (y >= fh) y = fh - 1;
    return fb[y * fw + x];
}

/* Scale-invariant stone-tablet menu detector: tracks CD-i ICF fade-in and fade-out
   so dimmed frames never flash back to the English buttons before/after entering. */
static float detect_za_menu_fade(const uint32_t *fb, int fw, int fh) {

    if (!fb || fw < 384 || fh < 200) { return 0.0f; }

    /* A moving sword can cover one point inside the window. */
    if (!near_rgb(sample_fb(fb, fw, fh, 0.0200f, 0.5000f), 0, 0, 0, 24) ||
        (!near_rgb(sample_fb(fb, fw, fh, 0.6500f, 0.3300f), 0, 0, 0, 24) &&
         !near_rgb(sample_fb(fb, fw, fh, 0.6500f, 0.4400f), 0, 0, 0, 24))) {
            return 0.0f;
    }

    static const struct { float u, v; int r, g, b; } lm[7] = {
        { 0.0781f, 0.1250f, 192, 182, 163 },
        { 0.5000f, 0.1354f, 192, 173, 144 },
        { 0.1562f, 0.3125f, 211, 211, 192 },
        { 0.5000f, 0.5208f, 124, 124, 105 },
        { 0.9297f, 0.1354f, 255, 255, 255 },
        { 0.5000f, 0.7396f, 255, 255, 255 },
        { 0.8250f, 0.5833f, 230, 182, 124 },
    };
    float ratios[7];
    int pr[7], pg[7], pb[7], max_ch = 0;
    for (int i = 0; i < 7; i++) {
        uint32_t px = sample_fb(fb, fw, fh, lm[i].u, lm[i].v);
        pr[i] = (px >> 16) & 0xFF;
        pg[i] = (px >> 8) & 0xFF;
        pb[i] = px & 0xFF;
        if (pr[i] > max_ch) max_ch = pr[i];
        if (pg[i] > max_ch) max_ch = pg[i];
        if (pb[i] > max_ch) max_ch = pb[i];
        ratios[i] = (float)(pr[i] + pg[i] + pb[i]) / (float)(lm[i].r + lm[i].g + lm[i].b);
    }
    if (max_ch < 9) { return 0.0f; }

    /* Median brightness ratio (immune to cursor overlapping any single landmark). */
    float sr[7];
    memcpy(sr, ratios, sizeof sr);
    for (int i = 0; i < 6; i++)
        for (int j = i + 1; j < 7; j++)
            if (sr[j] < sr[i]) { float t = sr[i]; sr[i] = sr[j]; sr[j] = t; }
    float fade = sr[3];
    if (fade < 0.03f) { return 0.0f; }
    if (fade > 1.0f) fade = 1.0f;

    int tol = (int)(45.0f * fade + 6.0f);
    if (tol < 7) tol = 7;
    int hits = 0;
    for (int i = 0; i < 7; i++) {
        int er = (int)(lm[i].r * fade);
        int eg = (int)(lm[i].g * fade);
        int eb = (int)(lm[i].b * fade);
        if (abs(pr[i] - er) <= tol && abs(pg[i] - eg) <= tol && abs(pb[i] - eb) <= tol)
            hits++;
    }
    const int need = 6;
    return hits >= need ? fade : 0.0f;
}

float ui_zh_za_menu_fade(const uint32_t *fb, int fw, int fh) {
    return detect_za_menu_fade(fb, fw, fh);
}

int ui_zh_is_za_menu(const uint32_t *fb, int fw, int fh) {
    return detect_za_menu_fade(fb, fw, fh) > 0.0f;
}

static void draw_za_cursor_overlay(float dst_x, float dst_y, float dst_w, float dst_h,
                                   const uint32_t *fb, int fw, int fh,
                                   float u0, float v0, float u1, float v1,
                                   float fade, UiRectFn rect_fn) {
    /* Re-stamp bright yellow X/wand cursor pixels over localized button text */
    int x0 = (int)(u0 * fw), x1 = (int)(u1 * fw);
    int y0 = (int)(v0 * fh), y1 = (int)(v1 * fh);
    int rmin = (int)(195.0f * fade); if (rmin < 28) rmin = 28;
    int gmin = (int)(180.0f * fade); if (gmin < 24) gmin = 24;
    int bmax = (int)(115.0f * fade + 10.0f);
    float pw = dst_w / fw * 2.0f + 0.5f;
    float ph = dst_h / fh + 0.5f;
    for (int y = y0; y <= y1; y++) {
        for (int x = x0; x <= x1; x += 2) {
            uint32_t p = fb[y * fw + x];
            int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
            if (r > rmin && g > gmin && b < bmax && b <= 3) {
                rect_fn(dst_x + (float)x / fw * dst_w,
                        dst_y + (float)y / fh * dst_h, pw, ph, ui_rgba(r, g, b, 255));
            }
        }
    }
}

static void draw_za_file_menu(float dst_x, float dst_y, float dst_w, float dst_h,
                              const uint32_t *fb, int fw, int fh, float fade,
                              UiRectFn rect_fn, UiTextFn text_fn) {
    static const char *slot_cache[3];
    static const char *slot_cand[3];
    static int slot_cand_cnt[3];
    static int slot_miss[3];
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;
    int rth = (int)(140.0f * fade); if (rth < 12) rth = 12;
    int gth = (int)(110.0f * fade); if (gth < 9) gth = 9;
    int bth = (int)(90.0f * fade + 12.0f);
    int out_r = (int)(244.0f * fade);
    int out_g = (int)(206.0f * fade);
    int out_b = (int)(52.0f * fade);

    /* 1. Save slots inside pure-black window (x=126..514, y=115..242 in 640x480) */
    struct { float y0, y1; int row; } slots[3] = {
        { 0.256f, 0.305f, 0 },
        { 0.340f, 0.386f, 1 },
        { 0.417f, 0.465f, 2 },
    };
    for (int s = 0; s < 3; s++) {
        int x0 = (int)(0.245f * fw), x1 = (int)(0.580f * fw);
        int y0 = (int)(slots[s].y0 * fh), y1 = (int)(slots[s].y1 * fh);
        int wmax = x1 - x0 + 1;
        unsigned char col_hit[512] = {0};
        if (wmax > 512) wmax = 512;
        int gold_px = 0;
        for (int y = y0; y <= y1; y++) {
            for (int x = x0; x < x0 + wmax; x++) {
                uint32_t p = fb[y * fw + x];
                int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
                if (r > rth && g > gth && b < bth && r * 10 >= g * 8 && g * 10 >= b * 14) {
                    gold_px++;
                    col_hit[x - x0] = 1;
                }
            }
        }
        if (gold_px < 12) {
            if (fade >= 0.45f && ++slot_miss[s] >= 4) {
                slot_cache[s] = NULL; slot_cand[s] = NULL; slot_cand_cnt[s] = 0;
            }
            if (!slot_cache[s]) continue;
        } else {
            slot_miss[s] = 0;
        }
        /* Isolate the leftmost contiguous word cluster (ignore any sword cursor to the right!) */
        int c_start = -1, c_end = -1, gap = 0;
        int max_gap = (int)(0.028f * fw);
        if (max_gap < 8) max_gap = 8;
        for (int i = 0; i < wmax; i++) {
            if (col_hit[i]) {
                if (c_start < 0) c_start = i;
                c_end = i;
                gap = 0;
            } else if (c_start >= 0 && ++gap >= max_gap) {
                break;
            }
        }
        const char *label = NULL;
        if (gold_px >= 12 && c_start >= 0 && c_end > c_start) {
            int min_x = x0 + c_start;
            /* Distinguish 'EMPTY' (solid vertical stem on upper-left of 'E') vs 'ZELDA' (open upper-left of 'Z') */
            int sx0 = min_x;
            int sx1 = min_x + (int)(0.006f * fw);
            if (sx1 <= sx0) sx1 = sx0 + 1;
            if (sx1 >= fw) sx1 = fw - 1;
            int sy0 = y0 + (int)((y1 - y0) * 0.15f);
            int sy1 = y0 + (int)((y1 - y0) * 0.60f);
            int stem = 0, area = 0;
            int srth = (int)(130.0f * fade); if (srth < 10) srth = 10;
            int sgth = (int)(100.0f * fade); if (sgth < 8) sgth = 8;
            int sbth = (int)(95.0f * fade + 12.0f);
            for (int y = sy0; y <= sy1; y++) {
                for (int x = sx0; x <= sx1; x++) {
                    uint32_t p = fb[y * fw + x];
                    int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
                    area++;
                    if (r > srth && g > sgth && b < sbth)
                        stem++;
                }
            }
            float fill = area > 0 ? (float)stem / (float)area : 0.0f;
            float span = (float)(c_end - c_start) / (float)fw;
            if (span >= 0.14f && span <= 0.25f) {
                if (fill >= 0.35f) label = "空存档";
                else if (fill <= 0.22f) label = "塞尔达";
            }
        }
        /* Debounce slot classification (6 stable frames) so sword cursor overlap never flips 塞尔达 <-> 空存档 */
        if (label) {
            if (!slot_cache[s]) {
                slot_cache[s] = label;
                slot_cand[s] = label;
                slot_cand_cnt[s] = 1;
            } else if (label == slot_cache[s]) {
                slot_cand[s] = label;
                slot_cand_cnt[s] = 0;
            } else if (label == slot_cand[s]) {
                if (fade >= 0.45f && ++slot_cand_cnt[s] >= 6) { slot_cache[s] = label; slot_cand_cnt[s] = 0; }
            } else {
                slot_cand[s] = label;
                slot_cand_cnt[s] = 1;
            }
        }
        label = slot_cache[s];
        if (!label) continue;
        /* Mask out original English gold text cleanly with pure black */
        float mx = dst_x + 0.245f * dst_w;
        float my = dst_y + (slots[s].y0 - 0.008f) * dst_h;
        float mw = 0.36f * dst_w;
        float mh = (slots[s].y1 - slots[s].y0 + 0.016f) * dst_h;
        rect_fn(mx, my, mw, mh, ui_rgba(0, 0, 0, 255));
        text_fn(dst_x + 0.252f * dst_w, dst_y + (slots[s].y0 - 0.002f) * dst_h,
                scale, ui_rgba(out_r, out_g, out_b, 255), ui_rgba(0, 0, 0, 255), label, 0, 0);
    }

    /* 2. Stone buttons & Exit scroll are rendered via seamless inpainted RGBA overlay
          (za_menu_zh.rgba) in render_d3d11.c; here we only re-stamp the live yellow cursor on top. */
    static const float btn_rects[5][4] = {
        { 0.132f, 0.580f, 0.348f, 0.658f },
        { 0.132f, 0.698f, 0.348f, 0.782f },
        { 0.402f, 0.698f, 0.610f, 0.782f },
        { 0.660f, 0.698f, 0.898f, 0.782f },
        { 0.775f, 0.532f, 0.872f, 0.635f },
    };
    for (int i = 0; i < 5; i++) {
        draw_za_cursor_overlay(dst_x, dst_y, dst_w, dst_h, fb, fw, fh,
                               btn_rects[i][0], btn_rects[i][1],
                               btn_rects[i][2], btn_rects[i][3], fade, rect_fn);
    }
}

/* PAL screens fade via a common intensity factor. Use the median so
   a moving sword cannot set the brightness of the whole translation. */
static float parchment_fade(const uint32_t *fb, const int points[][5], int n) {
    float values[8];
    for (int i = 0; i < n; i++) {
        const int *p = points[i];
        uint32_t c = fb[p[1]*768 + p[0]];
        float v = ((c>>16 & 255) + (c>>8 & 255) + (c & 255)) / (float)(p[2]+p[3]+p[4]);
        int j = i;
        while (j > 0 && values[j-1] > v) { values[j] = values[j-1]; j--; }
        values[j] = v;
    }
    float f = values[n/2];
    if (f < 0.03f || f > 1.08f) return 0;
    if (f > 1) f = 1;
    int hits = 0;
    for (int i = 0; i < n; i++) {
        const int *p = points[i];
        hits += near_rgb(fb[p[1]*768+p[0]], (int)(p[2]*f), (int)(p[3]*f),
                         (int)(p[4]*f), 4+(int)(9*f));
    }
    return hits >= n - n/4 ? f : 0;
}

/* Identify the sign in the original DYUV background, before actors,
   hearts and the HD filter cover it. All three strips must match the
   current field. No persistent labels across room changes. */
static int forest_sign_visible(void) {
    extern uint32_t plane_line[2][SCREEN_LINES_MAX];
    extern int plane_mode[2][SCREEN_LINES_MAX];
    static const int marks[][3] = {{194,62,1614}, {230,65,2441}, {246,71,1920}};
    for (int i = 0; i < 3; ++i) {
        int y = marks[i][1];
        if (plane_mode[1][y] != 5) return 0;
        uint32_t addr = plane_line[1][y] + marks[i][0];
        int sum = 0;
        for (int j = 0; j < 20; ++j) sum += RB(addr + j);
        if (sum != marks[i][2]) return 0;
    }
    return 1;
}

void ui_zh_draw(float dst_x, float dst_y, float dst_w, float dst_h,
                int cw, int ch, const uint32_t *fb, int fw, int fh,
                UiRectFn rect_fn, UiTextFn text_fn) {
    (void)cw; (void)ch;
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;

    if (getenv("CDI_NO_UI_ZH")) return;
    /* Use the upper letterbox so the hint cannot hide the player. */
    if (fh == 280 && text_fn && forest_sign_visible()) {
        const char *name = ui_zh_lookup("Forest of Ogham");
        if (name) text_fn(dst_x, dst_y + dst_h * 3 / 280, dst_h / 310.0f,
                          ui_rgba(176,245,153,255), 0, name, 1, dst_w);
    }
    float fade = rect_fn ? detect_za_menu_fade(fb, fw, fh) : 0.0f;
    if (fade > 0.0f) {
        draw_za_file_menu(dst_x, dst_y, dst_w, dst_h, fb, fw, fh, fade, rect_fn, text_fn);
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

/* Retain the actual parchment, including the selection highlight. Repair
   dark ink from the nearest light paper samples in the unmodified field.
   Pixels are doubled horizontally. Never write to the game's framebuffer. */
static int is_paper(uint32_t c, float f) {
    return ((c>>16)&255) >= 211*f && ((c>>8)&255) >= 158*f && (c&255) >= 38*f;
}

static int sword(uint32_t c, float f) {
    return (c&255) == 0 && ((c>>16)&255) == ((c>>8)&255) && ((c>>8)&255) >= 240*f;
}

static uint32_t repair_ink(const uint32_t *p, float f) {
    if (is_paper(*p,f) || sword(*p,f)) return *p;
    for (int d = 1; d <= 7; ++d) {
        int r = 0, g = 0, b = 0, n = 0;
        for (int dy = -d; dy <= d; ++dy) {
            int dx = 2*(d - abs(dy));
            for (int x = -dx; x <= dx; x += dx ? 2*dx : 1) {
                uint32_t c = p[dy*768+x];
                if (!is_paper(c,f)) continue;
                r += (c>>16)&255; g += (c>>8)&255; b += c&255;
                ++n;
            }
        }
        if (n) return (*p & 0xff000000u) | ((r/n)<<16) | ((g/n)<<8) | (b/n);
    }
    return *p;
}

const uint32_t *ui_zh_scrolls(const uint32_t *src, int w, int h, UiScrollFn draw) {
    if (!src || w != 768 || h != 280 || getenv("CDI_NO_UI_ZH")) return src;
    static const int stone[][5] = {
        {50,40,255,255,230}, {50,188,163,163,144}, {718,60,86,76,47},
        {358,46,38,38,19}, {458,107,173,163,153}, {453,237,221,211,192},
        {83,176,182,173,153}, {602,120,124,124,105}
    };
    static const int paper[][5] = {
        {110,80,239,173,124}, {120,90,163,115,76}, {226,63,239,153,105},
        {230,87,105,58,38}, {410,54,250,230,211}
    };
    static const struct {
        int x0, x1, y0, y1, cx, cy, size;
        const char *key;
    } labels[] = {
        {112,200,67,88,158,78,15,"Map"}, {574,656,65,91,614,78,15,"Exit"},
        {122,272,119,127,200,123,9,"TREASURES"}, {120,258,178,186,192,182,9,"WEAPONS"},
        {126,220,67,84,174,76,9,"Tolemac"}
    };
    float f = parchment_fade(src, stone, 8);
    int map = f == 0;
    if (map && near_rgb(src[64*w+50],0,0,0,5)) f = parchment_fade(src, paper, 5);
    if (f == 0) return src;
    static uint32_t stage[768*280];
    memcpy(stage, src, sizeof stage);
    for (int i = map ? 4 : 0; i < (map ? 5 : 4); ++i) {
        const char *zh = ui_zh_lookup(labels[i].key);
        if (!zh || !*zh) continue;
        int y0 = labels[i].y0, y1 = labels[i].y1;
        for (int y = y0; y <= y1; ++y) {
            /* Follow the sloping rolled edges. */
            int left = i == 0 ? 110 + (y-y0)/4*2 : i == 1 ? 576 - (y-y0)/4*2 : labels[i].x0;
            int right = labels[i].x1 - (i == 1 ? (y-y0)/12*2 : 0);
            for (int x = left; x <= right+1; ++x)
                stage[y*w+x] = repair_ink(src+y*w+x,f);
        }
        draw(stage, labels[i].cx, labels[i].cy, labels[i].size, f, zh);
        for (int y = y0; y <= y1; ++y)
            for (int x = labels[i].x0-6; x <= labels[i].x1+6; ++x)
                if (sword(src[y*w+x],f)) stage[y*w+x] = src[y*w+x];
    }
    return stage;
}
