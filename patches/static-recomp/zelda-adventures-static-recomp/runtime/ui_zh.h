/* Shared localized in-game UI overlay & OSD system (UTF-8). */
#pragma once
#include <stdint.h>

typedef void (*UiRectFn)(float x, float y, float w, float h, uint32_t rgba);
typedef void (*UiTextFn)(float x, float y, float scale, uint32_t fg, uint32_t out,
                         const char *text, int align, float box_w);

void ui_zh_load(const char *path);
const char *ui_zh_lookup(const char *eng);

void ui_zh_set_osd(const char *text, int fields);
void ui_zh_tick_osd(void);
const char *ui_zh_get_osd(void);

void ui_zh_draw(float dst_x, float dst_y, float dst_w, float dst_h,
                int cw, int ch, const uint32_t *fb, int fw, int fh,
                UiRectFn rect_fn, UiTextFn text_fn);
int ui_zh_is_za_menu(const uint32_t *fb, int fw, int fh);
float ui_zh_za_menu_fade(const uint32_t *fb, int fw, int fh);

static inline uint32_t ui_rgba(int r, int g, int b, int a) {
    return ((uint32_t)(a & 0xFF) << 24) | ((uint32_t)(b & 0xFF) << 16) |
           ((uint32_t)(g & 0xFF) << 8)  | (uint32_t)(r & 0xFF);
}

/* Native PAL scroll labels, composed before scaling and filtering. */
typedef void (*UiScrollFn)(uint32_t *dst, int cx, int y, int size, float fade, const char *label);
const uint32_t *ui_zh_scrolls(const uint32_t *src, int w, int h, UiScrollFn draw);
