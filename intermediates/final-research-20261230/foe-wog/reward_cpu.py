from wave_crosscheck import *
import sys,struct,pefile,capstone
sys.path.insert(0,str(A/'local_tools'))
from unicorn import *
from unicorn.x86_const import *
def run(gm):
 x=P/'FINAL_PC_REMAKES'/gm/(gm+'.exe');b=x.read_bytes();pe=pefile.PE(data=b,fast_load=True);im=pe.OPTIONAL_HEADER.ImageBase;mm=pe.get_memory_mapped_image()
 refs={int(r['rva'],16):r for r in rows(P/(gm.lower()+'_reward_voice_visual_text.csv'))}
 f=json.loads((A/(gm+'_functions.json')).read_text('utf8'));a,e,top=f['gml_Script_scr_message_text']
 md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True;ins=list(md.disasm(b[a-top:e-top],a))
 # Globals are fetched through ctx pointer; actual branch index read order is lang first, game_beaten second.
 mov=next(i for i in ins if i.address==(0x218400 if gm=='FOER'else 0x1cb680));global_ptr=mov.address+mov.size+mov.operands[1].mem.disp
 targets=([0x5b5ea0,0x3aae0,0x5c7a60,0x3acd0]if gm=='FOER'else [0x5d0520,0x3c280,0x5e20e0,0x3c470])
 uc=Uc(UC_ARCH_X86,UC_MODE_64);uc.mem_map(im,0x2000000);uc.mem_write(im,mm);uc.mem_map(0,0x100000)
 ctx=0x11000;stack=0x78008;done=0x90000;langval=0x13000;beatval=0x13100;res=0x14000
 reg=uc.reg_read;setreg=uc.reg_write
 def wr(p,v):uc.mem_write(p,struct.pack('<Q',v))
 def rf(p):return struct.unpack('<d',uc.mem_read(p,8))[0]
 wr(im+global_ptr,ctx);wr(ctx,0x15000);wr(0x15008,0x3100);wr(0x15010,0x3200)
 get=0;hits=[]
 def cb(uc,ip,size,kind):
  nonlocal get
  r=reg(UC_X86_REG_RCX);q=reg(UC_X86_REG_RDX)
  if kind==4:get+=1;ret=langval if get==1 else beatval
  elif kind==5:ret=res
  elif kind==2:rx,ry=rf(r),rf(q);ret=(rx>ry)-(rx<ry)
  elif kind==3:
   call=struct.unpack('<Q',uc.mem_read(reg(UC_X86_REG_RSP),8))[0]-im;hits.append((q-im,call));ret=r
  else:ret=0
  setreg(UC_X86_REG_RAX,ret&0xffffffffffffffff)
 for k,addr in enumerate([im+i for i in targets]+[0x3100,0x3200]):uc.mem_write(addr,b'\xc3');uc.hook_add(UC_HOOK_CODE,cb,k,addr,addr)
 out=[];known={}
 for r in refs.values():
  ip=int(r['rva'],16);i=next(i for i in ins if i.address==ip)
  glob=ip+i.size+i.operands[1].mem.disp;known[glob]=r
 for lang in range(10):
  for beat in range(5):
   get=0;hits.clear();wr(stack,done)
   uc.mem_write(langval,struct.pack('<dII',lang,0,0));uc.mem_write(beatval,struct.pack('<dII',beat,0,0))
   for r,v in [(UC_X86_REG_RSP,stack),(UC_X86_REG_RCX,ctx),(UC_X86_REG_RDX,ctx),(UC_X86_REG_R8,res),(UC_X86_REG_R9,0)]:setreg(r,v)
   uc.emu_start(a+im,done,count=10000);assert reg(UC_X86_REG_RIP)==done
   for glob,call in hits:
    if glob in known:
     r=known[glob];off=int(r['offset']);literal=b[off:b.index(0,off)].decode('utf8')
     out.append(dict(lang=lang,game_beaten=beat,global_rvalue=hex(glob),assign_call=hex(call),source_offset=off,text=literal))
 print(gm,"hits",[(r["lang"],r["game_beaten"],r["source_offset"])for r in out],flush=True);assert len(out)==3 and {x['game_beaten']for x in out}=={0,2,4} and len({x['lang']for x in out})==1
 assert out[0]['text'].startswith(('我获胜了','我赢了')) and out[1]['text'].startswith('好！')
 write(gm.lower()+'_reward_actual_cpu.csv',out);print(gm,'reward actual CPU',[(r['lang'],r['game_beaten'],r['source_offset'])for r in out],flush=True)
for gm in ['FOER','WOGR']:run(gm)


