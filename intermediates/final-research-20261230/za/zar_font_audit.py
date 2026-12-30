import os,struct,pathlib,csv,json
Z=pathlib.Path(os.environ["ZA_ZAR"]);O=pathlib.Path(os.environ["ZA_O"]);P=pathlib.Path(os.environ["ZA_P"])
b=(Z/"data.win").read_bytes();u=lambda x:struct.unpack_from("<I",b,x)[0];h=lambda x:struct.unpack_from("<H",b,x)[0];p=8;ch={}
while p<len(b):n=b[p:p+4].decode();ch[n]=(p+8,u(p+4));p+=8+u(p+4)
q=ch["FONT"][0];used={ord(c)for x in csv.DictReader((P/"zar_lines.csv").open(encoding="utf-8-sig"))for c in x["zh"]if not c.isspace()}
res=[]
for i in range(u(q)):
 x=u(q+4+4*i);name=b[u(x):b.find(b"\0",u(x))].decode("utf8","replace")
 count=u(x+56);assert 1000<count<1300,name
 ptr=[u(x+60+k*4)for k in range(count)]
 g={h(k):k for k in ptr};assert len(g)==count
 if "Subtitles" not in name:continue
 missing=used-g.keys();bad=[]
 for cp in used & g.keys():
  k=g[cp];z=struct.unpack_from("<HHHHHhhH",b,k)
  # char/source x,y,width,height,shift,offset,kern count; verify actual record nonzero dimensions.
  if z[3]==0 or z[4]==0:bad.append(chr(cp))
 res.append(dict(font=name,glyph_count=count,used=len(used),missing="".join(chr(c)for c in sorted(missing)),zero_dimensions=bad))
print(res)
(O/"zar_font_audit.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),"utf8")
