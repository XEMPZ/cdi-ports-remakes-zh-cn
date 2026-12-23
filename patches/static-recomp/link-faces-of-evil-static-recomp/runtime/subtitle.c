/* Subtitle track.

   Two kinds of entries, one per line, '#' starts a comment:

     *  1640 1790  林克：唉，这地方真是无聊透顶。
     lanim.rtr:1234  1.5 4.2  林克：……

   The first form is absolute: the numbers are emulated video fields.
   The second is relative to a cutscene stream: the key is
   "<file>:<start sector>" as logged by SS_Play ("cutscene: ... from sector
   N"), and the numbers are seconds from the moment the stream starts.  That
   way a cutscene triggered by gameplay keeps its timing wherever it happens.

   A stream entry wins over an absolute one while that stream is playing. */
#include "runtime.h"
#include <stdlib.h>
#include <string.h>

typedef struct {
    char key[96];              /* "*" or "<file>:<sector>" */
    int relative;              /* 1 = seconds from stream start */
    double a, b;               /* relative seconds */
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

const char *subtitle_at(unsigned long long field) {
    /* voice-track entries first: they follow the dialogue wherever it plays */
    double vt = audio_voice_time();
    if (vt > 0.0) {
        for (int i = 0; i < nsubs; i++)
            if (subs[i].relative && !strcmp(subs[i].key, "voice") && vt >= subs[i].a && vt < subs[i].b)
                return subs[i].text;
    }
    char name[64];
    unsigned sector = 0;
    unsigned long long started = 0;
    int playing = cdfm_play_state(name, sizeof name, &sector, &started);

    if (playing) {
        char key[96];
        snprintf(key, sizeof key, "%s:%u", name, sector);
        double off = (double)(field - started) / (double)FIELD_RATE;
        for (int i = 0; i < nsubs; i++)
            if (subs[i].relative && !strcmp(subs[i].key, key) && off >= subs[i].a && off < subs[i].b)
                return subs[i].text;
    }
    for (int i = 0; i < nsubs; i++)
        if (!subs[i].relative && field >= subs[i].fa && field < subs[i].fb)
            return subs[i].text;
    return NULL;
}
