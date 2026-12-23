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

static int is_za_file_menu(const uint32_t *fb, int fw, int fh) {
    if (!fb || fw < 384 || fh < 200) return 0;
    int hits = 0;
    /* Stone frame corners + bright white buttons + tan Exit scroll + pure black save window */
    if (near_rgb(sample_fb(fb, fw, fh, 0.0781f, 0.1250f), 188, 181, 163, 45)) hits++;
    if (near_rgb(sample_fb(fb, fw, fh, 0.5000f, 0.1354f), 219, 207, 184, 45)) hits++;
    if (near_rgb(sample_fb(fb, fw, fh, 0.1562f, 0.3125f), 221, 219, 200, 45)) hits++;
    if (near_rgb(sample_fb(fb, fw, fh, 0.5000f, 0.5208f), 118, 118, 93, 45)) hits++;
    if (near_rgb(sample_fb(fb, fw, fh, 0.9297f, 0.1354f), 210, 210, 197, 45)) hits++;
    if (near_rgb(sample_fb(fb, fw, fh, 0.5000f, 0.7396f), 255, 254, 251, 45)) hits++;
    if (near_rgb(sample_fb(fb, fw, fh, 0.8250f, 0.5833f), 218, 177, 126, 48)) hits++;
    /* Pure black inside upper-right of the save box */
    if (near_rgb(sample_fb(fb, fw, fh, 0.65f, 0.33f), 0, 0, 0, 22)) hits++;
    return hits >= 7;
}

int ui_zh_is_za_menu(const uint32_t *fb, int fw, int fh) {
    return is_za_file_menu(fb, fw, fh);
}

static void draw_za_cursor_overlay(float dst_x, float dst_y, float dst_w, float dst_h,
                                   const uint32_t *fb, int fw, int fh,
                                   float u0, float v0, float u1, float v1,
                                   UiRectFn rect_fn) {
    /* Re-stamp bright yellow X/wand cursor pixels over localized button text */
    int x0 = (int)(u0 * fw), x1 = (int)(u1 * fw);
    int y0 = (int)(v0 * fh), y1 = (int)(v1 * fh);
    float pw = dst_w / fw * 2.0f + 0.5f;
    float ph = dst_h / fh + 0.5f;
    for (int y = y0; y <= y1; y++) {
        for (int x = x0; x <= x1; x += 2) {
            uint32_t p = fb[y * fw + x];
            int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
            if (r > 195 && g > 180 && b < 115) {
                rect_fn(dst_x + (float)x / fw * dst_w,
                        dst_y + (float)y / fh * dst_h, pw, ph, ui_rgba(r, g, b, 255));
            }
        }
    }
}

static void draw_za_file_menu(float dst_x, float dst_y, float dst_w, float dst_h,
                              const uint32_t *fb, int fw, int fh,
                              UiRectFn rect_fn, UiTextFn text_fn) {
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;

    /* 1. Save slots inside pure-black window (x=126..514, y=115..242 in 640x480) */
    struct { float y0, y1; int row; } slots[3] = {
        { 0.256f, 0.305f, 0 },
        { 0.340f, 0.386f, 1 },
        { 0.417f, 0.465f, 2 },
    };
    for (int s = 0; s < 3; s++) {
        int x0 = (int)(0.245f * fw), x1 = (int)(0.580f * fw);
        int y0 = (int)(slots[s].y0 * fh), y1 = (int)(slots[s].y1 * fh);
        int gold_px = 0, min_x = x1, max_x = x0;
        for (int y = y0; y <= y1; y++) {
            for (int x = x0; x <= x1; x++) {
                uint32_t p = fb[y * fw + x];
                int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
                if (r > 140 && g > 110 && b < 90) {
                    gold_px++;
                    if (x < min_x) min_x = x;
                    if (x > max_x) max_x = x;
                }
            }
        }
        if (gold_px < 15) continue;
        /* Distinguish 'EMPTY' (solid vertical stem on upper-left of 'E') vs 'ZELDA' (open upper-left of 'Z') */
        int sx0 = min_x;
        int sx1 = min_x + (int)(0.006f * fw);
        if (sx1 <= sx0) sx1 = sx0 + 1;
        if (sx1 >= fw) sx1 = fw - 1;
        int sy0 = y0 + (int)((y1 - y0) * 0.15f);
        int sy1 = y0 + (int)((y1 - y0) * 0.60f);
        int stem = 0, area = 0;
        for (int y = sy0; y <= sy1; y++) {
            for (int x = sx0; x <= sx1; x++) {
                uint32_t p = fb[y * fw + x];
                area++;
                if (((p >> 16) & 0xFF) > 130 && ((p >> 8) & 0xFF) > 100 && (p & 0xFF) < 95)
                    stem++;
            }
        }
        float fill = area > 0 ? (float)stem / (float)area : 0.0f;
        float span = (float)(max_x - min_x) / (float)fw;
        const char *label = NULL;
        if (fill >= 0.35f && span >= 0.16f && span <= 0.24f) label = "空存档";
        else if (fill <= 0.22f && span >= 0.14f && span <= 0.22f) label = "塞尔达";
        if (!label) continue;
        /* Mask out original English gold text cleanly with pure black */
        float mx = dst_x + 0.245f * dst_w;
        float my = dst_y + (slots[s].y0 - 0.008f) * dst_h;
        float mw = 0.36f * dst_w;
        float mh = (slots[s].y1 - slots[s].y0 + 0.016f) * dst_h;
        rect_fn(mx, my, mw, mh, ui_rgba(0, 0, 0, 255));
        text_fn(dst_x + 0.252f * dst_w, dst_y + (slots[s].y0 - 0.002f) * dst_h,
                scale, ui_rgba(244, 206, 52, 255), ui_rgba(0, 0, 0, 255), label, 0, 0);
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
                               btn_rects[i][2], btn_rects[i][3], rect_fn);
    }
}

void ui_zh_draw(float dst_x, float dst_y, float dst_w, float dst_h,
                int cw, int ch, const uint32_t *fb, int fw, int fh,
                UiRectFn rect_fn, UiTextFn text_fn) {
    (void)cw; (void)ch;
    float scale = (float)((int)(dst_h / 240.0f));
    if (scale < 1.0f) scale = 1.0f;
    if (scale > 8.0f) scale = 8.0f;

    if (getenv("CDI_NO_UI_ZH")) return;
    if (rect_fn && is_za_file_menu(fb, fw, fh)) {
        draw_za_file_menu(dst_x, dst_y, dst_w, dst_h, fb, fw, fh, rect_fn, text_fn);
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
