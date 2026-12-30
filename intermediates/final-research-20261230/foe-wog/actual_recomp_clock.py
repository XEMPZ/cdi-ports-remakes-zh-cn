import csv,json,re,subprocess,hashlib,collections,shutil
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;R=P.parent;Q=next(R.glob('*/DOT_foe_wog_20261230'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def write(path,z):
 with path.open('w',encoding='utf-8-sig',newline='')as f:w=csv.DictWriter(f,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
C=r"""
#include "subtitle.c"
#include <assert.h>
#include <stdint.h>
#include <math.h>
void logf_(int lvl,const char *fmt,...){}
FILE *asset_open(const char *name){return fopen(name,"rb");}
double g_voice_time;
int g_voice_grp_vid;
double g_voice_rel;
int host_tag=0,host_vid;
double host_tstamp;
int host_audio_played_voice(int *id,double *t){*id=host_vid;*t=host_tstamp;return host_tag;}
int cdfm_play_state(char *name,size_t n,unsigned *sector,unsigned long long *started){return 0;}
"""
MAIN=r"""
static int row_now(void){const char*s=subtitle_at(0);if(!s)return 0;for(int i=0;i<nsubs;i++)if(subs[i].text==s)return i+1;abort();}
int main(){
 subtitle_load("subtitles.txt");FILE *f=fopen("sectors.txt","rt"),*out=fopen("samples.csv","wt");assert(f&&out);
 int group,idx,chan,coding,bank,vid;double vt0;unsigned sec;
 int hits[1024]={0},hosthits[1024]={0};int prev=-1,prevsec=-1,mismatch=0,missing=0;
 while(fscanf(f,"%d %d %u %d %d %d",&group,&idx,&sec,&chan,&coding,&bank)==6){
  if(group!=prev){if(prev>=0){for(int k=0;k<=nsubs;k++)if(hits[k]||hosthits[k])fprintf(out,"%d,%d,%d,%d\n",prev,k,hits[k],hosthits[k]);}memset(hits,0,sizeof hits);memset(hosthits,0,sizeof hosthits);prev=group;prevsec=-1;voice_clear();}
  vid=0;vt0=0;
  if(bank==0){voice_set_sector(sec);vid=g_voice_grp_vid;vt0=g_voice_rel;}
  else { HELP_FRAGMENT }
  if(vid!=idx){mismatch++;}
  if(vid==0)missing++;
  for(int n=0;n<4032;n+=48){host_tag=1;host_vid=vid;host_tstamp=vt0+(double)n/18900.;hosthits[row_now()]++;}
  host_tag=0;hits[row_now()]++;
 }
 if(prev>=0)for(int k=0;k<=nsubs;k++)if(hits[k]||hosthits[k])fprintf(out,"%d,%d,%d,%d\n",prev,k,hits[k],hosthits[k]);
 voice_clear();host_tag=1;host_vid=0;host_tstamp=0;assert(row_now()==0);host_tag=0;assert(row_now()==0);
 fclose(f);fclose(out);printf("nsubs=%d actual_tag_mismatch=%d missing_tag=%d cleared=1\n",nsubs,mismatch,missing);return mismatch!=0;
}
"""
def run(g):
 x=R/('link-faces-of-evil-static-recomp' if g=='link' else 'zelda-wand-of-gamelon-static-recomp')
 d=P/(g+'_clock');d.mkdir(exist_ok=True)
 a=(x/'runtime/audio.c').read_text('utf8');c=(x/'runtime/cdfm.c').read_text('utf8')
 voice=a[a.index('int audio_voice_pos('):a.index('void audio_feed_sector_voice(')]
 # audio_voice_time included, uses same actual globals.
 m=c[c.index('static unsigned *vmap;'):c.index('static CdHandle hs[16]')]
 st=c.index('unsigned sec = play.sector - 1;',c.index('HELP_VOICE_BASE')-500)
 en=c.index('audio_feed_sector_voice(',st)
 frag=c[st:en].split('unsigned sec = play.sector - 1;',1)[1]
 # keep original help code interior; two braces at end close conditional/else.
 frag=frag.rsplit('}',1)[0]
 source=C+m+voice+MAIN.replace('HELP_FRAGMENT',frag)
 (d/'probe.c').write_text(source,'utf8')
 for f in ('subtitles.txt','voice_map.bin'):shutil.copyfile(x/f,d/f)
 b=json.loads((Q/'baseline.json').read_text('utf8'))[g][0];cp=Path(b['cue'])
 bn=cp.parent/re.search(r'FILE "([^"]+)"',cp.read_text('utf-8-sig'))[1];B=np.memmap(bn,dtype='u1',mode='r').reshape(-1,2352)
 files=json.loads((Q/(g+'_files.json')).read_text('utf8'))
 anim=files[('l'if g=='link'else 'z')+'anim.rtr'][0];v=np.fromfile(x/'voice_map.bin','<u4');nz=np.flatnonzero(v)
 gs=np.split(nz,np.where(np.diff(nz)>300)[0]+1); groups={};dset=[];group=0
 for q in gs:
  assert np.all(B[q+anim,18]&4) and np.all(B[q+anim,19]==4)
  expected=int(q[0])+1;key='voice:'+str(expected-1);groups[group]=dict(key=key,copy=0,start=int(q[0]),end=int(q[-1]),count=len(q))
  for sec in q:dset.append((group,expected,int(sec),int(B[anim+sec,17]),int(B[anim+sec,19]),0))
  group+=1
 # The actual source defines HELP_VOICE_BASE in runtime.h, read exactly.
 h=(x/'runtime/runtime.h').read_text('utf8');m1=re.search(r'#define\s+HELP_VOICE_BASE\s+(\d+)',h);assert m1;hv=int(m1[1])
 start,end,last=(13710,14251,14678)if g=='link'else(14669,15162,15588)
 for clip in range(27):
  ch=clip%16;st=start if clip<16 else end
  for copy in range(3):
   ext=files[('l'if g=='link'else'z')+'data'+(str(copy)if copy else '')+'.rtr'][0]
   ls=[sec for sec in range(st+ch,end if clip<16 else last,16)if B[ext+sec,17]==ch and B[ext+sec,18]&4 and B[ext+sec,19]==4]
   assert ls;key='help:'+str(clip);groups[group]=dict(key=key,copy=copy,start=ls[0],end=ls[-1],count=len(ls))
   for sec in ls:dset.append((group,hv+clip+1,sec,ch,4,copy+1))
   group+=1
 (d/'sectors.txt').write_text(''.join(' '.join(map(str,row))+'\n' for row in dset),'ascii')
 subprocess.run(['gcc','-O2','-I'+str(x/'runtime'),'-I'+str(x/'gen'),'probe.c','-o','probe.exe'],cwd=d,check=True)
 z=subprocess.run([str(d/'probe.exe')],cwd=d,capture_output=True,text=True,check=True);print(g,z.stdout,flush=True)
 subs=[]
 for line in (x/'subtitles.txt').read_text('utf-8-sig').splitlines():
  if line.strip()and not line.lstrip().startswith('#'):
   k,a,b,t=line.split(maxsplit=3);subs.append((k,float(a),float(b),t))
 result=[];bad=[]
 sm=collections.defaultdict(dict)
 for k,j,q,w in csv.reader((d/'samples.csv').open()):sm[int(k)][int(j)]=(int(q),int(w))
 for gid,t in groups.items():
  expect=set(i+1 for i,x in enumerate(subs)if x[0]==t['key']);h={i for i,(a,b) in sm[gid].items()if i and b};f={i for i,(a,b) in sm[gid].items()if i and a}
  if h!=expect or f!=expect:bad.append((gid,t['key'],sorted(expect-h),sorted(h-expect),sorted(expect-f),sorted(f-expect)))
  result.append(dict(group=gid,**t,expected=len(expect),host=len(h),headless=len(f),miss=','.join(map(str,sorted(expect-h))),cross=','.join(map(str,sorted(h-expect))),headless_miss=','.join(map(str,sorted(expect-f))),headless_cross=','.join(map(str,sorted(f-expect)))))
 write(P/(g+'_actual_clock_audit.csv'),result)
 print(g,'groups',len(groups),'sectors',len(dset),'bad',bad,flush=True)
if __name__=='__main__':
 for g in ('link','wand'):run(g)

