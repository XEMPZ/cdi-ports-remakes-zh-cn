# Local acoustic correspondence only; excludes all known songs, no audio export or transcription.
import os,sys,csv,pathlib,json,struct,subprocess,re
import numpy as np
from scipy.signal import resample_poly,correlate,fftconvolve
O=pathlib.Path(os.environ["ZA_O"]);A=pathlib.Path(os.environ["ZA_A"]);Z=pathlib.Path(os.environ["ZA_ZAR"]);D=pathlib.Path(os.environ["ZA_Z"])
sys.path.insert(0,str(A));os.chdir(A)
from zavad30 import fast,read
def rd(p):return list(csv.DictReader(p.open(encoding="utf-8-sig")))
b=read("za",True);v=rd(D/"za_voice_ids.csv")
orig={}
for r in v:
 i=int(r["index"])
 if i in (26,101,140,182,183,412):continue
 s,e,c=map(int,(r["first_LSN"],r["last_LSN"],r["channel"]))
 x,*_=fast(b,list(range(s,e+1,8)),5)
 # Low sample-rate feature of existing user-provided speech. Avoid export; normalize.
 y=resample_poly(x.astype(np.float32),1,8)
 orig[i]=y
del b
print("orig decoded",len(orig),flush=True)
b=(Z/"AudioGroup_Dialogue.dat").read_bytes();u=lambda x:struct.unpack_from("<I",b,x)[0]
pos=b.find(b"AUDO");a=pos+8;ptr=[u(a+4+i*4)for i in range(u(a))]
def score(x,y):
 # Correlation across modest start-trim (test file and original likely same extracted recording)
 if len(x)>len(y):x,y=y,x
 n=len(x)
 if n<100:return 0,0
 x=x-x.mean();norm=np.sqrt(np.sum(x*x))
 if norm<1e-7:return 0,0
 # Compare original content regardless of offset; normalize each candidate sliding window.
 c=correlate(y,x,mode="valid",method="fft")
 yy=np.concatenate(([0],np.cumsum(y.astype(np.float64)**2)));ys=np.concatenate(([0],np.cumsum(y.astype(np.float64))))
 var=np.maximum(1e-10,yy[n:]-yy[:-n]-(ys[n:]-ys[:-n])**2/n)
 s=abs(c)/(norm*np.sqrt(var));k=int(np.argmax(s))
 return float(s[k]),k/2000
data=rd(O/"zar_voice_duration.csv");res=[]
for q in data:
 n=q["name"];k=int(q["slot"])
 if n=="Dialog_None" or re.search("song|singing",n,re.I):continue
 x=ptr[k];d=b[x+4:x+4+u(x)]
 pcm=subprocess.run(["ffmpeg","-v","error","-i","pipe:0","-ar","2000","-ac","1","-f","f32le","pipe:1"],input=d,capture_output=True,check=True).stdout
 w=np.frombuffer(pcm,dtype="<f4").copy();assert len(w)>0
 opts=[]
 for i,y in orig.items():
  if abs(len(y)-len(w))>4000 or min(len(y),len(w))/max(len(y),len(w))<.72:continue
  s,t=score(w,y)
  opts.append((s,i,t,len(y)/2000))
 opts.sort(reverse=True)
 s,i,t,d0=opts[0] if opts else (0,-1,0,0)
 res.append(dict(resource=n,slot=k,pc_duration=len(w)/2000,best_original_index=i,correlation=round(s,4),original_duration=d0,offset_seconds=t,classification="strong_same_record" if s>.85 else "probable_same_record" if s>.65 else "not_proven",alternatives=";".join(f"{j}:{a:.3f}"for a,j,_,_ in opts[1:4])))
 if len(res)%10==0:print("done",len(res),"strong",sum(x["classification"]=="strong_same_record" for x in res),flush=True)
 with (O/"zar_acoustic_matches.csv").open("w",encoding="utf-8-sig",newline="")as f:w=csv.DictWriter(f,fieldnames=res[0]);w.writeheader();w.writerows(res)
print("classifications", {k:sum(q["classification"]==k for q in res) for k in set(q["classification"]for q in res)},flush=True)

