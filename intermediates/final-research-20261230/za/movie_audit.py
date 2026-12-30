import os,pathlib,json,re,csv,hashlib
O=pathlib.Path(os.environ["ZA_O"]);S=pathlib.Path(os.environ["ZA_SRC"]);A=pathlib.Path(os.environ["ZA_A"]);P=A/"PC655"
def rows(p):return [x.split(maxsplit=3)for x in p.read_text("utf-8-sig").splitlines()if re.match(r"^voice(9|1[0-8]) ",x)]
base=rows(S/"subtitles.txt");now=rows(P/"overlay"/S.name/"subtitles.txt");assert len(now)==len(base)==104 and now==base
# Source cdfm.c clips map uses relative LSN of zelda_rl.rtf, start + 3720.
c=(S/"runtime/cdfm.c").read_text("utf8")
m=re.search(r"clips\[\]\s*=\s*\{(.*?)\};",c,re.S);clips={int(n):(int(a)+3720,int(b)+3720)for a,b,n in re.findall(r"\{(\d+),(\d+),(\d+)\}",m.group(1))}
assert len(clips)==10
path=next((S/"rom").glob("*.bin"))
with path.open("rb")as f:
 def sec(i):
  f.seek(i*2352);return f.read(2352)
 result=[]
 for k,(a,b)in sorted(clips.items()):
  q=[x for x in now if x[0]=="voice"+str(k)]
  h=sec(a);assert h[17]==1 and h[18]&4,(k,a,h[:24].hex())
  h=sec(b);assert h[17]==1 and h[18]&4,(k,b,h[:24].hex())
  first=min(float(x[1])for x in q);last=max(float(x[2])for x in q);duration=(b-a+8)/75
  # voice end can be last sector + one sector's original duration
  assert first>=0 and last<=duration+.12,(k,last,duration)
  result.append(dict(voice=k,first_lsn=a,last_lsn=b,rows=len(q),first_sub=first,last_sub=last,physical_duration=duration,first_channel=sec(a)[17],last_channel=sec(b)[17]))
print(result,flush=True)
(O/"community_movie_audit.json").write_text(json.dumps(result,indent=2),"utf8")
