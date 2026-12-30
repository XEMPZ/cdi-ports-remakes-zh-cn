from pathlib import Path
import csv,json,ctypes as ct,subprocess,hashlib
import numpy as np
from scipy.signal import resample_poly,fftconvolve
R=Path(__file__).resolve().parent.parent
Q=next(R.glob('*/DOT_foe_wog_20261230'))
P=Path(__file__).resolve().parent
A=next(R.glob('*/Astra_*/PC655'))
lib=ct.CDLL(str(Q/'xa_decode_qa.dll'));lib.decode_xa.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p];lib.decode_xa.restype=ct.c_int
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def write(n,v):
 with (P/n).open('w',encoding='utf-8-sig',newline='')as f:w=csv.DictWriter(f,fieldnames=list(v[0]));w.writeheader();w.writerows(v)
def xa(B,ls):
 hist=np.zeros(4,'int32');all=[]
 for k in ls:
  assert int(B[k,19])==4
  x=np.empty(4032,'int16');z=B[k,24:2328].tobytes();assert lib.decode_xa(ct.create_string_buffer(z),0,hist.ctypes.data,x.ctypes.data)==4032;all.append(x)
 x=np.concatenate(all).astype(np.float32);return resample_poly(x,80,189).astype(np.float32)
def ogg(path):
 p=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-ar','8000','-ac','1','-f','f32le','-'],capture_output=True,check=True);return np.frombuffer(p.stdout,dtype='<f4').copy()
def high(x):return np.diff(x,prepend=x[0])
def chunks(x):
 # choose three highest-energy windows from separate thirds; 1.5s/unpadded.
 n=min(12000,len(x));x=high(x)
 if len(x)<=n:return [(0,x)]
 out=[]
 for third in range(3):
  lo=int((len(x)-n)*third/3);hi=int((len(x)-n)*(third+1)/3); choices=range(lo,hi+1,max(500,n//5))
  i=max(choices,key=lambda z:float(x[z:z+n]@x[z:z+n]));out.append((i,x[i:i+n]))
 return out
def best(q,x):
 if len(x)<len(q):return 0,0
 q=q.astype(np.float32);x=x.astype(np.float32)
 s=float(q@q);c=fftconvolve(x,q[::-1],mode='valid');cs=np.r_[0.,np.cumsum(x.astype(np.float64)**2)];eng=cs[len(q):]-cs[:-len(q)];den=np.sqrt(np.maximum(eng*s,1e-20));v=np.where(eng>max(float(eng.max())*1e-8,1e-12),np.minimum(np.abs(c)/den,1.0),0);k=int(np.argmax(v));return float(v[k]),k
def run():
 bas=json.loads((Q/'baseline.json').read_text('utf8'))
 for g,gm in [('link','FOER'),('wand','WOGR')]:
  cp=Path(bas[g][0]['cue']); bn=next(cp.parent.glob(cp.stem+'.bin'),None)
  if bn is None:
   import re
   bn=cp.parent/re.search(r'FILE "([^"]+)"',cp.read_text('utf-8-sig'))[1]
  B=np.memmap(bn,dtype='u1',mode='r').reshape(-1,2352)
  ids={int(x['cs_est']):x for x in rows(Q/(g+'_clips.csv'))}
  groups={i:xa(B,range(int(x['start_LSN']),int(x['last_audio_LSN'])+1,16)) for i,x in ids.items()}
  vdir=next(R.glob('*/'+gm+' v1.4.2 (zh-CN)/voice'))
  originals={f.stem:ogg(f) for f in vdir.glob('*.ogg')}
  result=[]
  for name,x in originals.items():
   chunks1=chunks(x);rank=[]
   for cs,y in groups.items():
    # bidirectional waveform fingerprint finds clipping or split.
    yy=high(y);b=[(best(z,yy),off)for off,z in chunks1]
    score=max(r[0][0] for r in b);good=max(b,key=lambda r:r[0][0]);rank.append((score,cs,good[0][1]-good[1],len(y)/8000))
   rank.sort(reverse=True)
   a,b=rank[:2]
   result.append(dict(game=g,og=name,seconds=round(len(x)/8000,3),original_cs=a[1],score=round(a[0],5),shift_seconds=round(a[2]/8000,4),original_seconds=round(a[3],3),runnerup_cs=b[1],runnerup_score=round(b[0],5)))
   print(g,name,a[1],round(a[0],3),'vs',b[1],round(b[0],3),flush=True)
  write(g+'_remake_wave_crosscheck.csv',result)
if __name__=='__main__':run()

