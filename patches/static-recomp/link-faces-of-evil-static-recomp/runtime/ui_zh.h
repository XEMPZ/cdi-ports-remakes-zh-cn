/* Shared localized in-game UI overlay & OSD system (UTF-8). */
#pragma once
#include <stdint.h>

typedef struct {
    float x, y, w, h;
    uint32_t rgba;       /* ABGR packed (0xAABBGGRR) */
} UiRect;

typedef struct {
    float x, y;          /* top-left in window pixels */
    float scale;
    uint32_t fg;         /* fill color ABGR (0xAABBGGRR) */
    uint32_t out;        /* outline color ABGR (0xAABBGGRR) */
    const char *text;    /* UTF-8 */
    int align;           /* 0=left, 1=center */
    float box_w;         /* centering width when align==1 */
} UiText;

typedef void (*UiRectFn)(float x, float y, float w, float h, uint32_t rgba);
typedef void (*UiTextFn)(float x, float y, float scale, uint32_t fg, uint32_t out,
                         const char *text, int align, float box_w);

void ui_zh_load(const char *path);
const char *ui_zh_lookup(const char *eng);

/* Dynamic string-draw hooks (returns 1 if handled/translated, 0 to draw original) */
int  ui_zh_draw_text(uint32_t plane, int x, int y, const char *str, int color, int is_color);
void ui_zh_erase_text(uint32_t plane, int x, int y, const char *str);
void ui_zh_clear_rect(uint32_t plane, int x, int y, int w, int h);
void ui_zh_clear_plane(uint32_t plane);
void ui_zh_clear_all(void);

/* Runtime OSD translation (UTF-8) */
void ui_zh_set_osd(const char *text, int fields);
void ui_zh_tick_osd(void);
const char *ui_zh_get_osd(void);

/* Called from render_d3d11.c right after game frame, before subtitles */
void ui_zh_draw(float dst_x, float dst_y, float dst_w, float dst_h,
                int cw, int ch, const uint32_t *fb, int fw, int fh,
                UiRectFn rect_fn, UiTextFn text_fn);

/* Color helper: pack RGB + A into 0xAABBGGRR */
static inline uint32_t ui_rgba(int r, int g, int b, int a) {
    return ((uint32_t)(a & 0xFF) << 24) | ((uint32_t)(b & 0xFF) << 16) |
           ((uint32_t)(g & 0xFF) << 8)  | (uint32_t)(r & 0xFF);
}
