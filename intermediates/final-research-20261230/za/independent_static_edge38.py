import os,pathlib,csv,json,re,hashlib,math
import numpy as np
O=pathlib.Path(os.environ["ZA_O"]); S=pathlib.Path(os.environ["ZA_SRC"]); A=pathlib.Path(os.environ["ZA_A"]); P=A/"PC655"/"pc38"
def rr(p):return list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sub=P/"overlay"/S.name/"subtitles.txt"
rows=[]
for i,l in enumerate(sub.read_text("utf-8-sig").splitlines(),1):
 if l.startswith("voice"):
  k,a,b,t=l.split(maxsplit=3); rows.append((i,int(k[5:]),float(a),float(b),t))
assert len(rows)==987
ev=rr(P/"pc_za_events.csv"); assert len(ev)==883
raw=rr(A/"DOT_ZA_DYUV_20261230"/"QA_film3"/"edge38"/"bulk_semantic_events.csv") if (A/"DOT_ZA_DYUV_20261230"/"QA_film3"/"edge38"/"bulk_semantic_events.csv").exists() else None
assert len(raw)==885
v=rr(A/"za_voice_ids.csv")
# Recompute mapping independently, preserving 46/47 duplicate suffix.
by={(int(e["index"]),e["cue"]):e for e in ev}
takes=[]
for e in raw:
 i=int(e["idx"]);rid=e["cue"];r=v[i]; ch=int(r["channel"]);start=int(r["rel_start"])-([0,0,4,2,6,1,3,5,7][ch]);a=start+int(e["first_tick"]);b=start+int(e["end_tick"])
 txt=e["zh"].replace("（外语台词待译）","（斯瓦西里语）").replace("已经售罄了","已经卖光了")
 if (i,rid) not in by:
  assert i==46 and rid in ("za53","za54")
  xx=[x for x in ev if int(x["index"])==47 and x["text"]==txt]
  assert len(xx)==1,(i,e,a,b,xx)
  x=xx[0]; assert abs(a-int(x["start_tick"]))<=20 and abs(b-int(x["end_tick"]))<=40; a,b=int(x["start_tick"]),int(x["end_tick"])
 else:x=by[(i,rid)]
 assert (int(x["channel"]),int(x["start_tick"]),int(x["end_tick"]),x["text"])==(ch,a,b,txt)
 row=rows[int(x["line"])-2]
 assert row[0]==int(x["line"]) and row[1]==ch and row[4]==txt
 assert 0<=a/75-row[2]<1e-6 and 0<=b/75-row[3]<1e-6
 takes.append((i,rid,a,b))
# Exact lookup and transitions incl zero gap; this is independent of the official midpoint test.
groups={c:[q for q in rows if q[1]==c] for c in range(1,19)}
def at(ch,t):return next((r[0] for r in groups[ch] if r[2]<=t<r[3]),None)
for c,g in groups.items():
 assert all(a[3]<=b[2] for a,b in zip(g,g[1:])),c
 for j,r in enumerate(g):
  i,ch,a,b,t=r
  assert at(c,a)==i and at(c,(a+b)*.5)==i and at(c,math.nextafter(b,-math.inf))==i
  assert at(c,b)!=i
# Font atlas data, every required character mapped and actually nonblank foreground.
head=(S/"font_atlas.h").read_text("utf8")
g={int(cp,16):tuple(map(int,(x,y,w,h,adv))) for cp,x,y,w,h,adv in re.findall(r"\{0x([0-9a-fA-F]+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\}",head)}
print("glyphs",len(g)); assert len(g)==1444
atlas=np.fromfile(S/"font_atlas.rgba",dtype=np.uint8).reshape(1024,512,4)
used=set(ord(c)for r in rows for c in r[4]);missing=used-g.keys(); assert not missing,missing
blank=[]
for c in used:
 x,y,w,h,adv=g[c];assert 0<=x<x+w<=512 and 0<=y<y+h<=1024 and adv>0
 if not np.any(atlas[y:y+h,x:x+w,0]) and not chr(c).isspace():blank.append(chr(c))
# Source's exact break logic tested at common and narrow resolutions.
br=set(map(ord,"，。！？、；：,.!?;"))
def layout(s,w,h):
 scale=min(16,max(1,(h+90)//180));maxw=max(w-16*scale,12*scale)
 adv=[g[ord(c)][4]*scale for c in s];n=len(adv);total=sum(adv)
 cuts=[]
 if total<=maxw:cuts=[(0,n)]
 elif total<=maxw*2:
  target=total//2;sm=0;bp=-1;bpd=9999999;mi=1
  for k,a in enumerate(adv):
   if sm+a<=maxw:mi=k+1
   sm+=a
   if k+1<n and ord(s[k])in br and sm<=maxw and total-sm<=maxw and abs(sm-target)<bpd:bp=k+1;bpd=abs(sm-target)
  cut=bp if bp>0 else mi;cut=min(n-1,max(1,cut));cuts=[(0,cut),(cut,n)]
 else:
  i=0
  while i<n and len(cuts)<4:
   st=i;sm=0;bp=-1
   while i<n:
    a=adv[i]
    if sm+a>maxw and i>st:break
    sm+=a
    if ord(s[i])in br and sm>=maxw//3:bp=i+1
    i+=1
   if bp>st and i<n:i=bp
   cuts.append((st,i))
 return dict(lines=len(cuts),trunc=n-cuts[-1][1],width_over=max([sum(adv[a:b]) for a,b in cuts])-maxw,actual_clip=max([sum(adv[a:b])+8*scale for a,b in cuts])-w,top=h-len(cuts)*16*scale-10*scale)
res={}
for w,h in [(384,280),(640,480),(768,560),(854,480),(960,720),(1280,720),(1440,1080),(1920,1080)]:
 q=[(x[0],layout(x[4],w,h)) for x in rows]
 res[f"{w}x{h}"]=dict(max_lines=max(v["lines"] for _,v in q),truncated=[i for i,v in q if v["trunc"]],overflow=[i for i,v in q if v["width_over"]>0],physical_clip=[i for i,v in q if v["actual_clip"]>0],top_negative=[i for i,v in q if v["top"]<0])
report=dict(overlay_sha=sha(sub),source_events=len(raw),physical_lines=len(ev),shared_46_47=2,movie_lines=len(rows)-len(ev),rows=len(rows),used_chars=len(used),blank_nonspace=blank,layout=res)
(O/"independent_static_edge38.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(report,ensure_ascii=False),flush=True)




