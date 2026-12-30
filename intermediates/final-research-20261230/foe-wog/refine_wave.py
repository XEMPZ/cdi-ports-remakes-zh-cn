from wave_crosscheck import *
from scipy.signal import fftconvolve
def match(x,y):
 # Score full length (allow shorter pad/trimming) rather than potentially repetitive 1.5s fragments.
 a,b=high(x),high(y);xlen=len(a);ylen=len(b)
 if xlen>ylen:a,b=b,a
 # Try nearest short shifts covering potential leading/trailing trimming; normalized total alignment score.
 z=np.pad(b,(8000,8000));score,k=best(a,z)
 coverage=min(xlen,ylen)/max(xlen,ylen)
 return score*coverage,score,coverage,(k-8000)/8000
for g,gm in [('link','FOER'),('wand','WOGR')]:
 bas=json.loads((Q/'baseline.json').read_text('utf8'));cp=Path(bas[g][0]['cue'])
 import re
 bn=cp.parent/re.search(r'FILE "([^"]+)"',cp.read_text('utf-8-sig'))[1];B=np.memmap(bn,dtype='u1',mode='r').reshape(-1,2352)
 ids={int(x['cs_est']):x for x in rows(Q/(g+'_clips.csv'))};groups={i:xa(B,range(int(x['start_LSN']),int(x['last_audio_LSN'])+1,16)) for i,x in ids.items()}
 vdir=next(R.glob('*/'+gm+' v1.4.2 (zh-CN)/voice'));out=[]
 for r in rows(P/(g+'_remake_wave_crosscheck.csv')):
  f=vdir/(r['og']+'.ogg');x=ogg(f);cand=[int(r['original_cs']),int(r['runnerup_cs'])]
  rank=sorted([(match(x,groups[i]),i)for i in cand],reverse=True)
  ((score,raw,coverage,shift),cs),((s2,r2,c2,sh2),cs2)=rank
  r.update(full_cs=cs,full_score=round(score,5),full_corr=round(raw,5),duration_coverage=round(coverage,4),full_offset_s=round(shift,4),other_cs=cs2,other_score=round(s2,5))
  out.append(r)
 write(g+'_remake_full_wave.csv',out)
 print(g,'groups mapped',len({r['full_cs']for r in out}),'missing',sorted(set(groups)-{r['full_cs']for r in out}),'ambiguities',[(r['og'],r['full_cs'],r['other_cs'],r['full_score'],r['other_score'])for r in out if r['full_score']-r['other_score']<.07],'min',min(r['full_score']for r in out),flush=True)
