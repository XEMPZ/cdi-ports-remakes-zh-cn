#!/usr/bin/env python3
"""Re-encode an existing standard BPS for a revised target, preserving copy
positions where possible. Inputs are supplied by their owner; no game data is
included. Verify input/output SHA-256 separately against the release manifest.
"""
import argparse
from pathlib import Path
import struct, zlib
crc=lambda x:zlib.crc32(x)&0xffffffff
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

if __name__ == "__main__":
    import hashlib
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("source", "prior_patch", "new_target", "output"):
        ap.add_argument(name,type=Path)
    args=ap.parse_args()
    if args.output.exists():
        ap.error("Choose a new output path")
    src=args.source.read_bytes()
    old,actions=decode(src,args.prior_patch.read_bytes())
    target=args.new_target.read_bytes()
    if len(old)!=len(target):
        ap.error("New and old targets must have the same length")
    patch=rebuild(src,target,actions)
    verify,_=decode(src,patch)
    if verify!=target:
        raise ValueError("Reconstruction mismatch")
    args.output.write_bytes(patch)
    print(hashlib.sha256(patch).hexdigest())
