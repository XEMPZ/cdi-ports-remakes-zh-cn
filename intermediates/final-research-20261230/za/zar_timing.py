import os,pathlib,json,csv,re,struct,subprocess,hashlib
O=pathlib.Path(os.environ["ZA_O"]);Z=pathlib.Path(os.environ["ZA_ZAR"]);P=pathlib.Path(os.environ["ZA_P"])
def parse(path):
 b=path.read_bytes();u=lambda x:struct.unpack_from("<I",b,x)[0];parts={};x=8
 while x<len(b):n=b[x:x+4].decode();parts[n]=(x+8,u(x+4));x+=8+u(x+4)
 return b,parts,u
b,ch,u=parse(Z/"AudioGroup_Dialogue.dat");a=ch["AUDO"][0];ptrs=[u(a+4+i*4)for i in range(u(a))]
b2,ch2,u2=parse(Z/"data.win");s=ch2["STRG"][0];ptr=[u2(s+4+4*i)for i in range(u2(s))];strings=[b2[x+4:x+4+u2(x)].decode("utf8","replace")for x in ptr]
out=[s for s in strings if re.search(r'Dialogue|Subtitle|Localization|Cutscene|chinese|StringsFile|Chinese',s,re.I)]
(O/"zar_runtime_stringrefs.txt").write_text("\n".join(out),"utf8")
print("runtime refs",len(out),"STRG",len(strings),flush=True)
lines=list(csv.DictReader((P/"zar_lines.csv").open(encoding="utf-8-sig")))
sound=list(csv.DictReader((P/"gm_sounds.csv").open(encoding="utf-8-sig")))
en=json.loads(re.sub(r"//[^\n]*","",(Z/"Localization/StringsEN.json").read_text("utf-8-sig")))["Subtitles"]
def lookup(path):
 t=en
 for q in path.strip(".").split("."):t=t[q]
 return t
# Ogg pages store final granule, no PCM written. Decode exact metadata only.
def ogg_duration(d):
 if d[:4]==b"RIFF":
  import wave,io
  with wave.open(io.BytesIO(d),"rb") as z:return z.getnframes()/z.getframerate()
 pos=0;last=0;sr=None
 while pos+27<=len(d):
  assert d[pos:pos+4]==b"OggS",(pos,d[:16])
  n=d[pos+26];body=pos+27+n;size=sum(d[pos+27:body]);g=struct.unpack_from("<Q",d,pos+6)[0]
  if g!=(1<<64)-1:last=g
  if sr is None and d[body:body+7]==b"\x01vorbis":sr=struct.unpack_from("<I",d,body+12)[0]
  pos=body+size
 assert pos==len(d) and sr
 return last/sr
result=[]
for q in sound:
 if q["game"]!="ZAR" or q["bank"]!="3":continue
 k=int(q["slot"]);x=ptrs[k];d=b[x+4:x+4+u(x)];assert hashlib.sha256(d).hexdigest()==q["payload"]
 a=[l for l in lines if l["resource"]==q["name"]]
 duration=ogg_duration(d)
 texts=[lookup(l["key"])for l in a]
 words=sum(len(re.findall(r"\b\w+\b",t))for t in texts)
 result.append(dict(name=q["name"],slot=k,duration=duration,subtitle_lines=len(a),english_words=words,words_per_second=round(words/duration,3),chinese_chars=sum(len(l["zh"])for l in a),payload_sha=q["payload"],audible_type="singing_excluded" if "Singing" in q["name"] else "silent_verified" if q["name"]=="Dialog_None" else "voice_resource",runtime_name_present=q["name"] in strings))
with (O/"zar_voice_duration.csv").open("w",encoding="utf-8-sig",newline="")as f:w=csv.DictWriter(f,fieldnames=result[0]);w.writeheader();w.writerows(result)
print("duration low-rate flags",[(x["name"],x["duration"],x["english_words"],x["words_per_second"])for x in result if x["audible_type"]=="voice_resource" and x["duration"]>5 and x["words_per_second"]<1.2])
print("all mapped",sum(x["subtitle_lines"]>0 for x in result),"runtime name present",sum(x["runtime_name_present"] for x in result))

