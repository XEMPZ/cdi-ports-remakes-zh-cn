from wave_crosscheck import *
import pefile,re,struct,capstone,bisect,collections
from capstone.x86 import *
def calc(g,gm):
 x=next(R.glob('*/'+gm+' v1.4.2 (Windows)/'+gm+'.exe'));b=x.read_bytes();pe=pefile.PE(data=b,fast_load=True);im=pe.OPTIONAL_HEADER.ImageBase
 p=next(z for z in pe.sections if z.Name.rstrip(b'\0')==b'.pdata');end={a:e for a,e,_ in struct.iter_unpack('<III',b[p.PointerToRawData:p.PointerToRawData+p.Misc_VirtualSize])};starts=sorted(end);t=next(z for z in pe.sections if z.Name.rstrip(b'\0')==b'.text');bias=t.VirtualAddress-t.PointerToRawData
 slots=[]
 for m in re.finditer(b'audio_play_sound\0',b):
  v=pe.get_rva_from_offset(m.start())
  for rr in re.finditer(re.escape(struct.pack('<Q',im+v)),b):slots.append(pe.get_rva_from_offset(rr.start())+8)
 assert len(slots)==1;slot=slots[0];fn={}
 for m in re.finditer(rb'(?=(?:[\x48\x4c][\x8b\x8d][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|\x8b[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]))',b[t.PointerToRawData:t.PointerToRawData+t.SizeOfRawData]):
  i=m.start()+t.PointerToRawData;addr=i+bias;size=7 if b[i]in [0x48,0x4c] else 6;k=addr+size+struct.unpack_from('<i',b,i+size-4)[0]
  if k!=slot:continue
  a=starts[bisect.bisect_right(starts,addr)-1];fn.setdefault(a,set()).add(addr)
 md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
 sounds={int(z['id']):z['name']for z in rows(A/'gm_sounds.csv')if z['game']==gm and z['bank']!='voice'}
 def key(o):
  if o.type!=X86_OP_MEM:return None
  return (o.mem.base,o.mem.index,o.mem.disp)
 def addr(i,o):return i.address+i.size+o.mem.disp if o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP else None
 def lookup(v):
  if v is None:return None
  try:o=pe.get_offset_from_rva(v);n,flag,kind=struct.unpack_from('<dII',b,o)
  except:return None
  if kind==0 and flag==0 and n in sounds:return int(n)
  return None
 out=[]
 for a,places in fn.items():
  off=pe.get_offset_from_rva(a);ins=list(md.disasm(b[off:off+end[a]-a],a));name=''
  for i in ins[:40]:
   if i.mnemonic=='lea'and len(i.operands)==2 and addr(i,i.operands[1]) is not None:
    try:q=pe.get_offset_from_rva(addr(i,i.operands[1]));n=b[q:q+180].split(b'\0',1)[0].decode('ascii')
    except:continue
    if n.startswith('gml_'):name=n;break
  for j,i in enumerate(ins):
   if i.address not in places:continue
   # Look for the final arg-array base passed via sixth stack parameter and its first pointer assignment.
   hist=ins[max(0,j-110):j];found=None;mode='unresolved';array=None
   for k in range(len(hist)-1,-1,-1):
    n=hist[k]
    if n.mnemonic=='mov' and len(n.operands)==2 and key(n.operands[0])==(X86_REG_RSP,0,0x28) and n.operands[1].type==X86_OP_REG:
     reg=n.operands[1].reg
     for h in hist[max(0,k-3):k][::-1]:
      if h.mnemonic=='lea'and h.operands[0].type==X86_OP_REG and h.operands[0].reg==reg:array=key(h.operands[1]);break
     if array:
      for z in range(k-1,-1,-1):
       h=hist[z]
       if h.mnemonic=='mov' and len(h.operands)==2 and key(h.operands[0])==array and h.operands[1].type==X86_OP_REG:
        reg2=h.operands[1].reg
        for q in range(z-1,max(-1,z-5),-1):
         m=hist[q]
         if m.mnemonic=='lea'and m.operands[0].type==X86_OP_REG and m.operands[0].reg==reg2:
          loc=addr(m,m.operands[1]);local=key(m.operands[1])
          if loc is not None:found=lookup(loc);mode='direct_reference';break
          # The local was assigned by copy RValue from source immediately before this array pointer.
          for y in range(q-1,max(-1,q-40),-1):
           yins=hist[y]
           if yins.mnemonic=='lea'and yins.operands[0].type==X86_OP_REG and yins.operands[0].reg==X86_REG_RCX and key(yins.operands[1])==local:
            if y+1<len(hist)and hist[y+1].mnemonic=='call':
             for t0 in range(y-1,max(-1,y-10),-1):
              t1=hist[t0]
              if t1.mnemonic=='lea'and t1.operands[0].type==X86_OP_REG and t1.operands[0].reg==X86_REG_RDX:
               found=lookup(addr(t1,t1.operands[1]));mode='copied_rvalue';break
            break
          break
        break
     break
   out.append(dict(rva=hex(i.address),function=hex(a),name=name,asset_id=''if found is None else found,asset=''if found is None else sounds[found],method=mode))
 write(g+'_remake_audio_play_calls.csv',out)
 known=[z for z in out if z['asset']];print(gm,'audio refs',len(out),'resolved',len(known),'distinct',len(set(z['asset']for z in known)),'targets',[(z['name'],z['asset'],z['rva'])for z in known if z['asset']in ('s_dirty_disc','s_dirty_disc_unused','good','no','i_won','king_laugh')],flush=True)
 print('unresolved functions',collections.Counter(z['name'] for z in out if not z['asset']).most_common(12),flush=True)
for g,gm in [('link','FOER'),('wand','WOGR')]:calc(g,gm)

