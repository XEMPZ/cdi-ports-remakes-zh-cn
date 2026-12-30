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
data=rd(O/"zar_voice_duration.csv"); prior={q["resource"]:q for q in rd(O/"zar_acoustic_matches.csv")}
res=[]
for q in data:
 n=q["name"];k=int(q["slot"])
 if n not in prior or prior[n]["classification"]!="not_proven":continue
 x=ptr[k];d=b[x+4:x+4+u(x)]
 pcm=subprocess.run(["ffmpeg","-v","error","-i","pipe:0","-ar","2000","-ac","1","-f","f32le","pipe:1"],input=d,capture_output=True,check=True).stdout
 w=np.frombuffer(pcm,dtype="<f4").copy()
 # Two independent, separated >=1s, energetic windows of 1.5s each. Can identify original reused fragments without claiming entire same recording.
 windows=[]
 for start in range(0,max(1,len(w)-3000+1),1000):
  a=w[start:start+3000]
  if len(a)<2000:continue
  windows.append((float(np.mean(a*a)),start,a))
 windows.sort(key=lambda x:x[0],reverse=True)
 selected=[]
 for _,s,a in windows:
  if all(abs(s-x[0])>=3000 for x in selected):
   selected.append((s,a))
   if len(selected)==2:break
 for start,a in selected:
  opts=[]
  for i,y in orig.items():
   if len(y)<len(a):continue
   s,t=score(a,y);opts.append((s,i,t))
  opts.sort(reverse=True);s,i,t=opts[0]
  res.append(dict(resource=n,slot=k,pc_window_start=start/2000,pc_window_duration=len(a)/2000,best_original_index=i,correlation=round(s,4),original_window_start=t,classification="strong_original_fragment" if s>.85 else "not_proven"))
 print(n,[(r["best_original_index"],r["correlation"])for r in res if r["resource"]==n],flush=True)
 with (O/"zar_acoustic_partial.csv").open("w",encoding="utf-8-sig",newline="")as f:w=csv.DictWriter(f,fieldnames=res[0]);w.writeheader();w.writerows(res)
