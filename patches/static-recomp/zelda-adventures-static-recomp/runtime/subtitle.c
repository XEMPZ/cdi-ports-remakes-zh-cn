/* Subtitle track.

   Two kinds of entries, one per line, '#' starts a comment:

     voice6  12.50 15.20  字幕文本
     *       1640  1790   字幕文本

   voiceN is a voice track of zelda_voice.rtf (the eight interleaved audio
   channels of that file); the numbers are seconds on that channel's own
   timeline: sector / 75 minus the channel's first sector.  The second form
   is absolute: emulated video fields.  A voice entry wins while that channel
   is playing. */
#include "runtime.h"
#include <stdlib.h>
#include <string.h>

typedef struct {
    char key[16];
    int relative;
    double a, b;
    unsigned long long fa, fb;
    char *text;
} Sub;

static Sub *subs;
static int nsubs, cap;

void subtitle_load(const char *path) {
    FILE *f = asset_open(path);
    if (!f) { LOG("subtitles: %s not found", path); return; }
    char line[2048];
    while (fgets(line, sizeof line, f)) {
        char *p = line;
        while (*p == ' ' || *p == '\t') p++;
        if (*p == '#' || *p == '\r' || *p == '\n' || !*p) continue;

        char key[16] = {0};
        int k = 0;
        while (*p && *p != ' ' && *p != '\t' && k < 15) key[k++] = *p++;
        if (!k) continue;
        while (*p == ' ' || *p == '\t') p++;

        char *e;
        double a = strtod(p, &e);
        if (e == p) continue;
        p = e;
        double b = strtod(p, &e);
        if (e == p) continue;
        p = e;
        while (*p == ' ' || *p == '\t') p++;
        char *nl = strpbrk(p, "\r\n");
        if (nl) *nl = 0;
        if (!*p) continue;

        if (nsubs == cap) {
            cap = cap ? cap * 2 : 64;
            subs = (Sub *)realloc(subs, (size_t)cap * sizeof *subs);
        }
        Sub *s = &subs[nsubs++];
        snprintf(s->key, sizeof s->key, "%s", key);
        s->relative = strcmp(key, "*") != 0;
        s->a = a; s->b = b;
        s->fa = (unsigned long long)a; s->fb = (unsigned long long)b;
        s->text = strdup(p);
    }
    fclose(f);
    LOG("subtitles: %d lines from %s", nsubs, path);
}

extern int g_voice_ch;         /* channel of zelda_voice.rtf being played, 0 = none */
extern double g_voice_time;    /* seconds into that channel's stream */

const char *subtitle_at(unsigned long long field) {
    int pch = 0;
    double pvt = 0.0;
    if (host_audio_played_voice(&pch, &pvt)) {
        if (pch > 0) {
            char key[16];
            snprintf(key, sizeof key, "voice%d", pch);
            for (int i = 0; i < nsubs; i++)
                if (subs[i].relative && !strcmp(subs[i].key, key) &&
                    pvt >= subs[i].a && pvt < subs[i].b)
                    return subs[i].text;
        }
    } else if (g_voice_ch) {
        char key[16];
        snprintf(key, sizeof key, "voice%d", g_voice_ch);
        for (int i = 0; i < nsubs; i++)
            if (subs[i].relative && !strcmp(subs[i].key, key) &&
                g_voice_time >= subs[i].a && g_voice_time < subs[i].b)
                return subs[i].text;
    }
    for (int i = 0; i < nsubs; i++)
        if (!subs[i].relative && field >= subs[i].fa && field < subs[i].fb)
            return subs[i].text;
    return NULL;
}
