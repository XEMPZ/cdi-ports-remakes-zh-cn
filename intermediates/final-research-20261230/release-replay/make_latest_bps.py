from pathlib import Path
import os,struct,zlib,hashlib,json
r=Path(os.environ['CDI_ROOT']); s=Path(os.environ['PC_RELEASE_QA']); p=s/'repo/patches/gb-gbc-demake'
source=r.parent/'GB/Zeldas.Adventure.DX.v2.2.0.gbc'
m=json.loads((r/'CDI发布/PC八作终审_20261230/补丁与源码更新/GB_GBC/patch_manifest.json').read_text(encoding='utf8'))['roms']
sha=lambda x:hashlib.sha256(x).hexdigest(); crc=lambda x:zlib.crc32(x)&0xffffffff
def number(v):
 out=bytearray()
 while True:
  b=v&127;v>>=7
  if not v:out.append(b|128);return bytes(out)
  out.append(b);v-=1
def signed(v):return number((abs(v)<<1)|(v<0))
class Reader:
 def __init__(self,data):self.data=data;self.pos=4
 def num(self):
  ret=0;shift=1
  while True:
   b=self.data[self.pos];self.pos+=1;ret+=(b&127)*shift
   if b&128:return ret
   shift<<=7;ret+=shift
 def snum(self):
  n=self.num();return -(n>>1) if n&1 else n>>1
 def read(self,n):
  a=self.data[self.pos:self.pos+n];self.pos+=n;return a
def decode(base,patch):
 assert patch[:4]==b'BPS1' and crc(patch[:-4])==struct.unpack('<I',patch[-4:])[0]
 a=Reader(patch);ss,ts,ml=a.num(),a.num(),a.num();assert ss==len(base); a.read(ml)
 o=bytearray();sc=tc=0;actions=[]
 while len(o)<ts:
  cmd=a.num();mode=cmd&3;ln=(cmd>>2)+1;start=len(o)
  if mode==0: src=start;o.extend(base[src:src+ln])
  elif mode==1:src=None;o.extend(a.read(ln))
  elif mode==2:
   sc+=a.snum();src=sc;o.extend(base[src:src+ln]);sc+=ln
  else:
   tc+=a.snum();src=tc
   for _ in range(ln):o.append(o[tc]);tc+=1
  actions.append((mode,start,ln,src))
 assert len(o)==ts and a.pos==len(patch)-12
 assert (crc(base),crc(o))==struct.unpack('<II',patch[-12:-4])
 return bytes(o),actions
def rebuild(base,target,actions):
 out=bytearray(b'BPS1'+number(len(base))+number(len(target))+number(0));sc=tc=0
 def emit(mode,start,ln,src=None):
  nonlocal sc,tc
  if not ln:return
  out.extend(number(((ln-1)<<2)|mode))
  if mode==1:out.extend(target[start:start+ln])
  if mode==2:out.extend(signed(src-sc));sc=src+ln
  if mode==3:out.extend(signed(src-tc));tc=src+ln
 for mode,start,ln,src in actions:
  if mode==1:emit(mode,start,ln);continue
  data=base if mode<=2 else target
  # Copy matching runs with the original patch source positions, and replace only changes.
  j=0
  while j<ln:
   match=target[start+j]==data[src+j];k=j+1
   while k<ln and (target[start+k]==data[src+k])==match:k+=1
   emit(mode if match else 1,start+j,k-j,src+j)
   j=k
 out+=struct.pack('<II',crc(base),crc(target));out+=struct.pack('<I',crc(out));return bytes(out)
rows=[]
for suffix,key in [('', 'gbc'),('_DMG','gb')]:
 f=p/f'Zeldas_Adventure_DX_v2.2.0_CN{suffix}_fixed.bps'
 old=f.read_bytes();a=source.read_bytes();target=(r/'CDI发布/GB塞尔达大冒险'/f'Zeldas.Adventure.DX.v2.2.0.{key}').read_bytes()
 assert sha(a)=='4eff20602acae5629814c93d9f8b363906654f94fefde2cfc50632f521335f23'
 oldtarget,actions=decode(a,old); assert sha(oldtarget)==m[key]['source_sha256'],(key,sha(oldtarget))
 assert sha(target)==m[key]['candidate_sha256']
 assert sum(a!=b for a,b in zip(oldtarget,target))==m[key]['changed_bytes']
 new=rebuild(a,target,actions); verify,_=decode(a,new);assert verify==target
 f.write_bytes(new); rows.append(dict(game=key,patch=f.name,source_sha256=sha(a),previous_target_sha256=sha(oldtarget),target_sha256=sha(target),patch_sha256=sha(new),patch_size=len(new)));print(key,len(old),len(new),sha(new),sha(target))
(p/'latest_manifest_20261230.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
