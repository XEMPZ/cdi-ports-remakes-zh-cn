/* Subtitle track.

   Two kinds of entries, one per line, '#' starts a comment:

     *  1640 1790  字幕文本
     intro.rtf  3.50 6.20  字幕文本

   The first form is absolute: the numbers are emulated video fields.
   The second form names a real-time file; the numbers are seconds from the
   start of that file (sector / 75).  They are matched while that file is
   playing, wherever the play started.  A file entry wins over an absolute
   one while that file is playing. */
#include "runtime.h"
#include <stdlib.h>
#include <string.h>

typedef struct {
    char key[96];              /* "*" or "<file>:<sector>" */
    int relative;
    double a, b;               /* seconds from stream start */
    unsigned long long fa, fb; /* absolute fields */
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

        char key[96] = {0};
        int k = 0;
        while (*p && *p != ' ' && *p != '\t' && k < 95) key[k++] = *p++;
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

extern double g_voice_ft;
extern char g_voice_file[32];

const char *subtitle_at(unsigned long long field) {
    int pvid = 0;
    double pvt = 0.0;
    if (host_audio_played_voice(&pvid, &pvt)) {
        const char *fname = cdfm_voice_name(pvid);
        if (fname && fname[0]) {
            for (int i = 0; i < nsubs; i++)
                if (subs[i].relative && !strcmp(subs[i].key, fname) &&
                    pvt >= subs[i].a && pvt < subs[i].b)
                    return subs[i].text;
        }
    } else if (g_voice_file[0]) {
        for (int i = 0; i < nsubs; i++)
            if (subs[i].relative && !strcmp(subs[i].key, g_voice_file) &&
                g_voice_ft >= subs[i].a && g_voice_ft < subs[i].b)
                return subs[i].text;
    }
    for (int i = 0; i < nsubs; i++)
        if (!subs[i].relative && field >= subs[i].fa && field < subs[i].fb)
            return subs[i].text;
    return NULL;
}
