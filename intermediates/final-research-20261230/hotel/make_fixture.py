from pathlib import Path
q=Path(__import__("os").environ["HOTEL_FIXTURE"])
h=q/'runtime/host_win32.c'; s=h.read_text(encoding='utf-8')
s=s.replace('int host_audio_played_voice(int *out_vid, double *out_vt) {','int qa_virtual_clock;\nunsigned qa_latency_samples;\nint host_audio_played_voice(int *out_vid, double *out_vt) {')
s=s.replace('    if (!wo || atag_cnt == 0) return 0;\n    MMTIME','    if ((!wo && !qa_virtual_clock) || atag_cnt == 0) return 0;\n    uint64_t played = 0;\n    if (qa_virtual_clock) { played = total_pushed > qa_latency_samples ? total_pushed - qa_latency_samples - 1 : 0; } else {\n    MMTIME')
s=s.replace('    uint64_t played = 0;\n    if (mmt.wType', '    if (mmt.wType')
s=s.replace('    if (played > total_submitted)', '    }\n    if (played > total_submitted)')
s=s.replace('    if (!wo) return;\n    while (frames > 0)', '''    if (qa_virtual_clock) {
        if (vids && vts) for (int i=0;i<frames;i++) record_audio_tag(total_pushed+i, vids[i], vts[i]);
        else record_audio_tag(total_pushed,0,0.0);
        total_pushed += frames;
        total_submitted = total_pushed;
        return;
    }
    if (!wo) return;
    while (frames > 0)''')
h.write_text(s,encoding='utf-8')
m=q/'runtime/main.c'; s=m.read_text(encoding='utf-8')
insert=r'''
extern int qa_virtual_clock;
extern unsigned qa_latency_samples;
static int qa_voice_run(const char *records) {
    FILE *input=fopen(records,"r");
    FILE *output=fopen("qa_voice_trace.tsv","wb");
    if (!input || !output) return 21;
    fprintf(output,"record\tfile\tfield\tvid\tvt\tfallback_ft\tcaption\tactive\n");
    char name[96]; unsigned first,last,rec=0,field=0;
    const uint32_t pcb=0x1000;
    qa_virtual_clock=1;
    const char *lat=getenv("QA_LATENCY_SAMPLES");
    qa_latency_samples=lat ? atoi(lat):0;
    int64_t next_sector=0, next_field=0;
    while(fscanf(input,"%95s %u %u",name,&first,&last)==3) {
        const DiscFile *df=disc_find(name);
        if (!df) return 22;
        int h=cdfm_open(name,1);
        if(h<0) return 23;
        cdfm_seek(h,(first-df->lsn)*2048);
        memset(RAM+pcb,0,32);
        WL(pcb+4,1); WL(pcb+8,1<<15); WW(pcb+12,1<<15);
        A(0)=pcb;
        if (cdfm_setstat(h,0x2d)) return 24;
        rec++;
        next_sector=m68k.cyc;
        next_field=m68k.cyc;
        unsigned nsec=0;
        int64_t end=m68k.cyc+(int64_t)(last-first+1)*CPU_IPS/75+CPU_IPS;
        while (next_field<end) {
            while(next_sector<=next_field && nsec<=last-first) {
                m68k.cyc=next_sector;
                cdfm_sector_tick();
                nsec++;
                next_sector += CPU_IPS/75;
            }
            m68k.cyc=next_field;
            audio_field_tick();
            int vid=0; double vt=0;
            host_audio_played_voice(&vid,&vt);
            extern double g_voice_ft;
            const char *sub=subtitle_at(field);
            fprintf(output,"%u\t%s\t%u\t%d\t%.6f\t%.6f\t%s\t%d\n",rec,name,field++,vid,vt,g_voice_ft,sub?sub:"",cdfm_busy());
            next_field+=CPU_IPS/FIELD_RATE;
        }
        if(cdfm_busy()) fprintf(stderr,"QA record %u did not naturally EOR\n",rec);
        cdfm_close(h);
    }
    fclose(input); fclose(output); return 0;
}
'''
s=s.replace('int main(int argc, char **argv) {',insert+'\nint main(int argc, char **argv) {\n    const char *qa_records=NULL;')
s=s.replace('        if (!strcmp(argv[i], "--headless"))', '        if (!strcmp(argv[i],"--qa-voice") && i+1<argc) qa_records=argv[++i];\n        else if (!strcmp(argv[i], "--headless"))')
s=s.replace('    cpu_run();\n    return 0;', '    if (qa_records) return qa_voice_run(qa_records);\n    cpu_run();\n    return 0;')
m.write_text(s,encoding='utf-8')
