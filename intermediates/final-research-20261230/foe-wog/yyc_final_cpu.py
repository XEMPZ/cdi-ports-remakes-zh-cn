"""Execute only the registered subtitle handlers in an isolated x64 CPU.
No calls into Windows, no game process, assets, screen or audio. External GML
value/property functions are stubs. The real compiled frame switch is retained.
"""
from catalog import *
sys.path.insert(0,str(P/'local_tools'))
import pefile,capstone
from unicorn import Uc,UC_ARCH_X86, UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
def run(g):
 paths=[M/(g+' v1.4.2 (Windows)'),source[g],Path.cwd()/'FINAL_PC_REMAKES'/g]
 bins=[(p/(g+'.exe')).read_bytes()for p in paths]
 pe=pefile.PE(data=bins[2],fast_load=True);im=pe.OPTIONAL_HEADER.ImageBase
 mm=pe.get_memory_mapped_image();uc=Uc(UC_ARCH_X86,UC_MODE_64)
 uc.mem_map(im,0x2000000);uc.mem_write(im,mm)
 uc.mem_map(0x0,0x100000)
 f=json.loads((P/(g+'_functions.json')).read_text('utf8'))
 reg=uc.reg_read;setreg=uc.reg_write
 wr=lambda p,v:uc.mem_write(p,struct.pack('<Q',v))
 readf=lambda p:struct.unpack('<d',uc.mem_read(p,8))[0]
 ctx=0x11000;stack=0x78008;done=0x90000;obj=0x13000;res=0x14000
 wr(0x58,0x4000);wr(0x4000,0x5000);wr(ctx,0x15000);wr(0x15008,0x3100);wr(0x15010,0x3200)
 # Endpoints for the external property, comparison, assignment and TLS initialization routines.
 ext=([0x5b5ea0,0x3aae0,0x5b5960,0x5b76c0,0x5c7a60,0x3adb0,0x3aa40,0x884ec8,0x8852e0,0x884e68,0x3acd0]if g=='FOER'else
 [0x5d0520,0x3c280,0x5cffe0,0x5d1d40,0x5e20e0,0x3c550,0x3c1e0,0x89f748,0x89fb60,0x89f6e8,0x3c470])
 calls=[]
 def external(uc,ip,size,kind):
  a=reg(UC_X86_REG_RCX);b=reg(UC_X86_REG_RDX)
  if kind in (11,12):ret=obj
  elif kind==2:ret=reg(UC_X86_REG_R8)
  elif kind==4:
   x,y=readf(a),readf(b);ret=(x>y)-(x<y)
  elif kind==7:uc.mem_write(a,b'\xff'*4);ret=0
  elif kind==9:uc.mem_write(a,b'\x01\0\0\0');ret=0
  elif kind==10:calls.append((b-im,struct.unpack('<Q',uc.mem_read(reg(UC_X86_REG_RSP),8))[0]-im));ret=a
  else:ret=0
  setreg(UC_X86_REG_RAX,ret&0xffffffffffffffff)
 for k,addr in enumerate([im+x for x in ext]+[0x3100,0x3200]):
  uc.mem_write(addr,b'\xc3');uc.hook_add(UC_HOOK_CODE,external,k,addr,addr)
 c=rows(P/(g+'_checked.csv'));
 for row in c:
  if g=='FOER' and int(row['offset'])==11074776:row['after']='算你走运'
 known={int(r['global_rva'],16):r for r in c}
 md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
 out=[];found=set()
 for label,(a,z,top)in f.items():
  if not label.startswith('gml_Script_cs_sub_en_'):continue
  script=label.split('_en_',1)[1];code=bins[2][a-top:z-top];assert all(b[a-top:z-top]==code for b in bins)
  vals=[]
  for ip,l,op,args in md.disasm_lite(code,a):
   if op=='movsd'and args.startswith('xmm')and 'rip +'in args:
    addr=ip+l+int(args.split('rip + ')[1].split(']')[0],0)
    x=struct.unpack_from('<d',mm,addr)[0]
    if x>=1 and x<=100000 and int(x)==x:vals.append(int(x))
  assert vals,script
  uc.mem_write(0x5004,b'\xfe\xff\xff\xff')
  for frame in sorted(set([0]+vals)):
   calls.clear();wr(stack,done)
   uc.mem_write(obj,struct.pack('<dII',frame,0,0))
   for r,v in [(UC_X86_REG_RSP,stack),(UC_X86_REG_RCX,ctx),(UC_X86_REG_RDX,ctx),(UC_X86_REG_R8,res),(UC_X86_REG_R9,0)]:setreg(r,v)
   try:uc.emu_start(a+im,done,count=6000)
   except Exception as ex:print(script,frame,hex(reg(UC_X86_REG_RIP)-im),ex);raise
   assert reg(UC_X86_REG_RIP)==done
   for ptr,caller in calls:
    row=known.get(ptr)
    if row:
     assert row['script']==script,(row['script'],script)
     off=int(row['offset']);s=[b[off:b.index(0,off)].decode('utf8')for b in bins];assert s==[row['original'],row['actual'],row['after']]
     found.add((script,ptr))
    else:s=['']*3
    out.append(dict(game=g,script=script,frame=frame,handler=hex(a),store=hex(caller),global_rva=hex(ptr),known=bool(row),original=s[0],old=s[1],new=s[2],edited=s[1]!=s[2]))
 print(g,len(out),'recognized',sum(r['known']for r in out),'edited',sum(r['edited']for r in out),'scripts',len(set(r['script']for r in out)),'miss',[(r['script'],r['original'][:12])for r in c if (r['script'],int(r['global_rva'],16))not in found][:10])
 if out:
  fp=Path.cwd()/(g+'_final_executed.csv')
  with fp.open('w',encoding='utf-8-sig',newline='')as f:
   wr=csv.DictWriter(f,fieldnames=list(out[0]));wr.writeheader();wr.writerows(out)
if __name__=='__main__':
 for g in ['FOER','WOGR']:run(g)
