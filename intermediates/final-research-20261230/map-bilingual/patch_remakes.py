from pathlib import Path
import struct,json,hashlib,shutil
p=Path(__file__).parent.parent;d=Path(__file__).parent
s=Path(__import__("os").environ["MAP_REMAKES"])
maps={'FOER':{10977864:'卢佩',10977896:'火石湖',10978272:'格鲁特科',10978448:'塞里贡洞穴',10978344:'矛鱼瀑布'},'WOGR':{11245256:'泰科吉塔'}}
def sha(x):return hashlib.sha256(x).hexdigest()
for g,m in maps.items():
 folder=s/f'{g} v1.4.2 (zh-CN)'; b=(folder/'data.win').read_bytes();o=b.index(b'FONT')+8;u=lambda p:struct.unpack_from('<I',b,p)[0];s0=lambda p:b[p:b.index(0,p)].decode('utf8','replace')
 j=next(j for j in [u(o+4+4*i)for i in range(u(o))]if s0(u(j))=='font_mashanzheng')
 glyph={chr(u(u(j+56+4*i))&65535) for i in range(u(j+52))}
 orig=(p/'玩家自制'/f'{g} v1.4.2 (Windows)'/(g+'.exe')).read_bytes()
 src=(p/'DOT_PC8_FOE_WOG_FINAL_AUDIT_20261230/FINAL_PC_REMAKES'/g/(g+'.exe')).read_bytes()
 assert (folder/(g+'.exe')).read_bytes()==src
 out=bytearray(src);ops=[]
 for pos,new in m.items():
  cap=orig.index(0,pos)-pos;old=src[pos:src.index(0,pos)].decode('utf8');raw=new.encode('utf8')
  assert not set(new)-glyph and len(raw)<=cap and src[pos+len(old.encode()):pos+cap+1]==b'\0'*(cap+1-len(old.encode()))
  n=raw.ljust(cap+1,b'\0');out[pos:pos+cap+1]=n
  ops.append({'offset':pos,'capacity':cap,'old':old,'new':new,'original_ru':orig[pos:pos+cap].decode('utf8'),'before_hex':src[pos:pos+cap+1].hex(),'after_hex':n.hex()})
 assert len(out)==len(src) and all(a==b or any(e['offset']<=i<=e['offset']+e['capacity'] for e in ops) for i,(a,b) in enumerate(zip(src,out)))
 undo=bytearray(out)
 for e in ops:undo[e['offset']:e['offset']+e['capacity']+1]=bytes.fromhex(e['before_hex'])
 assert undo==src
 dest=d/'candidate'/g;dest.mkdir(parents=True,exist_ok=True)
 (dest/(g+'.exe')).write_bytes(out)
 (dest/'map_patch.json').write_text(json.dumps({'game':g,'source_sha':sha(src),'candidate_sha':sha(out),'data_win_sha':sha(b),'changed_bytes':sum(x!=y for x,y in zip(src,out)),'edits':ops},ensure_ascii=False,indent=2),encoding='utf8')
 print(g,sha(out),len(ops),flush=True)
