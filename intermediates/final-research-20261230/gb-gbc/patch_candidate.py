from pathlib import Path
import json,re,hashlib,collections
p=Path(__file__).parent
r=Path(__import__("os").environ["GB_PROJECT"])
a=json.loads((p/'project.json').read_text(encoding='utf8'))
idx=json.loads((r/'zh/out/cjk_index.json').read_text(encoding='utf8'))
def enc(v):
 for q in (0,10,36,37,92):
  if q<=v:v+=1
 return v
def encode(t):
 b=bytearray()
 for c in t:
  if ord(c)<128:b.append(ord(c))
  else:
   i=idx[c];b.extend([12,enc(i>>5),enc(i&31)])
 return bytes(b)
edits=[
 ('scenes/canvula_shop/actors/potion.gbsres','我还以为这片土地\n上只有我呢。','我还以为这整片坎\n瓦拉森林里面'),
 ('scenes/canvula_shop/actors/potion.gbsres','整片坎瓦拉森林里\n最棒的！今天想要','只有我一个人呢！\n今天你想要买一些'),
 ('scenes/canvula_shop/actors/potion.gbsres','点什么？','什么呢？'),
 ('scenes/ss_compass/actors/lounger.gbsres','与我一同停下咒语\n是明智的，年轻','小家伙，停下来跟\n我聊聊是明智的'),
 ('scenes/ss_compass/actors/lounger.gbsres','人。\n我对玄妙之事略知','呢。\n战斗中藏着的奥秘'),
 ('scenes/ss_compass/actors/lounger.gbsres','战斗领域里隐藏着\n什么。你须在所有','我也略知一二呢。\n在面对强大的乌尔'),
 ('scenes/ss_compass/actors/lounger.gbsres','武器，然后再去见\n强大的乌尔索尔。','索尔之前，你必须\n善用每一种武器。'),
 ('scenes/ss_compass/actors/water_bearer.gbsres','约会？我看这根本\n合适……我让你觉','约会？我看这根本\n不行……我让你觉'),
 ('scenes/ss_red_knight/scene.gbsres','抓紧了，小敌人！\n你身上有样从我这','准备好，小敌人！\n你从我这里偷走了'),
 ('scenes/ss_red_knight/scene.gbsres','儿偷走，而我很\n强！','东西。我可强得\n很！')]
for path,old,new in edits:
 print(path,repr(old),repr(new),[len(l) for l in old.split('\n')],[len(l) for l in new.split('\n')],'missing',set(new)-set(idx)-set('\n'))
 try:
  oldb,newb=encode(old),encode(new)
 except KeyError:continue
 print('len',len(oldb),len(newb),'source',sum(old in v['decoded'] for v in a['rows'] if v['path']==path))
 for name in ['Zeldas_Adventure_DX_v2.2.0_CN_fixed.gbc','Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.gb']:
  b=(r/'build'/name).read_bytes()
  print(name,'page count',b.count(oldb),'line count',[b.count(encode(t)) for t in old.split('\n')])



# build guarded same-size patch; source and released ROMs untouched
manifest={'schema':1,'edits':[],'roms':{}}
for path,old,new in edits:
 ob,nb=encode(old),encode(new)
 assert len(ob)==len(nb) and [len(x) for x in old.split('\n')]==[len(x) for x in new.split('\n')]
 rows=[v for v in a['rows'] if v['path']==path and v['branch']=='true2' and old in v['decoded']]
 assert len(rows)==1
 src=rows[0];page=src['decoded'].index(old)
 assert len(src['raw'])==len(src['decoded'])
 assert encode(old)==bytes.fromhex(''.join(re.findall(r'\\x([A-Fa-f0-9]{2})',src['raw'][page].replace('\n','\\x0A'))))
 manifest['edits'].append({'path':path,'node':src['id'],'page':page,'old':old,'new':new,'old_hex':ob.hex(),'new_hex':nb.hex()})
for ext,name in [('gbc','Zeldas_Adventure_DX_v2.2.0_CN_fixed.gbc'),('gb','Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.gb')]:
 old=(r/'build'/name).read_bytes();buf=bytearray(old);off=[]
 assert old[333]==(-sum(old[308:333])-25)%256
 assert int.from_bytes(old[334:336],'big')==(sum(old)-sum(old[334:336]))%65536
 for e in manifest['edits']:
  a0,a1=bytes.fromhex(e['old_hex']),bytes.fromhex(e['new_hex'])
  assert old.count(a0)==1
  pos=old.index(a0);assert buf[pos:pos+len(a0)]==a0;buf[pos:pos+len(a0)]=a1
  assert old[pos-1:pos]!=b'';off.append({'offset':pos,'len':len(a0),'old':a0.hex(),'new':a1.hex()})
 buf[334:336]=((sum(buf)-sum(buf[334:336]))%65536).to_bytes(2,'big')
 assert buf[:334]==old[:334]
 assert all(x==y or i in [334,335] or any(o['offset']<=i<o['offset']+o['len'] for o in off) for i,(x,y) in enumerate(zip(old,buf)))
 d=p/'candidate';d.mkdir(exist_ok=True)
 out=d/('ZeldaDX_v2.2.0_CN_edge35.'+ext);out.write_bytes(buf)
 undo=bytearray(buf)
 for o in off:undo[o['offset']:o['offset']+o['len']]=bytes.fromhex(o['old'])
 undo[334:336]=old[334:336];assert undo==old
 manifest['roms'][ext]={'source_sha256':hashlib.sha256(old).hexdigest(),'candidate_sha256':hashlib.sha256(buf).hexdigest(),'size':len(buf),'offsets':off,'checksum_old':old[334:336].hex(),'checksum_new':buf[334:336].hex(),'changed_bytes':sum(x!=y for x,y in zip(old,buf))}
 print(out,manifest['roms'][ext]['candidate_sha256'],manifest['roms'][ext]['changed_bytes'])
(p/'candidate'/'patch_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
