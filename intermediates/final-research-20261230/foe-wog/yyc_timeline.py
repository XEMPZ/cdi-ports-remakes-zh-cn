from wave_crosscheck import *
from capstone import *
from capstone.x86 import *
import pefile,struct,collections,re
from difflib import SequenceMatcher
from scipy.optimize import linear_sum_assignment
def normalize(x):return re.sub('[^a-z0-9]','',re.sub(r'\([^)]*\)','',x.lower()))
def inspect(g,gm):
 p=next(R.glob('*/'+gm+' v1.4.2 (Windows)/'+gm+'.exe'));b=p.read_bytes()
 overlay=next((A/'overlay').glob(gm+'*/*.exe'));candidate=overlay.read_bytes();pe=pefile.PE(data=b,fast_load=True);md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 x=rows(A/(gm+'_checked.csv'));sec=next(s for s in pe.sections if s.Name.rstrip(b'\0')==b'.pdata')
 end={a:e for a,e,_ in struct.iter_unpack('<III',b[sec.PointerToRawData:sec.PointerToRawData+sec.Misc_VirtualSize])}
 result=[];issues=[];by={}
 for label in sorted({z['script']for z in x}):
  l=[z for z in x if z['script']==label];start=int(l[0]['rva'],16);off=pe.get_offset_from_rva(start);ins=list(md.disasm(b[off:off+end[start]-start],start));dd={i.address:i for i in ins};refs={int(z['at'],16):z for z in l}
  bases=[]
  for j,i in enumerate(ins):
   if i.mnemonic!='lea' or len(i.operands)!=2 or i.operands[0].type!=X86_OP_REG or i.operands[1].type!=X86_OP_MEM:continue
   reg=i.operands[0].reg;m=i.operands[1].mem
   if reg==X86_REG_RCX and m.base==X86_REG_R13 and m.index==0 and j+1<len(ins)and ins[j+1].mnemonic=='lea' and 'rcx + rax*4' in ins[j+1].op_str:bases.append(('large',m.disp))
   if reg==X86_REG_R13 and m.base==X86_REG_RIP and any(t.mnemonic=='add'and t.op_str=='rcx, r13'for t in ins[j+1:j+15]):bases.append(('small',i.address+i.size+m.disp))
  assert len(bases)==1,(gm,label,bases);typ,base=bases[0];store={};casevalues={}
  for j,k in zip(ins,ins[1:]):
   if j.mnemonic=='movsd' and j.operands[0].type==X86_OP_REG and j.operands[1].type==X86_OP_MEM and j.operands[1].mem.base==X86_REG_RIP and k.mnemonic=='movsd'and k.operands[0].type==X86_OP_MEM and k.operands[0].mem.base==X86_REG_RIP:
    dst=k.address+k.size+k.operands[0].mem.disp
    if 0<=dst-base<20*100 and (dst-base)%20==0:store[(dst-base)//20]=struct.unpack_from('<d',b,pe.get_offset_from_rva(j.address+j.size+j.operands[1].mem.disp))[0]
  assert set(store)==set(range(len(store)))
  # Source row values of index field: initial table's case numbers sequential, validate memory writes except first implicit zero.
  for i in ins:
   if i.mnemonic!='mov'or len(i.operands)!=2 or i.operands[0].type!=X86_OP_MEM or i.operands[0].mem.base!=X86_REG_RIP:continue
   dst=i.address+i.size+i.operands[0].mem.disp
   if 0<=dst-base<20*len(store) and (dst-base)%20==16:
    k=(dst-base)//20;v=i.operands[1]
    if v.type==X86_OP_IMM:casevalues[k]=v.imm
    elif v.type==X86_OP_REG and k==1:casevalues[k]=1
  assert all(k==v for k,v in casevalues.items()),(gm,label,casevalues)
  dispatch=[]
  if typ=='large':
   for i in ins:
    if i.mnemonic=='mov'and len(i.operands)==2 and i.operands[0].type==X86_OP_REG and i.operands[0].reg==X86_REG_ECX and i.operands[1].type==X86_OP_MEM and i.operands[1].mem.base==X86_REG_R13 and i.operands[1].mem.index==X86_REG_RCX and i.operands[1].mem.scale==4:dispatch.append(i.operands[1].mem.disp)
   assert len(dispatch)==1
   br=list(struct.unpack_from('<'+str(len(store))+'I',b,pe.get_offset_from_rva(dispatch[0])))
  else:
   ii=next(i for i in ins if 'r13 +' in i.op_str and '0x10]'in i.op_str and i.mnemonic in ('cmp','mov'))
   br=[]
   for case in range(len(store)):
    edx=case;pc=ii.address+ii.size;eq=case==0
    for n in range(50):
     i=dd[pc];nxt=i.address+i.size;m=i.mnemonic
     if m=='mov'and i.operands[0].type==X86_OP_MEM and i.operands[0].mem.base==X86_REG_RBP:break
     if m=='test':eq=edx==0
     elif m=='sub':edx-=i.operands[1].imm;eq=edx==0
     elif m=='cmp':eq=edx==i.operands[1].imm
     elif m=='je':nxt=i.operands[0].imm if eq else nxt
     elif m=='jne':nxt=i.operands[0].imm if not eq else nxt
     elif m=='jmp':nxt=i.operands[0].imm
     else:break
     pc=nxt
    br.append(pc)
  starts=sorted(set(br));mapped=[]
  for case,t in enumerate(br):
   en=min([v for v in starts if v>t]+[end[start]]);keep=[]
   # case block is bounded by first unconditional exit jmp
   pc=t
   for _ in range(30):
    i=dd[pc]
    if pc in refs:keep.append(refs[pc])
    if i.mnemonic=='jmp' or i.mnemonic=='ret':break
    pc=i.address+i.size
    if pc>=en:break
   assert len(keep)<=1,(gm,label,case,len(keep))
   rr=keep[0]if keep else None;literal='';target='';fo=0
   if rr:
    fo=int(rr['offset']);literal=rr['original'];target=candidate[fo:fo+400].split(b'\0',1)[0].decode('utf8','replace')
    assert target==rr['after'],(gm,label,fo)
   mapped.append(dict(script=label,case=case,frame=store[case],time_s=round(store[case]/60,4),branch=hex(t),source_offset=fo,has_text=bool(rr),en=literal,zh=target))
  if len([z for z in mapped if z['has_text']])!=len(l):issues.append((label,len(l),len([z for z in mapped if z['has_text']])))
  by[label]=mapped;result.extend(mapped)
 print(gm,'scripts',len(by),'events',len(result),'text',sum(z['has_text']for z in result),'unmapped',issues,'blank',[(z['script'],z['case'])for z in result if not z['has_text']],flush=True)
 write(g+'_remake_yyc_timeline.csv',result)
 # semantic mapping between original-disc clip and GM script via source text + audio wave mapping
 led=[z for z in rows(Q/'delivery_r6_foe_wog.csv')if z['id'].startswith(g)and z['clip'].startswith('cs?')]
 clip={i:[]for i in {int(z['clip'][3:])for z in led}}
 for z in led:clip[int(z['clip'][3:])].append(z)
 wav=rows(P/(g+'_remake_full_wave.csv'));ocs=[int(z['full_cs'])for z in wav];labels=list(by)
 # match group source English to GM subtitle script. Hungarian avoids recycled short dialog ambiguity.
 score=np.zeros((len(ocs),len(labels)))
 for i,cs in enumerate(ocs):
  a=normalize(' '.join(z['en_draft']for z in clip.get(cs,[])))
  for j,label in enumerate(labels):
   t=normalize(' '.join(z['en']for z in by[label]))
   score[i,j]=SequenceMatcher(None,a,t,autojunk=False).ratio() if a and t else 0.
 ii,jj=linear_sum_assignment(-score);mapping=[]
 for i,j in zip(ii,jj):
  r=wav[i];cs=ocs[i];label=labels[j];l=by[label]
  mapping.append(dict(clip=cs,ogg=r['og'],script=label,wave_score=r['full_score'],semantic_score=round(score[i,j],3),original_rows=len(clip.get(cs,[])),YYC_text=sum(z['has_text']for z in l),YYC_events=len(l),max_frame=max(z['frame']for z in l),duration_s=r['seconds']))
 write(g+'_remake_original_yyc_join.csv',mapping)
 print(gm,'weak semantic',[(z['clip'],z['ogg'],z['script'],z['semantic_score'])for z in mapping if z['semantic_score']<.60],flush=True)
for g,gm in [('link','FOER'),('wand','WOGR')]:inspect(g,gm)
