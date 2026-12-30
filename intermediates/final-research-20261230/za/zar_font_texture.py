import os,struct,pathlib,csv,json,io
import numpy as np
from PIL import Image
Z=pathlib.Path(os.environ["ZA_ZAR"]);O=pathlib.Path(os.environ["ZA_O"]);P=pathlib.Path(os.environ["ZA_P"])
b=(Z/"data.win").read_bytes();u=lambda x:struct.unpack_from("<I",b,x)[0];h=lambda x:struct.unpack_from("<H",b,x)[0];p=8;ch={}
while p<len(b):n=b[p:p+4].decode();ch[n]=(p+8,u(p+4));p+=8+u(p+4)
q=ch["FONT"][0];t=ch["TXTR"][0];used={ord(c)for x in csv.DictReader((P/"zar_lines.csv").open(encoding="utf-8-sig"))for c in x["zh"]if not c.isspace()}
res=[]
for i in range(8,14):
 x=u(q+4+4*i);name=b[u(x):b.find(b"\0",u(x))].decode("utf8","replace");count=u(x+56);ptr=[u(x+60+k*4)for k in range(count)]
 page=struct.unpack_from("<11H",b,u(x+28));px,py,pw,ph,*_,pageidx=page
 tr=u(t+4+4*pageidx);data=u(tr+24);size=u(tr+8)
 print(name,pageidx,data,size,b[data:data+8].hex(),flush=True)
 im=Image.open(io.BytesIO(b[data:data+size])).convert("RGBA");atlas=np.array(im)
 blank=[];bounds=[];checked=0
 for z in ptr:
  cp,gx,gy,gw,gh,shift,off,kern=struct.unpack_from("<HHHHHhhH",b,z)
  if cp not in used:continue
  checked+=1
  if not (0<=gx<gx+gw<=pw and 0<=gy<gy+gh<=ph):bounds.append(chr(cp));continue
  a=atlas[py+gy:py+gy+gh,px+gx:px+gx+gw]
  if not np.any(a[:,:,3]):blank.append(chr(cp))
 res.append(dict(font=name,page=pageidx,atlas_size=im.size,checked=checked,blank=blank,bounds=bounds))
(O/"zar_font_texture_audit.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),"utf8");print(res)
