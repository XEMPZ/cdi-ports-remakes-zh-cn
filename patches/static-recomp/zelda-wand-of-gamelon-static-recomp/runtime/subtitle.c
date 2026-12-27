/* Subtitle track.

   Two kinds of entries, one per line, '#' starts a comment:

     *  1640 1790  林克：唉，这地方真是无聊透顶。
     voice  12.50 15.20  塞尔达：……

   The first form is absolute: the numbers are emulated video fields.
   The second is relative to the cutscene voice track: seconds counted from
   the start of the voice track (the ADPCM sectors fed to the audio decoder),
   so a line shows whenever its voice is playing, wherever that happens. */
#include "runtime.h"
#include <stdlib.h>
#include <string.h>

typedef struct {
    char key[24];
    int relative;              /* 1 = seconds on the voice track / group */
    int grp_sec;               /* animation sector or HELP_VOICE_BASE + clip, -1 otherwise */
    double a, b;               /* voice seconds */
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

        char key[24] = {0};
        int k = 0;
        while (*p && *p != ' ' && *p != '\t' && k < 23) key[k++] = *p++;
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
        s->grp_sec = (strncmp(key, "voice:", 6) == 0) ? (int)strtol(key + 6, NULL, 10) : -1;
        if (!strncmp(key, "help:", 5)) s->grp_sec = HELP_VOICE_BASE + (int)strtol(key + 5, NULL, 10);
        s->relative = (strcmp(key, "voice") == 0) || (s->grp_sec >= 0);
        s->a = a; s->b = b;
        s->fa = (unsigned long long)a; s->fb = (unsigned long long)b;
        s->text = strdup(p);
    }
    fclose(f);
    LOG("subtitles: %d lines from %s", nsubs, path);
}

const char *subtitle_at(unsigned long long field) {
    int pvid = 0; double pvt = 0.0;
    if (audio_voice_pos(&pvid, &pvt) && pvid > 0) {
        int grp_sec = pvid - 1;
        for (int i = 0; i < nsubs; i++)
            if (subs[i].relative && subs[i].grp_sec == grp_sec && pvt >= subs[i].a && pvt < subs[i].b)
                return subs[i].text;
        for (int i = 0; i < nsubs; i++)
            if (subs[i].relative && subs[i].grp_sec < 0 && pvt >= subs[i].a && pvt < subs[i].b)
                return subs[i].text;
        return NULL;
    }
    for (int i = 0; i < nsubs; i++)
        if (!subs[i].relative && field >= subs[i].fa && field < subs[i].fb)
            return subs[i].text;
    return NULL;
}
